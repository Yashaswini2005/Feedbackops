import pandas as pd
import streamlit as st
from backend import monitoring
from backend.config import PROMPT_VERSION
from ui.style import hero
from ui.charts import plot_counts, plot_confusion


def metric(column, title, value, suffix="", digits=1):
    column.metric(title, "Not enough data" if value is None else f"{value:,.{digits}f}{suffix}")


def monitoring_page(account_id):
    hero("MLOps: checking how the AI works", "AI & service health", "Check complaint sorting, AI response quality and support activity. These numbers come from saved tests and ticket records.")
    st.button("Refresh monitoring")
    snapshot = monitoring.monitoring_snapshot(account_id)
    report = monitoring.read_evaluation()
    ml, ai, operations, versions = st.tabs(["Complaint sorting", "AI responses", "Support activity", "Versions & definitions"])
    with ml:
        st.write("**How well are complaints sorted?** Offline scores use saved test complaints. Live accuracy uses categories checked by support. Confidence is the model's certainty, not a guarantee.")
        cols = st.columns(3)
        metric(cols[0], "Offline accuracy", None if report is None else report["accuracy"]*100, "%")
        metric(cols[1], "Offline macro F1", None if report is None else report["classification_report"]["macro avg"]["f1-score"], digits=3)
        metric(cols[2], "Verified live accuracy", snapshot["live_accuracy"], "%")
        st.caption(f"Live accuracy uses {snapshot['verified_count']} staff-verified labels. This reviewed subset can be biased and does not establish overall live accuracy.")
        cols = st.columns(4)
        cols[0].metric("Total predictions", snapshot["total_predictions"])
        metric(cols[1], "Correction rate", snapshot["correction_rate"], "%")
        metric(cols[2], "Low confidence", snapshot["low_confidence_pct"], "%")
        metric(cols[3], "Average ML processing", snapshot["average_processing_ms"], " ms")
        if len(snapshot["predictions"]):
            st.subheader("Confidence distribution")
            buckets = pd.cut(snapshot["predictions"].confidence, bins=[0,.2,.4,.6,.8,1], include_lowest=True)
            counts = buckets.value_counts(sort=False)
            counts.index = counts.index.astype(str)
            plot_counts(counts)
        if report:
            st.subheader("Held-out confusion matrix")
            labels = report["confusion_matrix_labels"]
            st.dataframe(pd.DataFrame(report["confusion_matrix"], index=labels, columns=labels), width="stretch")
            plot_confusion(pd.DataFrame(report["confusion_matrix"], index=labels, columns=labels))
            st.caption("Rows: actual category. Columns: predicted category. Offline results use synthetic held-out data.")
    with ai:
        st.write("**Are AI drafts being created successfully?** These figures track generation and format checks. Support still needs to check the content before publishing.")
        cols = st.columns(4)
        cols[0].metric("GenAI requests", snapshot["genai_requests"])
        cols[1].metric("Successful generations", snapshot["genai_successes"])
        cols[2].metric("Failed / rejected", snapshot["genai_failures"])
        cols[3].metric("Pending", snapshot["genai_pending"])
        cols = st.columns(4)
        metric(cols[0], "Valid extraction schema", snapshot["json_validity_pct"], "%")
        cols[1].metric("Invalid JSON / schema", snapshot["invalid_json"])
        metric(cols[2], "Average generation", None if snapshot["average_generation_ms"] is None else snapshot["average_generation_ms"]/1000, " s")
        cols[3].metric("Human-edited responses", snapshot["human_edited_responses"])
        st.caption("Success requires both tasks to pass validation. Failed/rejected includes unavailable models and invalid outputs. Manual-only responses are excluded from model request counts. Validation is not a factual-accuracy score.")
        frame = snapshot["generations"]
        cohorts = monitoring.generation_cohorts(frame)
        if len(cohorts):
            st.subheader("Results by model and prompt")
            st.dataframe(cohorts, hide_index=True, width="stretch")
            st.caption("The summary includes saved history. This breakdown separates earlier models from Qwen. Timing covers both tasks and any validation correction, including failed attempts.")
        if len(frame):
            st.subheader("Generation attempts")
            st.dataframe(frame[["generation_id", "ticket_id", "prompt_version", "extraction_status", "response_status", "generation_ms", "created_at"]], hide_index=True, width="stretch")
    with operations:
        st.write("**How is support progressing?** Check open work, recorded resolution times and customer ratings.")
        cols = st.columns(4)
        cols[0].metric("Total tickets", snapshot["total_tickets"])
        cols[1].metric("Unresolved", snapshot["unresolved_tickets"])
        metric(cols[2], "Average resolution", snapshot["average_resolution_minutes"], " min")
        metric(cols[3], "Customer rating", snapshot["customer_satisfaction"], " / 5")
        table = monitoring.sla_table(snapshot["tickets"])
        if len(table):
            st.subheader("Resolution target overview")
            plot_counts(table.sla_state.value_counts())
            st.caption("Demo targets: Critical 60, High 240, Medium 480, Low 1,440 minutes from ticket creation. Reopened tickets retain creation time. These are internal academic targets, not delivery/refund promises.")
            st.dataframe(table[["ticket_id", "priority", "status", "target_minutes", "sla_state"]], hide_index=True, width="stretch")
    with versions:
        st.write("**Active ML model:**", report["model_version"] if report else "No matching evaluation report available")
        st.write("**Default GenAI prompt:**", PROMPT_VERSION)
        st.write("**Model dataset checksum:**", report["dataset_sha256"] if report else "Not available")
        st.info("Offline accuracy measures a fixed labeled test set. Verified live accuracy measures only reviewed tickets. Customer satisfaction measures support experience, not classification accuracy.")
        st.write("Correction rate counts distinct tickets with at least one correction. ML processing time excludes local GenAI time. Resolution time is measured from ticket creation to the latest resolution; reopened unresolved tickets are excluded.")
