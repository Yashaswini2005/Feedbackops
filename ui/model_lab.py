import json
import pandas as pd
import streamlit as st
from backend.config import ROOT, PROMPT_VERSION
from training.prompt_regression import RESULTS_PATH, recommendation
from training.retrain import CANDIDATES
from ui.style import hero
from ui.charts import plot_comparison


def model_lab_page():
    hero("Model lab", "Test & improve AI", "Compare AI instructions and test a new complaint-sorting model before deciding whether to use it.")
    comparison_path = ROOT / "reports" / "model_comparison.json"
    with st.expander("Classifier comparison and candidate selection"):
        if comparison_path.exists():
            try:
                comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
                columns = ["algorithm", "cv_macro_f1", "cv_macro_f1_std", "holdout_accuracy", "holdout_macro_f1", "fit_ms"]
                st.dataframe(pd.DataFrame(comparison["results"])[columns], hide_index=True, width="stretch")
                plot_comparison(pd.DataFrame(comparison["results"]).set_index("algorithm")[["cv_macro_f1", "holdout_macro_f1"]], ylabel="Macro F1")
                st.caption(comparison["limitation"])
                diagnostic = comparison.get("near_duplicate_diagnostic")
                if diagnostic:
                    st.caption(f"Template similarity check: {diagnostic['holdout_rows_above_threshold']} of {diagnostic['holdout_rows']} test texts are highly similar to a training text. Review this before interpreting perfect scores.")
                st.caption(f"Compared {comparison['train_rows']} training examples using {comparison['cv_folds']} folds. Fixed test examples: {comparison['test_rows']}.")
            except (ValueError, KeyError):
                st.info("Refresh after the comparison report finishes writing.")
        else:
            st.info("Run the comparison command to measure both classifier options.")
        st.code(".\\.venv\\Scripts\\python.exe -m training.compare\n.\\.venv\\Scripts\\python.exe -m training.retrain --algorithm linear_svm", language="powershell")
    with st.expander("How does the MLOps process work?"):
        st.write("MLOps means testing, monitoring and improving the AI as part of the application.")
        st.write("1. Check saved test results in AI & service health.\n2. Review complaint categories in Manage complaints. Only explicitly approved examples can enter training.\n3. Train a candidate and compare it on the same test complaints.\n4. Review the results before an administrator switches models.")
        st.caption("A candidate is a proposed new model. The holdout is a separate set of complaints reserved for testing. A prompt is the instruction given to the response-writing AI.")
        guide = ROOT / "docs" / "phase4_mlops_process.md"
        if guide.exists():
            st.download_button("Download Phase 4 MLOps guide", guide.read_text(encoding="utf-8"), "phase4_mlops_process.md", "text/markdown")
    prompts, retraining = st.tabs(["Prompt comparison", "Reviewed retraining"])
    with prompts:
        st.caption("Historical v1/v2 results retain their original model identity. New ticket drafts use v3 with Qwen and retrieved context. Run the local AI check for fresh evidence.")
        st.code(".\\.venv\\Scripts\\python.exe -m scripts.check_ai", language="powershell")
        st.button("Refresh prompt results")
        if not RESULTS_PATH.exists():
            st.info("No prompt comparison has been run yet. The command below runs both versions on the same 30 labeled examples.")
        else:
            try:
                report = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                st.warning("The results are being updated. Refresh shortly.")
                report = None
            if report:
                done = len(report["rows"])
                st.progress(min(1, done/report["expected_calls"]), text=f"{done} / {report['expected_calls']} model calls recorded")
                if report.get("complete"):
                    st.info(recommendation(report["summary"]))
                else:
                    st.warning("Run in progress. The partial results are not a completed comparison.")
                table = []
                for version, values in report.get("summary", {}).items():
                    table.append({"Prompt": version, "Examples": values["examples"],
                        "Schema valid %": values["schema_valid"]*100 if values["schema_valid"] is not None else None,
                        "Field match %": values["field_accuracy"]*100 if values["field_accuracy"] is not None else None,
                        "Response complete %": values["response_complete"]*100 if values["response_complete"] is not None else None,
                        "Unsupported claims %": values["unsupported_claim"]*100 if values["unsupported_claim"] is not None else None})
                st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
                st.caption(f"Configured default: {PROMPT_VERSION}. Comparison does not switch prompts automatically. Field matching and claim checks are simple regression heuristics, not human-verified semantic accuracy.")
                with st.expander("Inspect individual examples"):
                    if report["rows"]:
                        choices = [f"{row['case_id']} · {row['prompt_version']}" for row in report["rows"]]
                        selected = st.selectbox("Example", range(len(choices)), format_func=lambda index: choices[index])
                        row = report["rows"][selected]
                        st.write("**Complaint:**", row["complaint"])
                        st.write("**Scores:**", row["scores"])
                        st.code(row.get("raw_extraction") or "No output", language="json")
                        st.text(row.get("raw_response") or "No response")
                st.download_button("Download prompt comparison JSON", json.dumps(report, indent=2), "prompt_comparison.json", "application/json")
        st.code(".\\.venv\\Scripts\\python.exe -m training.prompt_regression", language="powershell")
        st.caption("This is a manual local experiment and can take time on a CPU. Re-running resumes identical case/prompt/model versions. Unit tests and CI use test doubles; they do not download a language model.")
    with retraining:
        st.subheader("A reviewed path to a new model")
        st.write("1. Review the category of a real ticket in Ticket Management.\n2. Explicitly approve the verified example for training.\n3. Train a candidate from the terminal.\n4. Review its fixed-holdout results before promotion.")
        st.code(".\\.venv\\Scripts\\python.exe -m training.retrain", language="powershell")
        rows = []
        for file in sorted(CANDIDATES.glob("*/evaluation.json"), reverse=True):
            item = json.loads(file.read_text(encoding="utf-8"))
            rows.append({"Version": item["model_version"], "Reviewed examples": item["reviewed_examples_used"],
                "Accuracy": item["accuracy"], "Macro F1": item["classification_report"]["macro avg"]["f1-score"],
                "Baseline accuracy": item["baseline_accuracy"], "Eligible": item["promotion_eligible"]})
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        else:
            st.info("No candidates yet. The active classifier is unchanged.")
        st.code('.\\.venv\\Scripts\\python.exe -m training.retrain --promote "CANDIDATE_VERSION"', language="powershell")
        st.caption("Only approved labels are used. Exact normalized holdout matches are excluded. Promotion recomputes accuracy/F1, refuses regression, archives the previous model and requires an explicit command. Stop the app before promotion and restart it afterward.")
