"""Render internal page images and extract report text for final layout review."""
from pathlib import Path
import json
import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'submission/detailed_report_qa'
PAGES = QA / 'verified_pages'
PAGES.mkdir(exist_ok=True)
pdf = pdfium.PdfDocument(str(QA / 'FeedbackOps_Detailed_Project_Report.pdf'))
texts, images = [], []
for index, page in enumerate(pdf):
    path = PAGES / f'page-{index+1:02}.png'
    picture = page.render(scale=1.5).to_pil()
    picture.save(path)
    images.append(picture.resize((397,562)))
    texts.append(page.get_textpage().get_text_range())
(QA/'report_text.txt').write_text('\n\n'.join(texts), encoding='utf-8')
for start in range(0,len(images),9):
    sheet = Image.new('RGB', (1251,1776), '#dddddd')
    draw = ImageDraw.Draw(sheet)
    for offset,picture in enumerate(images[start:start+9]):
        x,y = (offset%3)*417+10, (offset//3)*592
        sheet.paste(picture,(x,y+25))
        draw.text((x,y+8),str(start+offset+1),fill='black')
    sheet.save(QA/f'final-contact-{start//9+1}.png')
doc = Document(ROOT/'FeedbackOps_Detailed_Project_Report.docx')
result = {'pages':len(pdf), 'tables':len(doc.tables), 'figures':len(doc.inline_shapes),
          'page_words':[len(text.split()) for text in texts]}
(QA/'structure.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
for i,text in enumerate(texts):
    print(i+1, len(text.split()),text[:75].replace('\r',' ').replace('\n',' '))
