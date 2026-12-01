"""Bounded, loopback-only Ollama inference using the Python standard library."""
import json
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

from backend.config import GENAI_MODEL_ID


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Local inference redirects are disabled.")


def request_json(endpoint, payload=None, timeout=5):
    request = Request(
        "http://127.0.0.1:11434/api/" + endpoint,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Local model response exceeded the size limit.")
            return json.loads(raw)
    except HTTPError as error:
        raise RuntimeError(f"Ollama returned HTTP {error.code}. Check the installed model.") from error
    except (URLError, TimeoutError, ConnectionError) as error:
        raise RuntimeError("Ollama is unavailable or timed out. Start Ollama and pull the configured model.") from error


def model_status():
    try:
        if "cloud" in GENAI_MODEL_ID.lower():
            raise ValueError("Choose a downloaded local model.")
        for model in request_json("tags").get("models", []):
            if model.get("name") == GENAI_MODEL_ID:
                if model.get("remote_host") or model.get("remote_model"):
                    raise ValueError("Choose a downloaded local model, not a hosted model.")
                return {"ready": True, "model": GENAI_MODEL_ID, "revision": model["digest"]}
        return {"ready": False, "model": GENAI_MODEL_ID,
                "error": f"Download the model with: ollama pull {GENAI_MODEL_ID}"}
    except (RuntimeError, ValueError, KeyError) as error:
        return {"ready": False, "model": GENAI_MODEL_ID, "error": str(error)}


class OllamaGenerator:
    def __init__(self):
        status = model_status()
        if not status["ready"]:
            raise RuntimeError(status["error"])
        self.revision = status["revision"]
        self.lock = Lock()

    def __call__(self, instruction, complaint, max_new_tokens):
        return self._generate(instruction, complaint, max_new_tokens)

    def repair(self, instruction, complaint, previous_output, feedback, max_new_tokens):
        return self._generate(instruction, complaint, max_new_tokens, previous_output, feedback)

    def _generate(self, instruction, complaint, max_new_tokens, previous_output=None, feedback=None):
        from backend.genai import ExtractedDetails
        if max_new_tokens == 140:
            examples = [
                {"role": "user", "content": "My card shows two charges of INR 799 each, but checkout failed."},
                {"role": "assistant", "content": '{"issue":"Duplicate charges after checkout failed","amount":799,"order_status":"failed"}'},
                {"role": "user", "content": "Order 54321 arrived with a broken watch strap."},
                {"role": "assistant", "content": '{"issue":"Watch arrived with a broken strap","amount":null,"order_status":"delivered"}'},
            ]
        else:
            examples = [
                {"role": "user", "content": '{"original_complaint":"The watch strap arrived broken.","ticket_context":{"policies":[{"text":"Staff review damaged items before a replacement decision."}]}}'},
                {"role": "assistant", "content": "I understand that the watch arrived with a broken strap. Our product support team can review the damage you described and explain the available next steps after checking the relevant order details. Could you share your order reference so staff can locate the complaint? We will provide the next update through this ticket once the review provides more information."},
                {"role": "user", "content": '{"original_complaint":"My parcel is late. I already confirmed my delivery address is correct. What information do you need?","ticket_context":{"public_history":[{"message":"The customer confirmed the address is correct."}],"policies":[{"text":"Staff review shipment details and investigate delayed parcels."}]}}'},
                {"role": "assistant", "content": "Thank you for confirming the address. I understand that you are still waiting for the parcel. Our delivery support team can review the shipment details and investigate the delay. Could you share the latest tracking status shown for this order? That will help staff identify the next step and keep the discussion focused on the missing parcel."},
            ]
        payload = {
            "model": GENAI_MODEL_ID, "stream": False, "think": False,
            "keep_alive": "5m",
            "messages": [{"role": "system", "content": instruction}, *examples,
                         {"role": "user", "content": complaint}],
            "options": {"temperature": 0, "seed": 42, "num_ctx": 4096,
                        "num_predict": 240 if max_new_tokens == 140 else 320},
        }
        if max_new_tokens == 140:
            payload["format"] = ExtractedDetails.model_json_schema()
        if previous_output is not None:
            payload["messages"].extend([
                {"role": "assistant", "content": previous_output},
                {"role": "user", "content": "Validation found this problem: " + feedback
                    + " Correct your answer using the original complaint and supplied context. Output only the corrected answer."},
            ])
        if not self.lock.acquire(timeout=5):
            raise RuntimeError("The local AI is busy. Please retry shortly.")
        try:
            result = request_json("chat", payload, timeout=120)
        finally:
            self.lock.release()
        if not result.get("done") or result.get("done_reason") == "length":
            raise ValueError("Generation was incomplete. Retry with a shorter complaint context.")
        text = result.get("message", {}).get("content", "").strip()
        if not text:
            raise ValueError("The local model returned an empty response.")
        return text
