from time import perf_counter
from uuid import uuid4
import logging
from backend import genai_service
from backend.classifier import predict_complaint
from backend.config import DB_PATH
from backend.database import connect, now
from backend.routing import assign_team, suggest_priority
from backend.validation import ComplaintInput


def submit_complaint(data, customer_id, artifact, path=DB_PATH):
    """Validate, predict, route and save the whole submission in one transaction."""
    started = perf_counter()
    complaint = ComplaintInput.model_validate(data)
    with connect(path) as db:
        customer = db.execute("SELECT * FROM customers WHERE customer_id=? AND role='customer'",
                              (customer_id,)).fetchone()
        if not customer or complaint.customer_id != customer_id:
            raise ValueError("Sign in using the account that owns this complaint.")
        if complaint.customer_email != customer["email"]:
            raise ValueError("Use the email address for your signed-in account.")
        prediction = predict_complaint(complaint.complaint_text, artifact)
        ticket_id = "FB-" + uuid4().hex.upper()
        created = now()
        category = prediction["category"]
        priority = suggest_priority(complaint.complaint_text, category, complaint.amount)
        team = assign_team(category)
        db.execute("""INSERT INTO tickets
            (ticket_id,customer_id,customer_name,customer_email,order_id,complaint_text,
             selected_category,category,priority,assigned_team,amount,status,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,'Open',?)""",
            (ticket_id, customer_id, complaint.customer_name, complaint.customer_email,
             complaint.order_id, complaint.complaint_text, complaint.selected_category,
             category, priority, team, complaint.amount, created))
        db.execute("""INSERT INTO predictions
            (ticket_id,category,confidence,human_review,model_version,processing_ms,created_at)
            VALUES (?,?,?,?,?,?,?)""", (ticket_id, category, prediction["confidence"],
            int(prediction["human_review"]), prediction["model_version"],
            (perf_counter()-started)*1000, created))
        note = "Complaint registered. A support review is required before any resolution."
        db.execute("INSERT INTO ticket_updates (ticket_id,status,note,created_at) VALUES (?,'Open',?,?)",
                   (ticket_id, note, created))
    # Commit the ticket before generation so model/download failures cannot erase it.
    try:
        genai_service.run_ticket_genai(ticket_id, customer_id, path)
    except Exception:
        logging.exception("GenAI processing could not finish for a saved ticket")
    return {"ticket_id": ticket_id, "category": category, "priority": priority,
            "assigned_team": team, "status": "Open", "next_action": note}
