from pathlib import Path
import json,re
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/genai_report'
pages=json.loads((OUT/'report_content.json').read_text(encoding='utf-8'))
TAB='t.0'
items=[]; text=''; images=[]
def add(kind,value,**extra):
    global text
    start=1+len(text.encode('utf-16-le'))//2
    value=value+'\n'
    text+=value
    items.append(dict(kind=kind,text=value,start=start,end=1+len(text.encode('utf-16-le'))//2,**extra))
for n,page in enumerate(pages):
    if n: add('h1',page['title'],pagebreak=True,page=n+1)
    for b in page['blocks']:
        if b['kind']=='image':
            p=Path(b['file']); im=Image.open(p)
            maxh=b['height']; maxw=468
            if p.name=='signin.png':maxh=230
            if p.name=='customer_home.png':maxh=235
            if p.name=='staff_ai.png':maxh=330
            scale=min(maxw/im.width,maxh/im.height)
            add('image','\u25a0',file=str(p),w=im.width*scale,h=im.height*scale)
            images.append(str(p))
            if b['caption']:add('caption',b['caption'])
        else:
            value=b['text']
            if n==1 and b['kind']=='p': value=re.sub(r'\s*\.{3,}\s*','\t',value)
            add(b['kind'],value,smallpage=(n==1))

def ran(a,b):return dict(startIndex=a,endIndex=b,tabId=TAB)
def para(it,style):return {'updateParagraphStyle':{'range':ran(it['start'],it['end']),'paragraphStyle':style,'fields':','.join(style)}}
def ts(it,style):return {'updateTextStyle':{'range':ran(it['start'],it['end']-1),'textStyle':style,'fields':','.join(style)}}
requests=[{'insertText':{'location':{'index':1,'tabId':TAB},'text':text}},
 {'updateDocumentStyle':{'documentStyle':{'documentSize':{'width':{'magnitude':612,'unit':'PT'},'height':{'magnitude':792,'unit':'PT'}},'marginTop':{'magnitude':54,'unit':'PT'},'marginBottom':{'magnitude':54,'unit':'PT'},'marginLeft':{'magnitude':72,'unit':'PT'},'marginRight':{'magnitude':72,'unit':'PT'}},'fields':'documentSize,marginTop,marginBottom,marginLeft,marginRight'}},
 {'updateTextStyle':{'range':ran(1,items[-1]['end']),'textStyle':{'weightedFontFamily':{'fontFamily':'Times New Roman'},'fontSize':{'magnitude':12,'unit':'PT'},'foregroundColor':{'color':{'rgbColor':{'red':0,'green':0,'blue':0}}}},'fields':'weightedFontFamily,fontSize,foregroundColor'}},
 {'updateParagraphStyle':{'range':ran(1,items[-1]['end']),'paragraphStyle':{'alignment':'JUSTIFIED','lineSpacing':110,'spaceAbove':{'magnitude':0,'unit':'PT'},'spaceBelow':{'magnitude':6,'unit':'PT'},'avoidWidowAndOrphan':True},'fields':'alignment,lineSpacing,spaceAbove,spaceBelow,avoidWidowAndOrphan'}}]
for it in items:
    k=it['kind']
    if k in ('h1','h1_inline','h2'):
        requests.append(para(it,{'namedStyleType':'HEADING_2' if k=='h2' else 'HEADING_1','alignment':'START','keepWithNext':True,'spaceAbove':{'magnitude':9 if k=='h2' else 0,'unit':'PT'},'spaceBelow':{'magnitude':7,'unit':'PT'},'pageBreakBefore':bool(it.get('pagebreak'))}))
        requests.append(ts(it,{'fontSize':{'magnitude':14 if k=='h2' else 18,'unit':'PT'},'bold':True}))
    elif k.startswith('cover'):
        requests.append(para(it,{'alignment':'CENTER','spaceAbove':{'magnitude':7,'unit':'PT'},'spaceBelow':{'magnitude':12,'unit':'PT'},'keepWithNext':True}))
        requests.append(ts(it,{'fontSize':{'magnitude':22 if k=='cover' else 14,'unit':'PT'},'bold':k!='cover_small'}))
    elif k=='image':
        requests.append(para(it,{'alignment':'CENTER','keepWithNext':True,'lineSpacing':100,'spaceAbove':{'magnitude':3,'unit':'PT'},'spaceBelow':{'magnitude':4,'unit':'PT'}}))
    elif k=='caption':
        requests.append(para(it,{'alignment':'CENTER','keepLinesTogether':True,'spaceBelow':{'magnitude':8,'unit':'PT'}}))
        requests.append(ts(it,{'fontSize':{'magnitude':10,'unit':'PT'},'italic':True}))
    elif k=='code':
        requests.append(para(it,{'alignment':'START','lineSpacing':110,'spaceBelow':{'magnitude':1,'unit':'PT'},'keepWithNext':True}))
        requests.append(ts(it,{'weightedFontFamily':{'fontFamily':'Courier New'},'fontSize':{'magnitude':9.5,'unit':'PT'}}))
    elif k=='bullet':
        requests.append(para(it,{'alignment':'START','spaceBelow':{'magnitude':5,'unit':'PT'}}))
        requests.append({'createParagraphBullets':{'range':ran(it['start'],it['end']),'bulletPreset':'BULLET_DISC_CIRCLE_SQUARE'}})
    if k=='small' or it.get('smallpage') and k=='p':
        requests.append(ts(it,{'fontSize':{'magnitude':10.5,'unit':'PT'}}))
        requests.append(para(it,{'alignment':'START','lineSpacing':110}))
    if '\t' in it['text']:
        requests.append(para(it,{'tabStops':[{'alignment':'END','offset':{'magnitude':468,'unit':'PT'}}]}))

# Replace one-character image markers with native inline image objects: net index shift = 0.
image_requests=[]
for it in reversed(items):
    if it['kind']=='image':
        image_requests.extend([
          {'insertInlineImage':{'location':{'index':it['start'],'tabId':TAB},'uri':it['file'],'objectSize':{'width':{'magnitude':it['w'],'unit':'PT'},'height':{'magnitude':it['h'],'unit':'PT'}}}},
          {'deleteContentRange':{'range':ran(it['start']+1,it['start']+2)}}])
(OUT/'native_requests.json').write_text(json.dumps({'requests':requests,'image_requests':image_requests,'image_uris':sorted(set(images)),'items':items},ensure_ascii=False),encoding='utf-8')
print('Prepared',len(requests),'formatting requests and',len(image_requests)//2,'images')
