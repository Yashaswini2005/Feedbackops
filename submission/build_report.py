"""Build the submission report from the reviewed project narrative."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
QA = BASE / "report_qa"
QA.mkdir(exist_ok=True)
OUTPUT = BASE / "FeedbackOps_Complete_Project_Report.docx"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.top_margin = sec.bottom_margin = Inches(.75)
sec.left_margin = Inches(1)
sec.right_margin = Inches(.85)
sec.header_distance = sec.footer_distance = Inches(.4)
sec.different_first_page_header_footer = True
usable = 6.42

for name in ("Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3", "Caption"):
    s = doc.styles[name]
    s.font.name = "Times New Roman"
    s.font.color.rgb = RGBColor(0, 0, 0)
    s.font.size = Pt(11)
    s.paragraph_format.space_after = Pt(6)
    s.paragraph_format.line_spacing = 1.08
    fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in list(fonts.attrib):
        if "theme" in attr.lower(): del fonts.attrib[attr]
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn("w:"+attr), "Times New Roman")
doc.styles["Title"].font.size = Pt(30)
doc.styles["Subtitle"].font.size = Pt(16)
for name, size in (("Heading 1", 17), ("Heading 2", 12.5), ("Heading 3", 11.5)):
    s = doc.styles[name]
    s.font.size = Pt(size)
    s.font.bold = True
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.space_before = Pt(9)
    s.paragraph_format.space_after = Pt(6)
doc.styles["Heading 1"].paragraph_format.page_break_before = True
doc.styles["Caption"].font.size = Pt(10)
doc.styles["Caption"].font.italic = True

def field(paragraph, instruction, cached=""):
    r = paragraph.add_run()
    begin, code, separate, end = (OxmlElement("w:"+x) for x in ("fldChar", "instrText", "fldChar", "fldChar"))
    begin.set(qn("w:fldCharType"), "begin")
    code.set(qn("xml:space"), "preserve")
    code.text = " " + instruction + " "
    separate.set(qn("w:fldCharType"), "separate")
    end.set(qn("w:fldCharType"), "end")
    r._r.extend([begin, code, separate])
    if cached:
        t = OxmlElement("w:t")
        t.text = cached
        r._r.append(t)
    r._r.append(end)

hp = sec.header.paragraphs[0]
hp.text = "FeedbackOps   Project Report"
hp.runs[0].font.size = Pt(9)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run("Page ").font.size = Pt(9)
field(fp, "PAGE")

def para(text="", style=None):
    p = doc.add_paragraph(style=style)
    p.add_run(text)
    p.paragraph_format.widow_control = True
    return p

def frontheading(text):
    p = para(text)
    p.runs[0].font.bold = True
    p.runs[0].font.size = Pt(17)
    p.paragraph_format.space_after = Pt(15)
    p.paragraph_format.keep_with_next = True
    return p

def table(headers, rows):
    n = len(headers)
    t = doc.add_table(rows=1, cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    if n == 2:
        widths = [2.1, 4.32]
    elif n == 3:
        widths = [1.85, 2.27, 2.3]
    elif n == 4:
        widths = [1.85, 1.5, 1.5, 1.57]
    elif n == 5:
        widths = [1.9, 1.1, 1.1, 1.1, 1.22]
    else:
        widths = [usable/n]*n
    if headers[0] == "ID": widths = [.6, 3.25, 2.57]
    if headers[0] in ("Category", "Measure") and n == 3: widths = [3.02, 1.7, 1.7]
    if headers[0] == "Current status": widths = [1.55, 4.87]
    if headers[0] == "Table": widths = [1.65, 1.4, 3.37]
    for c, w in zip(t.columns, widths): c.width = Inches(w)
    for row in [headers]+rows:
        cells = t.rows[0].cells if row is headers else t.add_row().cells
        idx = len(t.rows)-1 if row is not headers else 0
        for j, (cell, text) in enumerate(zip(cells, row)):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr()
            margins = OxmlElement("w:tcMar")
            for edge in ("top", "left", "bottom", "right"):
                el = OxmlElement("w:"+edge)
                el.set(qn("w:w"), "80" if edge in ("left", "right") else "65")
                el.set(qn("w:type"), "dxa")
                margins.append(el)
            tcpr.append(margins)
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), "233D5B" if idx == 0 else "F3F5F7" if idx % 2 else "FFFFFF")
            tcpr.append(shade)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.06
            if j and (n >= 4 or headers[0] in ("Category", "Measure", "Verification stage")):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(text)
            run.font.size = Pt(10)
            if idx == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
        pr = t.rows[idx]._tr.get_or_add_trPr()
        pr.append(OxmlElement("w:cantSplit"))
        if idx == 0: pr.append(OxmlElement("w:tblHeader"))
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:"+edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "D9D9D9")
        borders.append(el)
    t._tbl.tblPr.append(borders)

# Cover page with editable institutional details rather than invented names.
p = para("B Sc Computer Science Project Report")
p.paragraph_format.space_before = Pt(30)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.runs[0].font.size = Pt(14)
p = para("FeedbackOps", "Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(35)
p = para("E Commerce Customer Feedback Management System\nUsing Generative AI and MLOps", "Subtitle")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(28)
for text in ("Submitted by", "[Student name]", "Register number  [Register number]", "", "Under the guidance of", "[Guide name and designation]", "", "[Department name]", "[College name]", "[University name]", "Academic year  [Academic year]"):
    p = para(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if text.startswith("["):
        p.runs[0].italic = True
para("Report date  15 October 2026").alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_page_break()

frontheading("Abstract")
para("FeedbackOps is a local e-commerce customer feedback management application that integrates complaint tracking, machine learning, Generative AI and MLOps. Customers can register, submit complaints, follow updates, reply to support and confirm or reopen a resolution. Support staff can review predicted categories, record investigation evidence, edit generated responses and publish approved updates. Streamlit provides one role-aware interface, Python functions implement services and SQLite preserves the complaint lifecycle.")
para("The classification pipeline uses TF-IDF word and bigram features with Logistic Regression. It was trained on 600 of the supplied 750 synthetic complaints and evaluated on a fixed stratified holdout of 150. Recorded accuracy and macro F1 were both 1.000 on that synthetic test set. Genuine local SmolLM2 inference performs structured extraction and response drafting. A completed comparison of two prompt versions used 30 labeled cases per version and exposed limitations in structure, completeness and content. Consequently, drafts require staff review before publication.")
para("The MLOps process connects saved model and prompt identities to prediction records, monitoring, verified labels, approved-example retraining and explicit candidate promotion. The completed automated suite passed 69 tests. The project demonstrates a reproducible local support workflow with reviewable AI assistance. Its synthetic evaluation does not establish production accuracy, and its generation results do not justify autonomous customer responses or external business actions.")
frontheading("Abbreviations")
table(["Term", "Meaning"], [["AI", "Artificial Intelligence"], ["ML", "Machine Learning"], ["MLOps", "Machine Learning Operations"], ["TF-IDF", "Term Frequency Inverse Document Frequency"], ["GenAI", "Generative Artificial Intelligence"], ["JSON", "JavaScript Object Notation"], ["CI", "Continuous Integration"], ["SLA", "Service Level Agreement"], ["CPU", "Central Processing Unit"]])
doc.add_page_break()
frontheading("Contents")
field(para(), 'TOC \\o "1-1" \\h \\z \\u', "Update this table in Word to display chapter page numbers")

def architecture():
    im = Image.new("RGB", (1800, 850), "white")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 34)
    small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 29)
    def box(xy, lines, fill="#f4f6f8"):
        xy = (xy[0], int(xy[1]*.8), xy[2], int(xy[3]*.8))
        d.rounded_rectangle(xy, radius=15, fill=fill, outline="#233d5b", width=3)
        x, y, r, b = xy
        total = len(lines)*44
        for i, line in enumerate(lines):
            d.text(((x+r)/2, (y+b-total)/2+i*44+22), line, font=font if i == 0 else small, fill="black", anchor="mm")
    def arrow(x,y,x2,y2):
        y, y2 = int(y*.8), int(y2*.8)
        d.line((x,y,x2,y2), fill="#233d5b", width=4)
        d.polygon([(x2,y2),(x2-11,y2-20),(x2+11,y2-20)], fill="#233d5b")
    box((60,30,850,170),["Customer portal", "Submit  Track  Reply  Give feedback"])
    box((950,30,1740,170),["Support workspace", "Review  Respond  Resolve  Monitor"])
    arrow(450,170,450,230); arrow(1350,170,1350,230)
    box((60,230,1740,370),["Streamlit application and Python services", "Validate input  Check access  Apply workflow rules"])
    arrow(450,370,450,440); arrow(1350,370,1350,440)
    box((60,440,850,590),["Complaint classifier", "TF-IDF and Logistic Regression"])
    box((950,440,1740,590),["Local language model", "Extraction and response drafts"])
    arrow(450,590,450,660); arrow(1350,590,1350,660)
    box((60,660,1740,810),["SQLite operational records", "Tickets  Predictions  History  Actions  Drafts  Reviewed labels"])
    arrow(900,810,900,880)
    box((60,880,1740,1030),["Monitoring and model improvement", "Evaluate  Compare prompts  Train candidates  Review promotion"])
    path = QA / "architecture.png"
    im.save(path)
    p = para()
    p.paragraph_format.keep_with_next = True
    r = p.add_run()
    pic = r.add_picture(str(path), width=Inches(usable))
    pic._inline.docPr.set("descr", "Logical architecture connecting role-aware Streamlit pages, backend services, two AI components, SQLite and monitoring")

lines = (BASE / "report_source.md").read_text(encoding="utf-8").splitlines()
i = 0
while i < len(lines):
    line = lines[i]
    if not line.strip():
        i += 1
        continue
    if line.startswith("# "):
        doc.add_heading(line[2:], 1)
    elif line.startswith("## "):
        h = doc.add_heading(line[3:], 2)
        if line.startswith(("## 3.3 ", "## 13.3 ", "## 14.3 ")):
            h.paragraph_format.page_break_before = True
        if re.match(r"## C\d", line):
            h.paragraph_format.space_before = Pt(5)
            h.paragraph_format.space_after = Pt(2)
    elif line == "{{architecture}}":
        architecture()
    elif line.startswith("```"):
        code = []
        i += 1
        while i < len(lines) and not lines[i].startswith("```"):
            code.append(lines[i]); i += 1
        p = para("\n".join(code))
        p.paragraph_format.line_spacing = 1.05
        for r in p.runs:
            r.font.name = "Consolas"
            r.font.size = Pt(9)
    elif line.startswith("| "):
        headers = [x.strip() for x in line.strip("|").split("|")]
        rows = []
        i += 2
        while i < len(lines) and lines[i].startswith("| "):
            rows.append([x.strip() for x in lines[i].strip("|").split("|")]); i += 1
        table(headers, rows)
        continue
    elif line.startswith("- "):
        para(line[2:], "List Bullet")
    elif re.match(r"^\d+\. ", line):
        para(re.sub(r"^\d+\. ", "", line), "List Number")
    else:
        para(line)
    i += 1

settings = doc.settings.element
for el in list(settings.findall(qn("w:updateStyles"))):
    settings.remove(el)
upstyles = OxmlElement("w:updateStyles")
upstyles.set(qn("w:val"), "false")
settings.append(upstyles)
for style in doc.styles:
    for border in style.element.findall('.//' + qn('w:pBdr')):
        border.getparent().remove(border)
doc.styles["Subtitle"].font.italic = False
subtitle_props = doc.styles["Subtitle"].element.get_or_add_rPr()
spacing = subtitle_props.find(qn("w:spacing"))
if spacing is not None:
    subtitle_props.remove(spacing)
update = OxmlElement("w:updateFields")
update.set(qn("w:val"), "true")
settings.append(update)
doc.core_properties.title = "FeedbackOps Complete Project Report"
doc.core_properties.subject = "E Commerce Customer Feedback Management Using Generative AI and MLOps"
doc.core_properties.author = ""
doc.core_properties.keywords = "FeedbackOps Streamlit SQLite classification Generative AI MLOps"
doc.save(OUTPUT)
words = len((BASE/"report_source.md").read_text(encoding="utf-8").split())
print(f"Created {OUTPUT}\nSource word count: {words}")
