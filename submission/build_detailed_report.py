"""Build the current report using the established academic report layout."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
code = (HERE / 'build_report.py').read_text(encoding='utf-8')
code = code.replace('BASE = Path(__file__).resolve().parent', 'BASE = Path(__file__).resolve().parents[1]')
code = code.replace('BASE / "report_qa"', 'BASE / "submission" / "detailed_report_qa"')
code = code.replace('"FeedbackOps_Complete_Project_Report.docx"', '"FeedbackOps_Detailed_Project_Report.docx"')
code = code.replace('"report_source.md"', '"FeedbackOps_Detailed_Project_Report.md"')
start = code.index('# Cover page with editable institutional details')
end = code.index('frontheading("Abstract")', start)
code = code[:start] + '''# Cover without invented institutional or student details.
p = para("Academic Project Report")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(58)
p.runs[0].font.size = Pt(14)
p = para("FeedbackOps", "Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(38)
p = para("E Commerce Customer Feedback Management\\nUsing Generative AI and MLOps", "Subtitle")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(34)
for text in ("Detailed Project Report", "Application Design and Implementation", "Machine Learning and Local Generative AI", "MLOps Monitoring and Model Lifecycle", "Testing Results and Demonstration", "", "1 November 2026"):
    p = para(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = para("Covers the four development phases and the November MLOps and usability extensions")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(32)
doc.add_page_break()

''' + code[end:]
code = code.replace('The completed automated suite passed 69 tests.', 'The latest complete automated suite passed 86 tests in 169.92 seconds. The November extension adds a shared data quality gate, descriptive data drift monitoring, local model history and validated rollback, with a separate real training and activation demonstration.')
code = code.replace('The MLOps process connects saved model and prompt identities', 'The MLOps process connects saved model and prompt identities')
code = code.replace('FeedbackOps Complete Project Report', 'FeedbackOps Detailed Project Report')
code = code.replace('Evaluate  Compare prompts  Train candidates  Review promotion', 'Data quality  Drift  Evaluate  Release  Roll back')
# The narrative has a short Markdown introduction; the Word cover and abstract
# provide that front matter, so the body starts at the first numbered chapter.
code = code.replace('lines = (BASE / "FeedbackOps_Detailed_Project_Report.md").read_text(encoding="utf-8").splitlines()', '''narrative = (BASE / "FeedbackOps_Detailed_Project_Report.md").read_text(encoding="utf-8")
narrative = narrative.replace("![Application architecture](reports/project_architecture.png)", "{{architecture}}")
for marker, filename in [("customer_screenshot","signin_preview.png"), ("support_screenshot","support_signin_preview.png"), ("mobile_screenshot","signin_mobile_preview.png")]:
    narrative = narrative.replace(f"![{marker.replace('_', ' ')}](reports/{filename})", "{{"+marker+"}}")
lines = narrative[narrative.index("# 1 Introduction"):].splitlines()''')
code = code.replace('elif line == "{{architecture}}":', '''elif line in ("{{customer_screenshot}}", "{{support_screenshot}}", "{{mobile_screenshot}}"):
        names = {"{{customer_screenshot}}": "signin_preview.png", "{{support_screenshot}}": "support_signin_preview.png", "{{mobile_screenshot}}": "signin_mobile_preview.png"}
        width = 4.8 if "mobile" in line else usable
        p = para()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        picture = p.add_run().add_picture(str(BASE/"reports"/names[line]), width=Inches(width))
        picture._inline.docPr.set("descr", names[line].replace("_", " ").replace(".png", ""))
    elif line == "{{architecture}}":''')
# Improve number-column spacing in the drift matrix.
code = code.replace('if headers[0] == "ID":', 'if headers[0] == "Signal": widths = [1.65, 2.1, 2.67]\n    if headers[0] == "ID":')
code = code.replace('if headers[0] == "ID":', 'if headers[0] == "Module": widths = [2.8, 3.62]\n    if headers[0] == "ID":')
code = code.replace('if line.startswith(("## 3.3 ", "## 13.3 ", "## 14.3 ")):', 'if line.startswith(("## 3 3 ", "## 13 3 ", "## 14 3 ")):')
code = code.replace('"## 14 3 ")):', '"## 14 3 ", "## 10 5 ")):')
# Avoid splitting table-heavy chapter endings from their final short paragraph.
code = code.replace('if re.match(r"## C\\d", line):', 'if re.match(r"## C\\d", line):')
exec(compile(code, str(HERE/'build_detailed_report.py'), 'exec'))
import shutil
shutil.copy2(HERE/'detailed_report_qa/architecture.png', HERE.parent/'reports/project_architecture.png')
