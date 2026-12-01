"""Support-only data health and local model lifecycle views."""
import io
import json
import pandas as pd
import streamlit as st
from backend.config import ROOT, DATA_PATH, MODEL_PATH, REPORT_PATH
from backend.classifier import load_model
from backend.data_health import quality_report, recent_complaints, drift_report
from training.registry import history
from ui.style import hero
from ui.charts import plot_counts, plot_comparison

DEMO = ROOT / "reports" / "mlops_demo"


def mlops_page(account_id):
    # Enforce permissions even if called outside the normal support navigation.
    recent_complaints(account_id, 30)
    hero("MLOps control center", "Check data and manage model versions", "Inspect data quality, watch changes in complaints and review the history of model releases.")
    quality, drift, versions, guide = st.tabs(["Data quality", "Data drift", "Model versions & rollback", "Professor demo guide"])
    with quality:
        st.subheader("Is this data ready for training?")
        source = st.radio("Data to inspect", ["Current training dataset", "Practice dataset with errors", "Upload a CSV for inspection"], horizontal=True)
        frame = None
        try:
            if source == "Current training dataset": frame = pd.read_csv(DATA_PATH)
            elif source == "Practice dataset with errors": frame = pd.read_csv(ROOT/"data"/"demo"/"quality_errors.csv")
            else:
                upload = st.file_uploader("CSV with complaint_text and issue_category", type="csv")
                st.caption("Inspection only. Uploads do not replace the training dataset or enter training.")
                if upload:
                    if upload.size > 5_000_000: st.warning("Choose a CSV smaller than 5 MB.")
                    else: frame = pd.read_csv(io.BytesIO(upload.getvalue()))
            if frame is not None:
                result = quality_report(frame)
                (st.success if result["passed"] else st.error)("Ready for training" if result["passed"] else "Training blocked — fix the listed data problems")
                a,b,c,d = st.columns(4)
                a.metric("Rows checked", result["rows"])
                b.metric("Invalid complaints", result["invalid_text"])
                c.metric("Invalid labels", result["invalid_labels"])
                d.metric("Repeated complaints", result["duplicate_text"])
                if result["missing_columns"]: st.warning("Missing columns: " + ", ".join(result["missing_columns"]))
                if result["missing_categories"]: st.warning("Missing categories: " + ", ".join(result["missing_categories"]))
                if result["category_counts"]: plot_counts(pd.Series(result["category_counts"], name="Examples"))
                if result["issues"]: st.dataframe(pd.DataFrame(result["issues"]), hide_index=True, width="stretch")
                st.download_button("Download data quality report", json.dumps(result, indent=2), "data_quality.json", "application/json")
                st.caption("Checks include required columns, text length, supported labels, normalised duplicates and representation of all seven classes. Passing these checks does not establish correct labeling or representative data.")
        except (ValueError, OSError, UnicodeError) as error:
            st.error(f"Could not inspect the CSV: {error}")
    with drift:
        st.subheader("Have incoming complaints changed?")
        source = st.radio("Complaint batch", ["Recent live tickets", "Practice batch similar to training", "Practice batch with changed language"], horizontal=True)
        window = st.selectbox("Recent ticket window", [30,50,100,200], index=2)
        try:
            reference = pd.read_csv(DATA_PATH).complaint_text.tolist()
            if source == "Recent live tickets": current = recent_complaints(account_id, window).complaint_text.tolist()
            elif source == "Practice batch similar to training": current = pd.read_csv(ROOT/"data"/"demo"/"drift_similar.csv").complaint_text.tolist()
            else: current = pd.read_csv(ROOT/"data"/"demo"/"drift_changed.csv").complaint_text.tolist()
            result = drift_report(reference, current, load_model())
            if source != "Recent live tickets": st.info("Practice data only. This comparison does not insert tickets or change the model.")
            if result["status"] == "Not enough data": st.info(f"Not enough data: at least {result['minimum_rows']} valid complaints are needed in each batch. Current batch: {result['current_rows']}.")
            elif result["signals"]: st.warning("Review suggested — incoming data differs from the reference.")
            else: st.success("No threshold crossed. This does not prove the model is accurate.")
            a,b,c = st.columns(3)
            a.metric("Valid recent complaints", result["current_rows"])
            b.metric("Category mix difference", "Not enough data" if result["js_divergence"] is None else f"{result['js_divergence']:.3f}")
            c.metric("Unfamiliar words increase", "Not enough data" if result["unknown_word_increase_pp"] is None else f"{result['unknown_word_increase_pp']:+.1f} pp")
            if result["category_mix"]:
                plot_comparison(pd.DataFrame(result["category_mix"]).set_index("Category"), ylabel="Predicted share (%)")
                st.write(f"Average text length change: {result['mean_length_change_pct']:+.1f}%")
            for signal in result["signals"]: st.write("• " + signal)
            st.caption("Both batches use the same active classifier. The chart shows predicted category mix, not verified label drift. Reference: supplied synthetic training dataset. Signals are descriptive review triggers, not proof of concept drift or accuracy loss.")
            with st.expander("How are changes detected?"):
                st.write("Minimum sample: 30 valid texts in each batch. Review triggers: Jensen–Shannon divergence ≥ 0.10 for predicted category mix; absolute mean text-length change ≥ 40%; or unfamiliar word share increase ≥ 15 percentage points. These are demonstration thresholds, not statistically calibrated tests. English tokenisation can miss other-language characters.")
            st.download_button("Download drift report", json.dumps(result, indent=2), "drift_report.json", "application/json")
        except (OSError, ValueError, KeyError) as error:
            st.warning(f"Drift comparison unavailable: {error}")
    with versions:
        st.subheader("Which model is active?")
        workspace = st.radio("Model workspace", ["Live project", "Isolated demonstration"], horizontal=True)
        model, report = (MODEL_PATH, REPORT_PATH) if workspace == "Live project" else (DEMO/"models"/"classifier.joblib", DEMO/"reports"/"evaluation.json")
        if workspace == "Isolated demonstration": st.info("These are real training, promotion and rollback operations in a separate demonstration folder. They do not change the live classifier.")
        records = history(model, report)
        if records["activation_pending"]: st.error("An interrupted activation needs inspection before restarting model operations.")
        st.dataframe(pd.DataFrame(records["versions"]), hide_index=True, width="stretch")
        if records["events"]: st.dataframe(pd.DataFrame(records["events"]), hide_index=True, width="stretch")
        else: st.info("No promotions or rollbacks have been recorded in this workspace.")
        st.write("Rollback restores an archived model and its matching evaluation report. It checks file integrity, preserves the current model and records a reason.")
        if workspace == "Live project":
            active = {row["Version"] for row in records["versions"] if row["State"] == "Active"}
            archived = [row["Version"] for row in records["versions"] if row["State"] == "Archived" and row["Integrity"] == "Checksums verified" and row["Version"] not in active]
            if archived:
                version = st.selectbox("Archived version to restore", archived)
                st.code(f'.\\.venv\\Scripts\\python.exe -m training.registry --rollback "{version}" --reason "Restore previous model after review"', language="powershell")
            else: st.info("No validated archives yet. A real promotion archives the previous model. Use the isolated demonstration to show the lifecycle first.")
            st.caption("Activation is an administrator terminal action. Stop Streamlit before promotion or rollback, then restart it to clear the cached classifier. Customer tickets and their original prediction versions remain unchanged.")
        st.code(".\\.venv\\Scripts\\python.exe -m scripts.mlops_demo", language="powershell")
        st.download_button("Download model version history", json.dumps(records, indent=2), "model_history.json", "application/json")
    with guide:
        st.write("The teacher guide explains the three features, a demonstration script, viva answers and GitHub setup.")
        path = ROOT/"MLOPS_TEACHER_GUIDE.md"
        if path.exists():
            text = path.read_text(encoding="utf-8")
            st.download_button("Download professor demonstration guide", text, path.name, "text/markdown")
        st.code(".\\.venv\\Scripts\\python.exe -m training.data_quality\n.\\.venv\\Scripts\\python.exe -m scripts.mlops_demo\n.\\.venv\\Scripts\\python.exe -m pytest -q", language="powershell")
