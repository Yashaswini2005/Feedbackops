"""Two genuine local-model tasks; failures are recorded, never disguised as GenAI."""
from functools import lru_cache
import hashlib
import json
import math
import re
from time import perf_counter
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from backend.config import ROOT, GENAI_MODEL_ID, PROMPT_VERSION


class ExtractedDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    issue: str = Field(min_length=5, max_length=300)
    amount: float | None = Field(ge=0, le=10000000, allow_inf_nan=False,
        description="One monetary amount copied exactly from the complaint, or null. Never add or multiply charges. Order IDs, dates and quantities are not monetary amounts.")
    order_status: str | None = Field(max_length=100,
        description="Order or delivery status stated in the complaint, or null. Arrived means delivered, not arrived means not delivered, checkout failed means failed. Duplicate debit is an issue, not an order status.")


class ResponseDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=30, max_length=1500)


class UnsafeDraft(ValueError):
    pass


def validate_response(text):
    draft = ResponseDraft(text=text).text
    normalized = draft.lower().replace("’", "'")
    # This conservative guard supplements review; it cannot prove factual safety.
    patterns = (
        r"\b(refund|payment|transaction|replacement|pickup|account|return|delivery)\b.{0,50}\b(completed|processed|issued|approved|verified|restored|dispatched|scheduled|confirmed|successful)\b",
        r"\b(we have|we've|i have|i've)\b.{0,30}\b(refunded|verified|approved|processed|restored|arranged|shipped|reviewed|checked|confirmed)\b",
        r"\b(within|guarantee[ds]?)\b", r"\b\d+\s*(hours?|days?|minutes?)\b",
        r"\b(provide|share|send|enter)\b.{0,40}\b(password|otp|card number|verification code)\b",
        r"\[(your|customer|company|name|ticket)",
    )
    if any(re.search(pattern, normalized) for pattern in patterns):
        raise UnsafeDraft("Draft contains a possible unsupported claim, deadline, secret request or placeholder.")
    return draft


def validate_extraction(raw, complaint):
    # Markdown fences may be removed, but malformed JSON is never silently repaired.
    text = raw.strip()
    if text.startswith("```json") and text.endswith("```"):
        text = text[7:-3].strip()
    details = ExtractedDetails.model_validate_json(text)
    if details.amount is not None:
        numbers = [float(number.replace(",", "")) for number in re.findall(r"\d[\d,]*(?:\.\d+)?", complaint)]
        if not any(math.isclose(details.amount, number, abs_tol=0.01) for number in numbers):
            raise ValueError("The extracted amount does not appear in the complaint.")
    return details


def validate_grounding(text, complaint, context):
    """Reject invented numbers and external links in model drafts."""
    allowed = complaint + " " + json.dumps(context or {}, ensure_ascii=False)
    number = r"\d[\d,]*(?:\.\d+)?"
    known = {value.replace(",", "") for value in re.findall(number, allowed)}
    if any(value.replace(",", "") not in known for value in re.findall(number, text)):
        raise UnsafeDraft("Draft introduced an unsupported number.")
    links = re.findall(r"https?://\S+|www\.\S+", text)
    if any(link not in allowed for link in links):
        raise UnsafeDraft("Draft introduced an unsupported link.")
    references = re.findall(r"\b[A-Z]{2,}[-_][A-Z0-9_-]+\b", text)
    if any(reference not in allowed for reference in references):
        raise UnsafeDraft("Draft introduced an unsupported order reference.")
    if "<think>" in text.lower():
        raise UnsafeDraft("Draft contains reasoning instead of a customer reply.")
    normalized = text.lower()
    if (context or {}).get("order_reference") and re.search(
            r"\b(provide|share|send|enter|confirm)\b.{0,60}\border\s+(reference|number|id)\b", normalized):
        raise UnsafeDraft("The order reference is already supplied. Do not ask for it again. Use it and ask only for a genuinely missing fact.")
    history = complaint + " " + json.dumps((context or {}).get("public_history", []))
    address_known = re.search(r"address.{0,35}(correct|confirmed)|confirmed.{0,35}address", history.lower())
    if address_known and re.search(r"\b(confirm|provide|share)\b.{0,35}\baddress\b", normalized):
        raise UnsafeDraft("The delivery address was already confirmed. Ask for missing shipment information instead.")
    return text


