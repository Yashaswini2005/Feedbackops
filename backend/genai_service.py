"""Connect local generation to persisted tickets and staff-reviewed public updates."""
import hashlib
import json
from backend import genai
from backend.config import DB_PATH, GENAI_MODEL_ID, PROMPT_VERSION
from backend.database import connect, now
from backend.support import require_support


def run_ticket_genai(ticket_id, account_id, path=DB_PATH, prompt_version=PROMPT_VERSION,
                     revision_request=None, source_generation_id=None):
    # Reserve an attempt before loading the model. A stopped process leaves an
    # honest pending record. Never hold SQLite's write lock during inference.
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        account = db.execute("SELECT role FROM customers WHERE customer_id=?", (account_id,)).fetchone()
        ticket = db.execute("SELECT * FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
        if not account or not ticket:
            raise PermissionError("Ticket generation is not available to this account.")
        previous = db.execute("SELECT 1 FROM generated_responses WHERE ticket_id=?", (ticket_id,)).fetchone()
        if account["role"] != "support" and (ticket["customer_id"] != account_id or previous):
            raise PermissionError("Only support staff may regenerate drafts.")
        if revision_request and account["role"] != "support":
            raise PermissionError("Only support staff may request a draft revision.")
        if revision_request and not 3 <= len(revision_request.strip()) <= 600:
            raise ValueError("Use 3 to 600 characters for a revision request.")
        if prompt_version not in ("v1", "v2", "v3"):
            raise ValueError("Choose prompt v1, v2 or v3.")
        try:
            _, _, checksum = genai.read_prompts(prompt_version)
        except (OSError, ValueError):
            checksum = "unavailable"
        cursor = db.execute("""INSERT INTO generated_responses
            (ticket_id,model_id,model_revision,prompt_version,prompt_sha256,extraction_status,
             response_status,error_message,generation_ms,created_at,requested_by)
            VALUES (?,?, 'pending',?,?, 'pending','pending','',0,?,?)""",
            (ticket_id, GENAI_MODEL_ID, prompt_version, checksum, now(), account_id))
        generation_id = cursor.lastrowid
        complaint = ticket["complaint_text"]
        from backend.rag import redact, retrieve
        history = db.execute("""SELECT update_id, note, created_at FROM ticket_updates
            WHERE ticket_id=? AND visibility='public' ORDER BY update_id DESC LIMIT 6""", (ticket_id,)).fetchall()
        context = {"last_public_update_id": history[0]["update_id"] if history else 0,
            "order_reference": redact(ticket["order_id"]),
            "ticket_status": ticket["status"], "current_category": ticket["category"],
            "public_history": [{"message": redact(item["note"])[:400], "at": item["created_at"]}
                               for item in reversed(history)],
            "policies": retrieve(complaint + " " + ticket["category"])}
        if revision_request:
            prior = db.execute("SELECT edited_draft, generated_draft FROM generated_responses WHERE generation_id=? AND ticket_id=?",
                               (source_generation_id, ticket_id)).fetchone()
            if not prior:
                raise ValueError("Select a draft from this ticket before requesting a revision.")
            context["staff_revision_request"] = redact(revision_request.strip())
            context["previous_draft"] = redact(prior["edited_draft"] or prior["generated_draft"] or "")[:800]
        context_json = json.dumps(context, ensure_ascii=False)
        db.execute("INSERT INTO generation_context VALUES (?,?,?,?)",
                   (generation_id, context_json, hashlib.sha256(context_json.encode()).hexdigest(), now()))
    try:
        result = genai.analyse_complaint(complaint, prompt_version, context=context)
    except Exception as error:
        # A last boundary protects complaint submission even if the adapter breaks.
        result = dict(model_id=GENAI_MODEL_ID, model_revision="unknown", prompt_version=prompt_version,
            prompt_sha256=checksum, extraction_status="failed", response_status="failed",
            extracted_json=None, raw_extraction=None, raw_response=None, generated_draft=None,
            error_message=f"{type(error).__name__}: {error}"[:1500], generation_ms=0)
    with connect(path) as db:
        fields = tuple(result)
        db.execute("UPDATE generated_responses SET " + ",".join(f"{field}=?" for field in fields)
                   + " WHERE generation_id=?", (*result.values(), generation_id))
    return generation_id


def list_generations(ticket_id, account_id, path=DB_PATH):
    with connect(path) as db:
        require_support(db, account_id)
        return [dict(row) for row in db.execute("""SELECT g.*, c.context_json
            FROM generated_responses g LEFT JOIN generation_context c USING(generation_id)
            WHERE g.ticket_id=? ORDER BY g.generation_id DESC""", (ticket_id,))]


def generation_evidence(generation_id, account_id, path=DB_PATH):
    with connect(path) as db:
        require_support(db, account_id)
        row = db.execute("SELECT * FROM generation_context WHERE generation_id=?", (generation_id,)).fetchone()
        return dict(row) if row else None


def create_manual_draft(ticket_id, account_id, path=DB_PATH):
    """Create an honestly labelled manual response slot, without invoking a model."""
    with connect(path) as db:
        require_support(db, account_id)
        if not db.execute("SELECT 1 FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone():
            raise ValueError("Ticket not found.")
        cursor = db.execute("""INSERT INTO generated_responses
            (ticket_id,model_id,model_revision,prompt_version,prompt_sha256,extraction_status,
             response_status,error_message,generation_ms,created_at,requested_by)
            VALUES (?,'manual','none','manual','', 'not_requested','not_requested','',0,?,?)""",
            (ticket_id, now(), account_id))
        return cursor.lastrowid


def save_response_draft(generation_id, account_id, text, expected_edited_at=None, path=DB_PATH):
    """Store staff edits without changing status, evidence or public history."""
    draft = genai.ResponseDraft(text=text).text
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        require_support(db, account_id)
        row = db.execute("SELECT * FROM generated_responses WHERE generation_id=?", (generation_id,)).fetchone()
        if not row:
            raise ValueError("Generation record not found.")
        if row["edited_at"] != expected_edited_at:
            raise ValueError("Another staff member edited this draft. Refresh before saving.")
        if row["published_at"]:
            raise ValueError("This response was already published. Create a new draft for another update.")
        db.execute("UPDATE generated_responses SET edited_draft=?,edited_by=?,edited_at=? WHERE generation_id=?",
                   (draft, account_id, now_precise(), generation_id))


def now_precise():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def publish_response(generation_id, account_id, expected_edited_at, reviewed=False, path=DB_PATH):
    """Explicit human approval publishes a saved response, never a model action."""
    if reviewed is not True:
        raise ValueError("Confirm that you reviewed the response before publishing.")
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        require_support(db, account_id)
        row = db.execute("SELECT * FROM generated_responses WHERE generation_id=?", (generation_id,)).fetchone()
        if not row or not row["edited_draft"]:
            raise ValueError("Save the reviewed draft before publishing it.")
        if row["edited_at"] != expected_edited_at:
            raise ValueError("The draft changed. Refresh and review it again before publishing.")
        if row["published_at"]:
            raise ValueError("This response has already been published.")
        evidence = db.execute("SELECT context_json FROM generation_context WHERE generation_id=?", (generation_id,)).fetchone()
        if evidence:
            context = json.loads(evidence["context_json"])
            latest = db.execute("SELECT MAX(update_id) FROM ticket_updates WHERE ticket_id=? AND visibility='public'",
                                (row["ticket_id"],)).fetchone()[0] or 0
            if context.get("last_public_update_id", latest) != latest:
                raise ValueError("The conversation changed after generation. Generate a fresh draft and review it.")
            current = db.execute("SELECT status, category FROM tickets WHERE ticket_id=?", (row["ticket_id"],)).fetchone()
            if context.get("ticket_status") != current["status"] or context.get("current_category") != current["category"]:
                raise ValueError("The ticket changed after generation. Generate a fresh draft and review it.")
        # These drafts are initial acknowledgements. Actual resolution statements
        # belong in the separate recorded support-action workflow.
        genai.validate_response(row["edited_draft"])
        ticket = db.execute("SELECT status FROM tickets WHERE ticket_id=?", (row["ticket_id"],)).fetchone()
        stamp = now()
        db.execute("""INSERT INTO ticket_updates
            (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'public',?)""",
            (row["ticket_id"], ticket["status"], "Support response: " + row["edited_draft"], stamp, account_id))
        db.execute("UPDATE generated_responses SET published_at=? WHERE generation_id=?", (stamp, generation_id))
