import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from 'file:///C:/Users/Vinayaka/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
import {defineLayoutSlot,fillLayoutSlot,addSlideNumber} from 'file:///C:/Users/Vinayaka/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations/container_tools/native_layout_slots.mjs';
import {makeSpeakerNotesParagraphs,finalizePresentation} from 'file:///C:/Users/Vinayaka/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations/container_tools/artifact_tool_utils.mjs';
const root='C:/Users/Vinayaka/OneDrive/Documents/New project/FeedbackOps';
const tmp=path.join(root,'tmp/viva_slides');
const skill='C:/Users/Vinayaka/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const py='C:/Users/Vinayaka/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
const C={navy:'#172343',purple:'#7050D8',lav:'#EDE8FC',ink:'#24304A',muted:'#65718A',paper:'#F8F9FC',white:'#FFFFFF',teal:'#137E82'};
const font='Arial';
const p=Presentation.create({slideSize:{width:1280,height:720}});
function box(s,name,text,x,y,w,h,size=22,color=C.ink,bold=false,fill='none'){
 const b=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:'none',width:0}});
 b.text=text;b.text.style={fontFamily:font,fontSize:`${size}pt`,color,bold,verticalAlignment:'top',insets:0};return b;
}
function rect(s,x,y,w,h,fill){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:'none',width:0}});}
const master=p.masters.add('Academic body');
addSlideNumber(master,{position:{left:1180,top:665,width:40,height:25},style:{fontFamily:font,fontSize:'10pt',color:C.muted,alignment:'right'}});
const layout=p.layouts.add('Body');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:70,top:48,width:1140,height:64},style:{fontFamily:font,fontSize:'32pt',bold:true,color:C.navy,insets:0}});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:70,top:123,width:1140,height:58},style:{fontFamily:font,fontSize:'18pt',color:C.muted,insets:0}});
function slide(title,sub,bg=C.paper){const s=p.slides.add({layoutId:layout.id});s.background.fill=bg;fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subSlot,sub);return s;}
function note(s,cues,sources=[]){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
function row(s,n,head,detail,y,x=76,w=1100){box(s,'Step number',n,x,y,55,48,27,C.purple,true);box(s,'Panel heading',head,x+82,y,w-82,38,22,C.navy,true);box(s,'Explanation',detail,x+82,y+43,w-82,56,18,C.muted);}
// 1: restrained academic cover with the supplied university logo.
{
const s=p.slides.add();s.background.fill=C.navy;rect(s,850,0,430,720,C.lav);
box(s,'Title','FeedbackOps',70,122,750,100,52,C.white,true);
box(s,'Subtitle','An AI-Powered E-Commerce\nComplaint Management System',74,247,735,125,27,C.white);
box(s,'Course','MLOps project presentation',74,406,700,45,21,'#CBBDF8');
box(s,'Team','Yashaswini M (1RVU23BSC178)\nS Kusuma (1RVU23BSC123)',74,510,720,90,20,C.white);
box(s,'Institution','SOCSE\nB.Sc. (Hons.)',908,453,300,100,21,C.navy,true);
const bytes=await fs.readFile(path.join(root,'output/genai_report/figures/rv_logo.png'));
s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt:'RV University logo',fit:'contain',position:{left:892,top:215,width:340,height:166}});
note(s,['Good morning. We are Yashaswini and Kusuma from RV University. Our project helps an online shopping support team handle customer complaints. Today we will explain how we build, check, use and maintain its machine learning model.'],['FeedbackOps project implementation and team details supplied by the presenters.']);
}
// 2
{
const s=slide('Introduction','A local support application for customers and support staff');
box(s,'Main explanation','Customers submit a complaint.\nStaff review it and record a solution.',76,220,670,145,29,C.navy,true);
box(s,'AI explanation','Machine learning suggests the complaint category.\nLocal Generative AI prepares a reply for staff review.',76,410,670,110,21,C.ink);
rect(s,850,220,3,350,C.purple);
box(s,'Panel heading','Two different AI jobs',900,220,310,42,21,C.navy,true);
box(s,'Classifier label','Classifier',900,295,310,35,20,C.purple,true);
box(s,'Classifier explanation','Finds the complaint category',900,338,300,70,19,C.ink);
box(s,'GenAI label','Generative AI',900,432,310,35,20,C.purple,true);
box(s,'GenAI explanation','Writes a suggested response',900,475,300,75,19,C.ink);
note(s,['A classifier chooses a label, such as Payment or Delivery. The language model writes text. These are separate tasks.','We train the complaint classifier. We run the pre-trained Qwen3-1.7B model through Ollama. We do not fine-tune Qwen3.','The application runs locally with Streamlit, Python and SQLite. Staff approve AI-assisted replies before customers can see them.'],['backend/classifier.py, training/train.py, backend/genai_service.py, backend/ollama_client.py']);
}
// 3
{
const s=slide('Problem statement','How can we help staff handle complaints and keep the model reliable?');
row(s,'01','Complaints arrive as free text','The same issue can appear in many different words.',215);
row(s,'02','AI replies can miss important details','A general or incorrect answer can confuse the customer.',350);
row(s,'03','Models need care after training','New complaint patterns can make an old model less useful.',485);
note(s,['For example, a customer may say money was deducted twice, while another says duplicate payment. Both describe a payment issue.','A saved model alone is not the whole project. We also need to check incoming data, review mistakes and keep earlier model versions.','Drift monitoring suggests a review. It does not prove that the model is wrong or automatically start retraining.'],['backend/data_health.py, ui/mlops.py, backend/genai.py']);
}
// 4
{
const s=slide('Project objectives','Support the full complaint workflow and maintain the classifier');
row(s,'01','Organise complaints','Predict a category and help staff find the right ticket.',207);
row(s,'02','Prepare useful replies','Use the complaint, recent messages and approved policy text.',315);
row(s,'03','Keep people in control','Staff check replies and approve examples for retraining.',423);
row(s,'04','Track model changes','Check data, compare models and restore an earlier version when needed.',531);
note(s,['Our aim is to connect useful AI assistance with a controlled support process.','A staff member can correct a category. Only examples explicitly approved for training enter the reviewed retraining dataset.','We keep the existing tickets when we change the classifier. An AI-generated draft does not automatically resolve a complaint.'],['training/retrain.py, backend/workflow.py, ui/support.py, training/registry.py']);
}
// 5: editable process diagram.
{
const s=slide('Methodology','The customer, classifier, local AI and staff share one ticket workflow');
const nodes=[['1','Submit complaint','Save ticket in SQLite'],['2','Predict category','TF-IDF + Logistic Regression'],['3','Prepare AI draft','Qwen3 + approved policy'],['4','Review and resolve','Staff approve the reply']];
nodes.forEach((n,i)=>{let x=70+i*300;rect(s,x,255,258,185,i===3?C.navy:C.lav);box(s,'Process number',n[0],x+18,270,50,43,24,i===3?C.white:C.purple,true);box(s,'Panel heading',n[1],x+18,322,225,40,19,i===3?C.white:C.navy,true);box(s,'Process detail',n[2],x+18,375,222,60,17,i===3?'#D8DFF2':C.ink);if(i<3)s.shapes.add({geometry:'rightArrow',position:{left:x+267,top:326,width:24,height:25},fill:C.purple,line:{style:'solid',fill:'none',width:0}});});
box(s,'Training data','750 synthetic complaints across 7 categories',76,495,1120,40,23,C.navy,true);
box(s,'Evaluation','600 training records and 150 fixed test records\nEvaluate accuracy, F1 score and the confusion matrix',76,553,1120,75,19,C.muted);
note(s,['TF-IDF converts complaint words into numbers. Logistic Regression learns how those numbers relate to the seven complaint categories.','We use a fixed split with random seed 42. The test records stay outside training so we can compare model versions on the same benchmark.','A confusion matrix shows which categories the model confuses. F1 balances precision and recall. Synthetic data can be easier than real complaints, so high scores do not establish real-world accuracy.','RAG means retrieving approved policy text before asking the language model to write a reply. Staff still check the result.'],['training/train.py: build_pipeline and train; supplied feedbackops_750_synthetic.csv; backend/rag.py; backend/genai_service.py']);
}
// 6
{
const s=slide('MLOps in FeedbackOps','MLOps means looking after the model throughout its life');
const items=[['Data quality','Find missing text, invalid labels and repeated complaints.'],['Data drift','Compare recent complaints with the training reference.'],['Reviewed retraining','Train a candidate using staff-approved examples.'],['Versioning and rollback','Keep model history and restore an earlier valid version.'],['GitHub Actions','Run data checks, training, tests and evaluation on code changes.']];
items.forEach((a,i)=>{const y=207+i*83;box(s,'Panel heading',a[0],76,y,340,42,21,C.purple,true);box(s,'Feature explanation',a[1],440,y,760,65,19,C.ink);});
note(s,['Data quality asks whether the data is usable. The training gate blocks data with listed errors. A passing check does not prove every label is correct.','Data drift asks whether new complaints look different. The dashboard checks predicted category mix, unfamiliar words and text length. It needs at least 30 valid texts in each batch. These are review signals, not proof of accuracy loss.','Retraining creates a candidate. We can compare Logistic Regression with calibrated Linear SVM on the same holdout. Human approval is required before promotion.','Version history stores model identity and matching evaluation evidence. Rollback restores an archived model and its report after integrity checks. Restart the app after activation to clear its cached classifier.','GitHub Actions performs continuous integration. It saves check results. The workflow does not automatically deploy a live model or run the full local language model.','For the demo, open the MLOps control center: show Data quality, then Data drift, then Model versions and rollback. Use the isolated demonstration for version changes.'],['ui/mlops.py; backend/data_health.py; training/retrain.py; training/registry.py; .github/workflows/ci.yml']);
}
// 7
{
const s=slide('Future work and conclusion','The current project connects complaint handling with model maintenance');
box(s,'Panel heading','Future work',76,220,520,46,25,C.purple,true);
const future=['Evaluate on independently reviewed real complaints.','Improve replies using approved company policies.','Tune monitoring thresholds using more evidence.'];
future.forEach((t,i)=>box(s,'Future item',t,76,305+i*92,500,84,21,C.ink));
rect(s,635,221,3,360,C.purple);
box(s,'Panel heading','Conclusion',710,220,490,46,25,C.purple,true);
box(s,'Conclusion text','FeedbackOps helps staff organise complaints and prepare replies.\n\nMLOps adds data checks, monitoring and controlled model updates.\n\nStaff remain responsible for the final reply and resolution.',710,305,490,280,22,C.navy);
box(s,'Closing','Thank you. Questions?',710,625,480,35,19,C.muted);
note(s,['Our main result is a connected local application with a review process and visible model maintenance features.','We should not claim perfect accuracy or automatic refunds. The data is synthetic, AI can make mistakes, and the system has no live payment or courier integration.','Our next step is better independently reviewed data and stronger evaluation of reply relevance and factual accuracy.','If asked what makes this MLOps: explain the lifecycle after training, especially data checks, drift signals, candidate comparison, version history and rollback.'],['ui/mlops.py; training/registry.py; backend/genai.py; project limitations recorded in the FeedbackOps report']);
}
await fs.mkdir(tmp,{recursive:true});
for(let i=0;i<p.slides.items.length;i++){
const png=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(tmp,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(tmp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:path.join(root,'output/presentations/FeedbackOps_MLOps_Viva_7_Slides.pptx'),pythonExecutable:py,integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],requestedSlideCount:7,maxTotalSlideCount:7,fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validation.json')});
console.log(JSON.stringify(result));