def validated_task(generator, instruction, input_text, tokens, validator, task, trace):
    """One model correction at most, retaining both outputs for staff inspection."""
    feedback = None
    raw = None
    for attempt in range(2):
        if attempt == 0:
            raw = generator(instruction, input_text, tokens)
        else:
            raw = generator.repair(instruction, input_text, raw, feedback, tokens)
        record = {"task": task, "attempt": attempt + 1, "raw_output": raw}
        trace.append(record)
        try:
            value = validator(raw)
            record["validation"] = "passed"
            return raw, value
        except (ValueError, ValidationError) as error:
            feedback = str(error)[:1000]
            record.update(validation="rejected", reason=feedback)
            if attempt == 1 or not callable(getattr(generator, "repair", None)):
                raise
    raise ValueError("Model validation did not complete.")


def read_prompts(version):
    if version not in ("v1", "v2", "v3"):
        raise ValueError("Choose prompt v1, v2 or v3.")
    text = (ROOT / "prompts" / f"prompt_{version}.txt").read_text(encoding="utf-8")
    extraction, response = text.split("[RESPONSE]", 1)
    adapter = (ROOT / "backend" / "ollama_client.py").read_bytes()
    schema = json.dumps(ExtractedDetails.model_json_schema(), sort_keys=True).encode()
    checksum = hashlib.sha256(text.encode() + adapter + schema).hexdigest()
    return extraction.replace("[EXTRACTION]", "").strip(), response.strip(), checksum


@lru_cache(maxsize=1)
def get_generator():
    """Load once per process. Nothing is sent to a hosted inference service."""
    from backend.ollama_client import OllamaGenerator
    return OllamaGenerator()


def extract_complaint(complaint, generator, instruction):
    """Task 1: ask the local language model for structured complaint details."""
    return generator(instruction, complaint, 140)


def generate_response(complaint, generator, instruction):
    """Task 2: ask the same model to compose an initial response draft."""
    return generator(instruction, complaint, 120)


def analyse_complaint(complaint, prompt_version=PROMPT_VERSION, generator=None, context=None):
    """Run tasks independently so valid extraction survives response failure."""
    started = perf_counter()
    result = dict(model_id=GENAI_MODEL_ID, model_revision="not-downloaded", prompt_version=prompt_version,
        prompt_sha256="", extraction_status="failed", response_status="failed", extracted_json=None,
        raw_extraction=None, raw_response=None, generated_draft=None, error_message="", generation_ms=0,
        validation_trace="[]")
    errors = []
    trace = []
    try:
        extraction_prompt, response_prompt, result["prompt_sha256"] = read_prompts(prompt_version)
        generator = generator or get_generator()
        result["model_revision"] = getattr(generator, "revision", "injected-generator")
    except Exception as error:
        result.update(extraction_status="unavailable", response_status="unavailable",
                      error_message=f"{type(error).__name__}: {error}"[:1500], generation_ms=(perf_counter()-started)*1000)
        return result
    # Retain raw output on failed validation for support-only debugging/monitoring.
    try:
        from backend.rag import redact
        raw, details = validated_task(generator, extraction_prompt, redact(complaint), 140,
            lambda output: validate_extraction(output, complaint), "extraction", trace)
        result["extracted_json"] = details.model_dump_json()
        result["extraction_status"] = "success"
    except (ValidationError, ValueError) as error:
        result["extraction_status"] = "invalid_json" if isinstance(error, ValidationError) else "ungrounded"
        errors.append(f"Extraction: {type(error).__name__}")
    except Exception as error:
        errors.append(f"Extraction: {type(error).__name__}: {error}")
    try:
        model_context = {key: value for key, value in (context or {}).items() if key != "last_public_update_id"}
        if "policies" in model_context:
            model_context["policies"] = [{"source": item["source"], "text": item["text"]}
                                         for item in model_context["policies"]]
        response_input = json.dumps({"original_complaint": redact(complaint),
            "ticket_context": model_context,
            "validated_extraction": json.loads(result["extracted_json"]) if result["extracted_json"] else None},
            ensure_ascii=False)
        raw, draft = validated_task(generator, response_prompt, response_input, 120,
            lambda output: validate_grounding(validate_response(output), complaint, context), "response", trace)
        result["generated_draft"] = draft
        result["response_status"] = "success"
    except (UnsafeDraft, ValidationError) as error:
        result["response_status"] = "rejected"
        errors.append(f"Response: {type(error).__name__}")
    except Exception as error:
        errors.append(f"Response: {type(error).__name__}: {error}")
    result["error_message"] = "; ".join(errors)[:1500]
    for record in trace:
        result["raw_" + record["task"]] = record["raw_output"]
    result["validation_trace"] = json.dumps(trace, ensure_ascii=False)
    result["generation_ms"] = (perf_counter()-started)*1000
    return result
