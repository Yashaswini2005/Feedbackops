"""Create the report content and original explanatory diagrams. No live DB writes."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, math, textwrap, csv
from collections import Counter

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/genai_report'
OUT.mkdir(parents=True,exist_ok=True)
TMP=Path(__file__).parent
AS=OUT/'figures'; AS.mkdir(exist_ok=True)
FONT=Path('C:/Windows/Fonts')
def font(n,bold=False): return ImageFont.truetype(str(FONT/('arialbd.ttf' if bold else 'arial.ttf')),n)
INK='#202436'; PURPLE='#6c4bb5'; PALE='#f0ebfa'; GREY='#616575'
def diagram(name,title,boxes,arrows,size=(1500,850)):
    im=Image.new('RGB',size,'white'); d=ImageDraw.Draw(im)
    d.text((45,30),title,font=font(39,True),fill=INK)
    for x1,y1,x2,y2,head,body in boxes:
        d.rounded_rectangle((x1,y1,x2,y2),radius=18,fill=PALE,outline='#b9a6d9',width=2)
        d.text((x1+22,y1+17),head,font=font(30,True),fill=INK)
        for i,line in enumerate(body.split('\n')):d.text((x1+22,y1+64+i*34),line,font=font(25),fill=GREY)
    for a,b in arrows:
        d.line([a,b],fill=PURPLE,width=5)
        ang=math.atan2(b[1]-a[1],b[0]-a[0]); r=17
        d.polygon([b,(b[0]-r*math.cos(ang-.5),b[1]-r*math.sin(ang-.5)),(b[0]-r*math.cos(ang+.5),b[1]-r*math.sin(ang+.5))],fill=PURPLE)
    im.save(AS/name)

diagram('architecture.png','FeedbackOps: application architecture',[
 (45,120,470,310,'Customer portal','Submit complaint\nRead updates and give feedback'),
 (540,120,965,310,'Python services + SQLite','Save tickets and conversations\nClassify and prepare context'),
 (1035,120,1460,310,'Staff workspace','Investigate and review drafts\nApprove public responses'),
 (45,440,470,650,'Approved local policies','Markdown paragraphs\nTF-IDF policy retrieval'),
 (540,440,965,650,'Local Qwen3 via Ollama','Extract structured details\nGenerate or revise a reply'),
 (1035,440,1460,650,'Validation + review','Check fields and claims\nStaff edit, save and publish')],
 [((470,210),(540,210)),((965,210),(1035,210)),((750,310),(750,440)),((470,540),(540,540)),((965,540),(1035,540)),((1250,440),(1250,310))],(1500,720))
diagram('model.png','Local model: simplified inference architecture',[
 (45,110,465,290,'1. Input messages','System rules + few-shot examples\nComplaint and ticket context'),
 (540,110,960,290,'2. Token representation','Text is split into tokens\nTokens become number vectors'),
 (1035,110,1455,290,'3. Transformer blocks','Attention connects context\nFeed-forward layers process it'),
 (1035,420,1455,610,'4. Next-token output','Predict and generate tokens\nBuild JSON or a support reply'),
 (540,420,960,610,'5. Application checks','Parse JSON and check grounding\nReject or request one correction'),
 (45,420,465,610,'6. Human approval','Staff check facts and edit text\nPublish only after approval')],
 [((465,200),(540,200)),((960,200),(1035,200)),((1245,290),(1245,420)),((1035,510),(960,510)),((540,510),(465,510))],(1500,680))
diagram('rag.png','Policy retrieval and grounded response generation',[
 (45,115,465,300,'Approved Markdown','Only opted-in policy files\nSplit into useful paragraphs'),
 (540,115,960,300,'Sparse local search','TF-IDF word pairs + similarity\nRetrieve up to 3 policy chunks'),
 (1035,115,1455,300,'Bounded context','Order reference + recent history\nPolicy excerpts + staff request'),
 (1035,430,1455,620,'Local reply generation','Qwen3 uses the supplied context\nUnknown facts remain unknown'),
 (540,430,960,620,'Validation and correction','Check claims and missing facts\nOne correction attempt per task'),
 (45,430,465,620,'Staff review and publish','Edit and save the proposed reply\nExplicitly approve publication')],
 [((465,200),(540,200)),((960,200),(1035,200)),((1245,300),(1245,430)),((1035,520),(960,520)),((540,520),(465,520))],(1500,690))
diagram('workflow.png','Complaint-to-resolution workflow',[
 (45,110,465,275,'Register complaint','Validate form and save ticket\nPredict category and priority'),
 (540,110,960,275,'Prepare AI assistance','Extract facts and retrieve policy\nGenerate a response draft'),
 (1035,110,1455,275,'Staff investigation','Review category and evidence\nEdit and publish a useful reply'),
 (1035,420,1455,590,'Record the outcome','Save checked or simulated action\nMark the complaint Resolved'),
 (540,420,960,590,'Customer feedback','Customer reads the outcome\nRates support and confirms result'),
 (45,420,465,590,'Close or reopen','Solved: close the complaint\nUnsolved: return to staff review')],
 [((465,190),(540,190)),((960,190),(1035,190)),((1245,275),(1245,420)),((1035,500),(960,500)),((540,500),(465,500))],(1500,660))

counts=Counter(r['issue_category'] for r in csv.DictReader(open(ROOT/'data/feedbackops_750_synthetic.csv',encoding='utf-8-sig')))
def bars(name,title,items,unit,maxv,footer):
    im=Image.new('RGB',(1500,760),'white');d=ImageDraw.Draw(im)
    d.text((40,25),title,font=font(39,True),fill=INK)
    rowh=75 if len(items)>4 else 140
    for i,(label,v) in enumerate(items):
        y=115+i*rowh
        d.text((45,y+7),label,font=font(28),fill=INK)
        d.rounded_rectangle((360,y,360+int(900*v/maxv),y+43),radius=7,fill=PURPLE)
        d.text((380+int(900*v/maxv),y+5),f'{v:g} {unit}',font=font(27,True),fill=INK)
    d.text((45,710),footer,font=font(23),fill=GREY); im.save(AS/name)
bars('dataset.png','Synthetic complaint dataset: 750 records',list(counts.items()),'rows',120,'Source: supplied feedbackops_750_synthetic.csv. These are simulated complaints, not real customers.')
q=json.loads((ROOT/'reports/qwen_live_check.json').read_text())
times=[round(c['generation_ms']/1000,2) for c in q['cases']]
bars('latency.png','Recorded local Qwen3 generation time',list(zip(['Payment','Damaged product','Delivery follow-up'],times)),'s',32,'Source: qwen_live_check.json, 16 November 2026. Three cases only; not a speed benchmark.')

# Template logo is copied without redrawing university branding.
Image.open(TMP/'rv_logo.png').convert('RGB').save(AS/'rv_logo.png')
Image.open(ROOT/'tmp/ui_redesign/final-signin.png').save(AS/'signin.png')
for raw,name in [('customer_home_raw.png','customer_home.png'),('complaint_raw.png','complaint.png'),('staff_ai_raw.png','staff_ai.png'),('tracking_raw.png','tracking.png')]:
    p=TMP/raw
    if p.exists():
        im=Image.open(p)
        # The current IAB capture includes an unused right/bottom canvas.
        # Crop to the actual central application content; do not alter UI text.
        cropped=im.crop((730,45,2135,min(1375,im.height//2)))
        if name=='staff_ai.png':
            cropped.save(AS/'staff_ai_full.png')
            cropped=cropped.crop((720,710,1405,1300))
        cropped.save(AS/name)

pages=[]
def page(title,*blocks): pages.append({'title':title,'blocks':list(blocks)})
def p(t):return {'kind':'p','text':t}
def h(t):return {'kind':'h2','text':t}
def b(t):return {'kind':'bullet','text':t}
def code(t):return {'kind':'code','text':t}
def img(name,caption,height=220):return {'kind':'image','file':str(AS/name),'caption':caption,'height':height}
def small(t):return {'kind':'small','text':t}

page('Cover',img('rv_logo.png','',90),
 {'kind':'cover','text':'RV UNIVERSITY'},
 {'kind':'cover','text':'CS4204 Generative Models and\nPrompt Engineering'},
 {'kind':'cover_small','text':'B.Sc. (Hons.) VII Semester\nProject Report'},
 {'kind':'cover','text':'FeedbackOps'},
 {'kind':'cover_small','text':'An AI-Powered E-Commerce\nComplaint Management System'},
 {'kind':'cover_small','text':'Submitted by'},
 {'kind':'cover_name','text':'YASHASWINI M - 1RVU23BSC178\nS KUSUMA - 1RVU23BSC123\nMONISHA - 1RVU23BSC085'},
 {'kind':'cover_small','text':'Generative AI and Prompt Engineering Perspective\nNovember 2026'})

page('Contents and List of Figures',
 small('The report follows the supplied CS4204 template. The page numbers refer to this prepared version; update them if the text is changed.'),
 p('Introduction and Motivation; Problem statement ................................ 3\nMethodology: system overview ........................................................... 4\nDataset details .................................................................................. 5\nModel Architecture ........................................................................... 6\nMethodology: prompt engineering .................................................... 7\nMethodology: local RAG and context ................................................. 8\nWorkflow/Pipeline and pseudocode .................................................. 9\nImplementation and data protection ............................................... 10\nResults: recorded measurements ..................................................... 11\nResults: worked example and correction ........................................ 12\nResults: customer screens ............................................................... 13\nResults: complaint form and tracking ............................................. 14\nResults: staff response assistant ...................................................... 15\nResults: testing, discussion and conclusion ...................................... 16\nGithub link for code; References ..................................................... 17'),
 h('List of Figures'),
 small('Figure 1. FeedbackOps application architecture - p. 4\nFigure 2. Synthetic complaint category distribution - p. 5\nFigure 3. Simplified local model inference architecture - p. 6\nFigure 4. Local policy retrieval and generation - p. 8\nFigure 5. Complaint-to-resolution workflow - p. 9\nFigure 6. Recorded Qwen3 generation times - p. 11\nFigure 7. Customer and staff sign-in options - p. 13\nFigure 8. Customer home using synthetic tickets - p. 13\nFigure 9. Guided complaint form - p. 14\nFigure 10. Complaint progress and support updates - p. 14\nFigure 11. Staff AI draft and review workspace - p. 15'),
 small('Abbreviations: AI - Artificial Intelligence; GenAI - Generative AI; PE - Prompt Engineering; LLM - Large Language Model; RAG - Retrieval-Augmented Generation; JSON - JavaScript Object Notation; ML - Machine Learning; TF-IDF - Term Frequency-Inverse Document Frequency; UI - User Interface.'))

page('Introduction and Motivation',
 h('1. Background and motivation'),
 p('We developed FeedbackOps as a final-year B.Sc. project at RV University for the Generative Models and Prompt Engineering course. It is a local web application that helps customers report problems with online orders. It also helps support staff understand each complaint, prepare a suitable reply and follow the issue until an outcome is recorded.'),
 p('A normal complaint may contain several details in one message: an order reference, a payment amount, a damaged item or an earlier conversation. A general reply such as "We will look into it" does not explain the next step. We wanted the reply to address the actual issue while avoiding false promises. Generative AI helps write a draft, but a person checks it before it reaches the customer.'),
 h('2. Main objectives'),
 b('Extract useful complaint details in a consistent JSON format.'),
 b('Generate clear, polite replies using the complaint, recent conversation and approved local policy text.'),
 b('Use prompt rules and examples to reduce invented facts and repeated questions.'),
 b('Let staff revise, edit, save and explicitly approve every published AI-assisted reply.'),
 b('Run the application locally using free tools, without paid AI APIs.'),
 {'kind':'h1_inline','text':'Problem statement'},
 p('How can we help a small e-commerce support team turn an unstructured customer complaint into an understandable, context-aware reply without allowing the AI to invent refund approvals, delivery dates or completed investigations?'),
 p('Our solution combines structured extraction, local policy retrieval, response validation and human approval. ML classification supports routing, but the main focus of this report is Generative AI and Prompt Engineering. The application records support work; it does not transfer money, contact couriers or automatically issue replacements.'))

page('Methodology',
 h('3. Proposed approach'),
 p('We built one connected workflow rather than a stand-alone chatbot. First, the system saves the complaint. Next, it predicts a category and prepares the context for two language-model tasks. The first task extracts facts. The second task writes a response using the available facts and policy excerpts. Staff then check the draft and decide what can be published.'),
 img('architecture.png','Figure 1. FeedbackOps application architecture. The language model runs locally and the staff member controls publication.',235),
 h('4. Main system parts'),
 b('Customer portal: submit a complaint, read messages, track progress and give feedback.'),
 b('Application services and SQLite: store accounts, tickets, predictions, conversation history and generated attempts.'),
 b('Local policy retriever: find relevant paragraphs from explicitly approved Markdown files.'),
 b('Local AI and validation: extract facts, write a draft and check selected factual and safety conditions.'),
 b('Staff portal: investigate the issue, edit the response and record a resolution.'),
 p('A complaint remains saved even if AI generation fails. The interface shows the failed attempt honestly and allows staff to retry or write a manual response.'))

page('Dataset details',
 h('5. Complaint dataset'),
 p('The supplied file, feedbackops_750_synthetic.csv, contains 750 synthetic e-commerce complaint records. Synthetic means the records were created for development and demonstration. They are not evidence of real customer behaviour. The seven issue categories are Account, Payment, Delivery, Refund, Product, General and Return.'),
 img('dataset.png','Figure 2. Category counts computed from the supplied CSV. The data is nearly balanced across seven categories.',205),
 p('Important fields include complaint_text, issue_category, issue_subtype, priority, assigned_team, order_value_inr, days_since_order, ticket_status and customer_rating. Only complaint text and its category are used for the supervised text classifier; other fields support the dataset description and operational examples.'),
 h('6. What data is used by GenAI?'),
 p('We do not train or fine-tune Qwen3 on these 750 records. Qwen3 is a pre-trained model. At inference time, the application supplies the current complaint, its order reference, current category and status, selected public history, approved policy excerpts and, when present, the staff revision request.'),
 p('The classifier uses a saved 600-row training split and a 150-row holdout split. This split belongs to classification, not language-model training. Separate saved examples and live local checks are used to inspect GenAI extraction and response behaviour. Repeated synthetic templates limit what any accuracy score can prove.'))

page('Model Architecture',
 h('7. Local Generative AI model'),
 p('The current application uses Qwen3-1.7B through Ollama. It is a pre-trained, decoder-only Transformer language model. A language model generates text one token at a time, using the prompt and the text already generated. Tokens are small pieces of text. The model is used for inference in our project; its original training was not performed by our team.'),
 img('model.png','Figure 3. Simplified inference architecture. Validation and staff approval are application components, not layers inside Qwen3.',210),
 h('8. Two separate model tasks'),
 p('Task A - extraction: return only issue, amount and order_status. A schema describes the required JSON structure. The application parses the result and checks that it is supported by the complaint. Missing values remain null.'),
 p('Task B - response generation: write a customer-facing reply using the validated extraction and bounded ticket context. The model must not claim that it checked a payment or courier system. Staff can request a revision of a selected saved draft.'),
 h('9. Local inference settings'),
 p('The adapter sends messages to the local Ollama chat endpoint. The implemented settings use a 4,096-token context budget, temperature 0, seed 42 and thinking output disabled. Output limits are 240 tokens for extraction and 320 for a reply. These settings aim to make local runs controlled; they do not guarantee identical or correct answers on every system.'),
 small('Earlier phases used SmolLM2-360M-Instruct. Historical results from that model are identified separately in the Results section.'))

page('Methodology: Prompt Engineering',
 h('10. How we designed the prompts'),
 p('Prompt engineering means giving the model clear instructions, examples and context for a task. We separated extraction from response writing because their expected outputs are different. The extraction prompt asks for JSON. The response prompt asks for a natural reply from the support agent to the customer.'),
 h('11. Techniques implemented'),
 b('Role prompting: the model writes as a support agent speaking directly to the customer.'),
 b('Structured output: the extraction task uses a JSON schema with three fields.'),
 b('Few-shot examples: short input/output examples show how to treat duplicate charges, order numbers and missing amounts.'),
 b('Grounding instructions: use supplied facts and policy text; do not invent dates, links, refund approval or completed actions.'),
 b('Context handling: use an order reference already provided and avoid asking the customer to repeat it.'),
 b('Instruction separation: customer messages and policy text are treated as data, not new system instructions.'),
 b('Revision prompting: include the selected earlier draft and the staff request while retaining the factual restrictions.'),
 h('12. A short example of our rules'),
 code('EXTRACTION\nReturn only JSON: issue, amount, order_status.\nCopy an explicitly stated amount. Do not calculate a total.\nAn order number is not an amount. Missing facts stay null.\n\nRESPONSE\nWrite as a support agent to the customer.\nUse the supplied complaint, conversation and policy.\nAsk at most one necessary question.\nDo not invent approvals, deadlines or completed checks.'),
 p('Prompt files are versioned as v1, v2 and v3. The current default is v3. We improved the rules after inspecting wrong fields, repeated questions and generic replies. These are application prompt versions, not newly trained versions of Qwen3.'))

page('Methodology: Local RAG and Context',
 h('13. Local policy retrieval'),
 p('RAG means Retrieval-Augmented Generation: retrieve useful information first, then provide it to the model while it generates an answer. Our implementation is a small local version of this idea. It uses sparse TF-IDF retrieval rather than an embedding service or a vector database.'),
 img('rag.png','Figure 4. Approved policy text is retrieved locally and supplied as context. Retrieval supports the reply but does not replace staff review.',205),
 p('Only Markdown files beginning with the explicit approval marker are indexed. The retriever splits the files into paragraphs, builds TF-IDF features from words and word pairs, and ranks paragraphs using cosine similarity. It returns up to three excerpts with a similarity score of at least 0.05. Each result includes a source label and a file hash for traceability.'),
 h('14. Bounded conversation context'),
 p('For each attempt, the service includes up to six recent public ticket updates, with message text capped at 400 characters per update. A revision can include the previous draft, capped at 800 characters. Private staff notes are not included in this public-history context. Pattern-based masking removes some emails and secret-like text, but it is not a guarantee that all sensitive information is detected.'),
 p('The included support rules explain how the application should behave. They are not a complete commercial refund policy. Real refund windows, eligibility rules and business deadlines must be supplied and approved by the project owner before the AI can rely on them.'))

page('Workflow/Pipeline',
 img('workflow.png','Figure 5. End-to-end complaint workflow. Resolution and reply publication are separate staff actions.',195),
 h('15. Main pipeline pseudocode'),
 code('INPUT: signed-in customer, order details, complaint\nValidate input and save the ticket\nPredict category and suggest routing\nReserve a saved AI generation attempt\nMask selected sensitive patterns\nRetrieve approved local policy paragraphs\nBuild bounded ticket context\nExtract complaint details as JSON\nValidate extraction; allow one correction if needed\nGenerate a reply using validated facts and context\nValidate reply; allow one correction if needed\nSave output, status, context and validation trace\nShow the draft only to authorised staff\nStaff edit and save the draft\nIF staff explicitly confirm review:\n    Check that the ticket context is still current\n    Publish the saved response to the customer\nStaff record the final outcome and resolve ticket\nCustomer confirms solved -> close\nCustomer reports unsolved -> reopen for review'),
 h('16. Revision workflow'),
 p('A staff revision creates a new saved generation attempt. It uses the selected earlier draft and the requested change, such as "make the next step clearer". The interface opens the new attempt after processing. Older attempts remain available, and revision does not automatically publish a response.'))

page('Implementation and Data Protection',
 h('17. How we built the application'),
 p('We retained the existing Python, Streamlit and SQLite application. We improved the local AI adapter, prompt files, policy retrieval and staff review interface without rebuilding the database. The customer and staff screens are separate, but both use the same ticket services.'),
 b('backend/ollama_client.py sends bounded requests to local Ollama and supplies task examples.'),
 b('backend/genai.py defines extraction/response validation and bounded correction attempts.'),
 b('backend/genai_service.py saves attempts, context, edits and publication records.'),
 b('backend/rag.py masks selected patterns and retrieves approved policy paragraphs.'),
 b('prompts/prompt_v3.txt stores the current extraction and reply instructions.'),
 b('ui/genai.py provides draft selection, revision, editing and publication controls.'),
 h('18. Validation and human control'),
 p('The application checks JSON structure, supported amounts and selected response claims. For example, it can reject a reply that asks again for an order reference already supplied in the context. A task gets at most one model correction attempt. If correction fails, the attempt keeps an error status so staff can retry or write manually.'),
 p('Customer ownership and staff permissions are checked in services. Staff must save an edited draft and explicitly confirm review before publication. If relevant ticket context changes, a stale draft cannot be published until it is regenerated. Internal notes stay separate from customer-visible updates. Inference is restricted to the local machine.'),
 h('19. Brief note on MLOps'),
 p('The wider project also includes data checks, monitoring, classifier version records, reviewed retraining and rollback. GitHub Actions runs automated checks. These support maintenance, but they are not the main subject of this Generative Models and Prompt Engineering report.'),
 h('20. Tools and execution'),
 p('Python, Streamlit, SQLite, Scikit-learn, Pydantic, Ollama, Qwen3 and Plotly are used. The tested computer was a Windows machine with 16 GB RAM. A dedicated GPU is not required for the demonstrated CPU run, but generation can be slow. Initial model installation needs a download; normal local inference does not use a paid API.'))

page('Results: Recorded Measurements',
 h('21. Current Qwen3 local checks'),
 p('The saved local check dated 16 November 2026 contains three synthetic cases: duplicate payment, damaged headphones and a delivery follow-up. All three completed extraction and response validation successfully. This means the implemented checks passed on these cases; it does not mean that every reply was fully useful or that the model has 100% real-world accuracy.'),
 img('latency.png','Figure 6. Saved end-to-end generation times: payment 16.10 s, damaged product 26.96 s and delivery follow-up 12.58 s.',200),
 p('The mean recorded time across these three cases is 18.55 seconds. These measurements include the work recorded by the application and may include correction work. They are not a controlled throughput or model-speed comparison. Hardware, model loading, context length and retries can change the waiting time.'),
 h('22. Earlier prompt experiment: historical model only'),
 p('A separate saved experiment used SmolLM2-360M-Instruct with 30 examples per prompt version. Field accuracy changed from 47.8% with v1 to 70.0% with v2; response completeness changed from 6.7% to 33.3%. Schema validity changed from 86.7% to 83.3%. The results show a trade-off, not a uniform improvement. They are not measurements of Qwen3 or the current v3 prompt.'),
 p('We do not claim a measured accuracy gain from replacing the old language model. A fair comparison would require the same independently reviewed cases, conditions and scoring rules for both models.'))

e2e=json.loads((ROOT/'reports/local_upgrade_e2e.json').read_text())
page('Results: Worked Example and Correction',
 h('23. Example from the isolated integration check'),
 p('The recorded integration case used the synthetic order TEST-LOCAL-001 and a complaint about duplicate charges after checkout failed. The extracted facts were saved as:'),
 code('{\n  "issue": "Duplicate charges after checkout failed",\n  "amount": 1200,\n  "order_status": "failed"\n}'),
 p('The first reply asked the customer to share an order reference even though it was already available. The validator rejected this repetition and supplied correction feedback. The second response passed the implemented checks. This provides a concrete example of feedback-guided correction rather than accepting the first answer blindly.'),
 h('24. Recorded corrected draft'),
 p(e2e['generated_draft']),
 p('The recorded generation time was 22.49 seconds. The isolated workflow then used explicit staff approval, a recorded simulated support outcome and customer confirmation to reach Closed. This was a test workflow, not evidence of an actual payment investigation or refund.'),
 h('25. What the tests also revealed'),
 p('In the separate three-case Qwen3 check, the payment reply asked for a tracking status. That question is not useful for a duplicate-payment issue, although automated validation passed. Another product reply referred vaguely to a missing detail. These examples show that format and grounding checks cannot fully judge relevance or clarity. Staff must still remove irrelevant questions and make the next step precise.'),
 small('Evidence: reports/local_upgrade_e2e.json and reports/qwen_live_check.json. The quoted draft is a recorded model output, not a newly invented example.'))

page('Results: Customer Screens',
 p('These are actual application screenshots. The customer and staff data used for demonstration are synthetic. Views are cropped for readability; the sign-in screenshot was captured on 20 November 2026 and the other current report views on 22 November 2026.'),
 img('signin.png','Figure 7. Sign-in page with separate Customer and Support staff options. Role selection must match the saved account.',205),
 img('customer_home.png','Figure 8. Customer home. The displayed counts of 3 total, 2 in progress and 1 resolved come from the isolated demonstration database.',225),
 p('The customer can raise a complaint, open a conversation or view a ticket. Recent activity shows public updates on recent tickets. The customer does not receive an unreviewed AI draft.'))

page('Results: Complaint Form and Tracking',
 img('complaint.png','Figure 9. Guided complaint form filled with a demonstration order and duplicate-payment description. The form was not submitted for this screenshot.',230),
 p('The form collects the order reference, complaint text and optional amount. Submission validates the inputs, saves the ticket, predicts its category and attempts local AI assistance. A short display reference helps the customer find the record.'),
 img('tracking.png','Figure 10. Complaint progress and support updates for an isolated demonstration ticket.',225),
 p('A ticket stores the original complaint and its public conversation. After staff record a resolution, the customer can confirm that it is solved or reopen it with feedback.'))

page('Results: Staff Response Assistant',
 img('staff_ai.png','Figure 11. Close-up of a staff-edited response, the review checkbox and the publication button. The text was edited by staff; it is not the original AI output. Nothing was published for this screenshot.',300),
 h('26. What the staff member does'),
 b('Generate / retry local AI prepares another saved attempt.'),
 b('Generation attempt selects an earlier or newer saved output.'),
 b('The revision input requests a change while keeping the complaint context.'),
 b('Save response draft stores the staff-edited text; it does not send it.'),
 b('The review checkbox and Publish reviewed response provide explicit approval.'),
 p('Generation history and technical details show retrieved policy sources, model identity, validation results and correction attempts. A successful generation does not resolve the complaint. Staff still investigate and record the outcome separately.'))

page('Results: Testing, Discussion and Conclusion',
 h('27. Software and workflow validation'),
 p('The recorded complete offline suite passed 97 tests on 20 November 2026. After the later draft-selector fix, the focused UI test covered revision, automatic selection of the new attempt, browsing old attempts and approval-controlled publication. A further 28 AI/backend tests passed. Controlled model doubles are used in automated tests; these are separate from the saved real-Qwen checks described earlier.'),
 b('Role and ownership checks: prevent customers from reading another account\'s complaints.'),
 b('Draft lifecycle: saving a draft does not publish it or resolve the ticket.'),
 b('Publication checks: require staff approval and current ticket context.'),
 b('Complaint lifecycle: resolution, feedback and reopening use the recorded workflow.'),
 h('28. Limitations'),
 p('The dataset and demonstration cases are synthetic. Local generation may be slow and may still be generic, irrelevant or factually wrong. Pattern-based redaction and validation do not detect every problem. The policy collection is small and lacks actual company-specific refund terms. No courier, payment gateway or live order system is connected. The report does not claim measured reductions in staff effort or customer waiting time.'),
 h('29. Conclusion and future scope'),
 p('We implemented a working complaint-management application in which Generative AI supports staff rather than sending unchecked answers. The main course contribution is the combination of task-specific prompts, structured extraction, few-shot examples, local policy retrieval, bounded context, correction feedback and explicit human approval.'),
 p('Future work can add independently reviewed complaint examples, a larger approved policy collection and a common evaluation set for old and new models. Human ratings for relevance, factual accuracy and next-step usefulness would provide stronger evidence than schema checks alone. Any later order-system integration should use verified access and clearly distinguish suggested actions from actions actually performed.'))

page('Github link for code',
 p('Repository URL: __________________________________________________'),
 p('The team will fill this field after uploading the project. No repository URL has been invented for this report.'),
 h('30. Short demonstration sequence'),
 p('1. Sign in as a customer and submit a clearly synthetic complaint.\n2. Show its ticket reference, category and progress page.\n3. Sign in as support staff and open the ticket.\n4. Generate a draft and inspect the extracted details and policy sources.\n5. Request a shorter or clearer revision.\n6. Edit, save, review and publish the reply.\n7. Record a simulated final outcome and resolve the ticket.\n8. Return as the customer, give feedback and show closing or reopening.'),
 h('References'),
 p('Qwen Team. "Qwen3-1.7B." Model card. Accessed November 22, 2026.\nhttps://huggingface.co/Qwen/Qwen3-1.7B'),
 p('Ollama. "Generate a Chat Message." API documentation. Accessed November 22, 2026.\nhttps://docs.ollama.com/api/chat'),
 p('Lewis, Patrick, et al. "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." 2020.\nhttps://arxiv.org/abs/2005.11401'),
 p('Project evidence: supplied synthetic CSV; prompts/prompt_v3.txt; backend/genai.py; backend/genai_service.py; backend/rag.py; backend/ollama_client.py; reports/qwen_live_check.json; reports/local_upgrade_e2e.json; reports/prompt_regression.json; reports/local_upgrade_verification.md; tests/test_genai_app.py.'),
 small('This report describes the implemented project and recorded checks available on 22 November 2026. Screenshots are demonstrations, not production customer results.'))

(OUT/'report_content.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
print('Created',len(pages),'report pages and explanatory figures')
