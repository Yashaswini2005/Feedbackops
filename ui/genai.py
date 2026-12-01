"""AI conversation and staff approval in a focused two-column workspace."""
import json
import pandas as pd
import streamlit as st
from backend import genai_service
from backend.ollama_client import model_status
from ui.components import readable_date, short_ref


@st.cache_data(ttl=20, show_spinner=False)
def local_ai_status():
    return model_status()


def genai_panel(ticket, account_id):
    st.subheader("Response assistant")
    st.caption("Prepare a clear reply using this conversation and approved policies, then review and publish it.")
    status = local_ai_status()
    if status["ready"]:
        st.caption(f"Local AI connected · {status['model']}")
    else:
        st.info(status["error"])
    with st.expander("Generation settings"):
        version = st.selectbox("Prompt version for next generation", ["v3", "v2", "v1"], key=f"prompt_{ticket['ticket_id']}")
        st.caption("The current prompt uses ticket context and approved policy excerpts.")
        if not status["ready"]:
            st.code("ollama serve\nollama pull qwen3:1.7b", language="powershell")
    generate, manual = st.columns(2)
    if generate.button("Generate / retry local AI", icon=":material/auto_awesome:", type="primary", key=f"generate_{ticket['ticket_id']}", width="stretch"):
        try:
            with st.spinner("Reading the conversation and preparing a policy-grounded draft…"):
                generation_id = genai_service.run_ticket_genai(ticket["ticket_id"], account_id, prompt_version=version)
            st.session_state[f"pending_attempt_{ticket['ticket_id']}"] = generation_id
            st.session_state["notice"] = "AI processing finished. Review the result below."
            st.rerun()
        except (ValueError, PermissionError) as error:
            st.error(str(error))
    if manual.button("Start a manual response", icon=":material/edit_note:", key=f"manual_{ticket['ticket_id']}", width="stretch"):
        generation_id = genai_service.create_manual_draft(ticket["ticket_id"], account_id)
        st.session_state[f"pending_attempt_{ticket['ticket_id']}"] = generation_id
        st.rerun()
    rows = genai_service.list_generations(ticket["ticket_id"], account_id)
    if not rows:
        st.info("Generate an AI draft or start a manual response to continue this conversation.")
        return
    # A revision is submitted below the dropdown. Apply its selection on the
    # next run, before instantiating the widget, rather than changing its key
    # after Streamlit has already rendered it.
    pending_id = st.session_state.pop(f"pending_attempt_{ticket['ticket_id']}", None)
    if pending_id is not None and any(row["generation_id"] == pending_id for row in rows):
        st.session_state[f"attempt_{ticket['ticket_id']}"] = pending_id
    selected_id = st.selectbox("Generation attempt", [row["generation_id"] for row in rows],
        format_func=lambda number: f"Draft {number} · {readable_date(next(row for row in rows if row['generation_id']==number)['created_at'])}",
        key=f"attempt_{ticket['ticket_id']}")
    result = next(row for row in rows if row["generation_id"] == selected_id)
    chat, review = st.columns([1.05, 1], gap="large")
    with chat:
        st.caption("CONVERSATION & AI DRAFT")
        with st.chat_message("user", avatar=":material/person:"):
            st.caption(f"Customer · {short_ref(ticket['ticket_id'])}")
            st.text(ticket["complaint_text"])
        shown_reply = result["edited_draft"] if result["published_at"] else result["generated_draft"]
        if shown_reply:
            with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                st.markdown(shown_reply)
                st.caption(("Published support response" if result["published_at"] else "AI draft awaiting review") + f" · {readable_date(result['created_at'])} IST")
        elif result["response_status"] not in ("not_requested", "pending"):
            st.warning("The AI draft needs attention. Inspect the generation details or write your response in the review area.")
        if result["extracted_json"]:
            with st.expander("Details identified in the complaint"):
                details = json.loads(result["extracted_json"])
                st.write("**Issue:**", details["issue"])
                st.write("**Amount:**", "Not stated" if details["amount"] is None else f"₹{details['amount']:,.2f}")
                st.write("**Order status:**", details["order_status"] or "Not stated")
        revision = st.chat_input("Ask AI to revise this draft, for example make the next step clearer", key=f"revise_{ticket['ticket_id']}", max_chars=600)
        if revision:
            try:
                with st.spinner("Revising the draft with the latest conversation…"):
                    generation_id = genai_service.run_ticket_genai(ticket["ticket_id"], account_id,
                        prompt_version=version, revision_request=revision, source_generation_id=selected_id)
                st.session_state[f"pending_attempt_{ticket['ticket_id']}"] = generation_id
                st.rerun()
            except (ValueError, PermissionError) as error:
                st.error(str(error))
    with review:
        st.caption("REVIEW & SEND")
        if result["published_at"]:
            st.success("This reviewed response was published to customer tracking.")
            st.text(result["edited_draft"])
        else:
            with st.form(f"draft_{selected_id}_{result['edited_at']}"):
                draft = st.text_area("Review / edit response draft", value=result["edited_draft"] or result["generated_draft"] or "", max_chars=1500, height=260,
                    help="Check names, order details and every claim before sending.")
                saved = st.form_submit_button("Save response draft", icon=":material/check:", width="stretch")
            if saved:
                try:
                    genai_service.save_response_draft(selected_id, account_id, draft, result["edited_at"])
                    st.session_state["notice"] = "Draft saved. Review the saved text before publishing."
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
            if result["edited_draft"]:
                st.caption("Your saved response is ready for the final review.")
                reviewed = st.checkbox("I reviewed the saved response and checked its claims", key=f"reviewed_{selected_id}_{result['edited_at']}")
                if st.button("Publish reviewed response", icon=":material/send:", type="primary", width="stretch", key=f"publish_{selected_id}"):
                    try:
                        genai_service.publish_response(selected_id, account_id, result["edited_at"], reviewed)
                        st.session_state["notice"] = "Response published to the customer's conversation."
                        st.rerun()
                    except (ValueError, PermissionError) as error:
                        st.error(str(error))
    with st.expander("Generation history and technical details (support only)"):
        if result.get("validation_trace"):
            st.write("**Task validation and correction attempts**")
            for step in json.loads(result["validation_trace"]):
                st.caption(f"{step['task']} · attempt {step['attempt']} · {step['validation']}")
                if step.get("reason"):
                    st.text(step["reason"])
                st.text(step["raw_output"])
        if result.get("context_json"):
            context = json.loads(result["context_json"])
            st.write("**Retrieved policy sources**")
            for policy in context.get("policies", []):
                st.caption(f"{policy['source']} · relevance {policy['score']:.2f} · {policy['sha256'][:12]}")
                st.text(policy["text"])
            if not context.get("policies"):
                st.info("No matching approved policy. Staff should supply the relevant policy before making policy commitments.")
        st.write("**Model:**", result["model_id"])
        st.write("**Model revision:**", result["model_revision"])
        st.write("**Prompt, schema and adapter checksum:**", result["prompt_sha256"])
        if result["error_message"]:
            st.text(result["error_message"])
        if result["raw_extraction"]:
            st.caption("Raw extraction — untrusted model output")
            st.code(result["raw_extraction"], language="json")
        if result["raw_response"]:
            st.caption("Original generated response — untrusted, may have been rejected")
            st.text(result["raw_response"])
        st.dataframe(pd.DataFrame(rows)[["generation_id", "prompt_version", "extraction_status",
            "response_status", "generation_ms", "created_at", "edited_at", "published_at"]], hide_index=True)
