"""FeedbackOps design tokens and scoped native Streamlit component styling."""
import streamlit as st


def theme_control():
    st.selectbox("Appearance", ["Light", "Dark"], key="appearance")


def apply_theme():
    dark = st.session_state.get("appearance", "Light") == "Dark"
    tokens = ({"bg":"#10121C","surface":"#191C29","soft":"#242339","ink":"#F0EFF8","muted":"#A6A7BB","line":"#303243","accent":"#B49AF8"}
              if dark else {"bg":"#F7F7FC","surface":"#FFFFFF","soft":"#F0EBFD","ink":"#20213C","muted":"#818298","line":"#E9E8F2","accent":"#7957D5"})
    variables = ";".join(f"--fo-{key}:{value}" for key,value in tokens.items())
    st.markdown("<style>:root{" + variables + "}" + r"""
    @font-face {font-family:Inter;src:url('/app/static/fonts/InterVariable.woff2') format('woff2');font-style:normal;font-weight:100 900;font-display:swap;}
    h1,h2,h3,h4,p,label,input,textarea,button,[data-testid="stMetricValue"],[data-testid="stMetricLabel"] {font-family:Inter,"Segoe UI",sans-serif!important;}
    .stApp,[data-testid="stAppViewContainer"],header[data-testid="stHeader"] {
      background:var(--fo-bg);color:var(--fo-ink);font-family:Inter,"Segoe UI",sans-serif;}
    .block-container,[data-testid="stMainBlockContainer"] {max-width:1440px;padding:3.8rem 2.5rem 3rem!important;}
    h1,h2,h3,h4,p,label,.stMarkdown,[data-testid="stWidgetLabel"] {color:var(--fo-ink);}
    h1 {font-size:2.25rem!important;letter-spacing:-.055em!important;line-height:1.16!important;font-weight:740!important;}
    h2 {font-size:1.5rem!important;letter-spacing:-.035em;}h3 {font-size:1.05rem!important;letter-spacing:-.02em;}
    p {line-height:1.65;}[data-testid="stCaptionContainer"],.fo-muted {color:var(--fo-muted)!important;}
    [data-testid="stSidebar"] {background:var(--fo-surface);border-right:1px solid var(--fo-line);}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.65rem;}
    .fo-logo {display:inline-grid;place-items:center;position:relative;flex-shrink:0;width:36px;height:38px;border-radius:12px 12px 12px 4px;background:linear-gradient(145deg,#9F82EC,#7350CD);font-size:23px;font-weight:800;color:white;box-shadow:0 4px 14px #7957D52C;}
    .fo-logo>span {position:absolute;width:7px;height:7px;background:#D8CBFA;border-radius:50%;bottom:5px;right:5px;}
    .fo-sidebar-brand {display:flex;align-items:center;gap:11px;padding:4px 0 24px;}
    .fo-sidebar-brand b {font-size:21px;letter-spacing:-.8px;color:var(--fo-ink);}
    .fo-sidebar-brand small {display:block;font-size:10px;letter-spacing:.02em;color:var(--fo-muted);font-weight:400;margin-top:2px;}
    .fo-workspace-label {display:flex;align-items:center;gap:11px;padding:14px 8px;border-top:1px solid var(--fo-line);border-bottom:1px solid var(--fo-line);margin-bottom:14px;}
    .fo-avatar {display:inline-grid;place-items:center;flex-shrink:0;width:34px;height:34px;border-radius:11px;background:var(--fo-soft);color:var(--fo-accent);font-size:12px;font-weight:700;}
    .fo-workspace-label strong {display:block;font-size:13px;}.fo-workspace-label small {display:block;font-size:11px;color:var(--fo-muted);margin-top:3px;}
    .st-key-workspace_navigation [role="radiogroup"] {gap:3px;}
    .st-key-workspace_navigation label {padding:10px 10px!important;border-radius:9px;transition:background .15s ease;}
    .st-key-workspace_navigation label:hover {background:var(--fo-bg);}
    .st-key-workspace_navigation label:has(input:checked) {background:var(--fo-soft);box-shadow:inset 3px 0 var(--fo-accent);}
    .st-key-workspace_navigation p {font-size:13px!important;}
    .fo-sidebar-footer {display:flex;gap:7px;align-items:center;color:var(--fo-muted);font-size:11px;padding:16px 4px;}
    .fo-live-dot {width:6px;height:6px;display:inline-block;border-radius:50%;background:#4CA888;}
    .st-key-workspace_topbar {border-bottom:1px solid var(--fo-line);padding-bottom:17px;margin-bottom:22px;}
    .fo-breadcrumb {display:flex;align-items:center;gap:13px;color:var(--fo-muted);font-size:12px;}
    .fo-breadcrumb b {font-weight:550;color:var(--fo-ink);}.fo-breadcrumb span {opacity:.5;}
    .st-key-workspace_topbar button {min-height:35px!important;font-size:12px;}
    [data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button,[data-testid="stPopover"] button {
      border:1px solid var(--fo-line);border-radius:10px;min-height:42px;font-weight:550;transition:background .16s,box-shadow .16s,transform .16s;}
    [data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover {transform:translateY(-1px);box-shadow:0 5px 14px #6D4CB41A;border-color:#BDA9EA;}
    button[kind="secondary"],button[kind="tertiary"] {background:var(--fo-surface);color:var(--fo-ink);}
    button[kind="primary"],button[kind="primaryFormSubmit"] {background:linear-gradient(100deg,#8060D9,#6A46C2);color:#FFF;border-color:transparent;box-shadow:0 4px 10px #6A46C21F;}
    button[kind="primary"] p,button[kind="primaryFormSubmit"] p {color:#FFF!important;}
    button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible {outline:3px solid #BBA6ED!important;outline-offset:3px;}
    [data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] [role="group"],[data-testid="stSelectbox"] input,[data-testid="stSelectbox"] button,[role="option"],
    [data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="textarea"] {background:var(--fo-surface)!important;color:var(--fo-ink)!important;border-radius:10px;}
    [data-testid="stForm"] {border:1px solid var(--fo-line);background:var(--fo-surface);border-radius:18px;padding:28px;}
    [data-testid="stExpander"] details,[data-testid="stExpander"] summary {background:var(--fo-surface);color:var(--fo-ink);border-color:var(--fo-line);}
    [data-testid="stVerticalBlockBorderWrapper"]>div {border-color:var(--fo-line);border-radius:16px;background:var(--fo-surface);}
    [data-testid="stMetric"] {background:var(--fo-surface);border:1px solid var(--fo-line);border-radius:14px;padding:18px;}
    [data-testid="stMetricValue"] {font-size:1.65rem!important;font-weight:700;color:var(--fo-ink);}
    [data-testid="stMetricLabel"] {font-size:.8rem;color:var(--fo-muted);}
    [data-testid="stTabs"] [role="tablist"] {gap:24px;border-bottom:1px solid var(--fo-line);}
    [data-testid="stTabs"] [role="tab"] {font-size:13px;min-height:45px;color:var(--fo-muted);font-weight:550;}
    [data-testid="stTabs"] [aria-selected="true"] {color:var(--fo-accent);}
    [data-testid="stExpander"] {border:1px solid var(--fo-line);border-radius:12px;background:var(--fo-surface);}
    [data-testid="stAlert"] {border-radius:11px;font-size:13px;}
    .fo-hero {padding:8px 0 18px;}.fo-hero h1 {margin:6px 0 12px;}.fo-hero p {font-size:14px;color:var(--fo-muted);max-width:760px;}
    .fo-eyebrow {font-size:10px;font-weight:650;text-transform:uppercase;letter-spacing:.14em;color:var(--fo-accent);}
    .fo-welcome {position:relative;overflow:hidden;padding:28px 32px 8px;border-radius:20px;background:radial-gradient(ellipse at 90% 0%,#DCD0FB88,transparent 65%),var(--fo-soft);}
    .fo-welcome h1 {max-width:600px;font-size:2.35rem!important;margin:10px 0;}.fo-welcome p {color:var(--fo-muted);max-width:600px;font-size:14px;}
    .fo-welcome .fo-eyebrow {display:flex;align-items:center;gap:7px;}
    .st-key-home_actions {background:var(--fo-soft);padding:0 32px 25px;border-radius:0 0 20px 20px;margin-top:-18px;}
    .fo-stat {background:var(--fo-surface);border:1px solid var(--fo-line);border-radius:15px;padding:20px 22px;box-shadow:0 3px 14px #24223C03;transition:box-shadow .18s,transform .18s;}
    .fo-stat:hover {box-shadow:0 8px 24px #7957D50A;transform:translateY(-2px);}
    [class*="st-key-stat-card-"] {background:var(--fo-surface);border:1px solid var(--fo-line);border-radius:15px;padding:18px 20px;transition:box-shadow .18s,transform .18s;}
    [class*="st-key-stat-card-"]:hover {box-shadow:0 8px 24px #7957D50A;transform:translateY(-2px);}
    [class*="st-key-stat-card-"] [data-testid="stMetric"] {border:0;background:transparent;padding:0;}
    [class*="st-key-stat-card-"] [data-testid="stMetricValue"] {font-size:30px!important;letter-spacing:-1px;}
    [class*="st-key-stat-card-"] [data-testid="stColumn"] {min-width:0!important;}
    .fo-stat-top {display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--fo-muted);}
    .fo-stat-icon {display:grid;place-items:center;width:32px;height:32px;border-radius:10px;background:var(--fo-soft);color:var(--fo-accent);}
    .fo-stat strong {display:block;font-size:30px;font-weight:700;letter-spacing:-1px;margin:10px 0 4px;color:var(--fo-ink);}
    .fo-stat small {font-size:11px;color:var(--fo-muted);}
    .fo-section-title {display:flex;align-items:center;justify-content:space-between;gap:12px;margin:20px 0 9px;}.fo-section-title h3 {margin:0!important;font-weight:650;}.fo-section-title>span {font-size:11px;color:var(--fo-muted);}
    [class*="st-key-ticket-card-"] {background:var(--fo-surface);padding:18px 20px;border:1px solid var(--fo-line);border-radius:13px;margin-bottom:9px;transition:box-shadow .18s,border-color .18s;}
    [class*="st-key-ticket-card-"]:hover {border-color:#CFC1EC;box-shadow:0 5px 18px #7957D50B;}
    .fo-ticket-meta {display:flex;align-items:center;gap:12px;font-size:11px;color:var(--fo-muted);}.fo-ticket-meta>span:first-child {font-family:ui-monospace,monospace;letter-spacing:.03em;}
    .fo-ticket-title {font-weight:600;font-size:14px;color:var(--fo-ink);margin:8px 0 5px;}.fo-ticket-sub {font-size:11px;color:var(--fo-muted);}.fo-ticket-sub>span {margin:0 7px;}
    .fo-status {display:inline-flex;align-items:center;gap:5px;border-radius:6px;padding:3px 7px;font-size:10px;font-weight:600;white-space:nowrap;}
    .fo-status i {width:4px;height:4px;border-radius:50%;background:currentColor;}.fo-status.active {background:#ECE6FC;color:#7957C6;}.fo-status.success {background:#DDF3EA;color:#258563;}.fo-status.warning {background:#FFF0D2;color:#A17120;}.fo-status.danger {background:#F9E0E6;color:#B7506A;}
    .fo-activity {display:flex;gap:12px;padding:0 0 20px;position:relative;}.fo-activity:not(:last-child):before {content:"";position:absolute;left:4px;top:14px;bottom:0;width:1px;background:var(--fo-line);}
    .fo-activity-dot {flex-shrink:0;width:9px;height:9px;border:2px solid #B9A0EC;border-radius:50%;margin-top:4px;background:var(--fo-surface);}
    .fo-activity-heading {font-size:11px;font-weight:650;color:var(--fo-ink);}.fo-activity-heading small {display:block;font-size:10px;font-weight:400;color:var(--fo-muted);margin-top:3px;}
    .fo-activity p {font-size:12px;line-height:1.6;margin:7px 0 0;color:var(--fo-muted);}
    .fo-quiet-empty,.fo-empty {padding:28px;text-align:center;color:var(--fo-muted);}.fo-quiet-empty svg {color:#AE98D9;margin:10px;}.fo-quiet-empty p,.fo-empty p {font-size:12px;color:var(--fo-muted);}
    [data-testid="stChatMessage"] {padding:20px;border-radius:15px;background:var(--fo-surface);border:1px solid var(--fo-line);margin:7px 0;}
    [data-testid="stChatMessage"] p {font-size:14px;line-height:1.8;}
    [data-testid="stChatInput"] {border:1px solid #C5B2EB;border-radius:14px;background:var(--fo-surface);box-shadow:0 4px 20px #7957D508;}
    .fo-step {border-top:2px solid var(--fo-line);padding:12px 0;min-height:64px;}.fo-step b {font-size:12px;}.fo-step small {display:block;font-size:10px;color:var(--fo-muted);margin-top:5px;}.fo-step.done,.fo-step.current {border-color:#A588DE;}
    .fo-progress-track {display:flex;gap:6px;overflow-x:auto;padding:17px 0 22px;}
    .fo-progress-node {flex:1;min-width:100px;position:relative;border-top:2px solid var(--fo-line);padding:15px 6px 0;}
    .fo-progress-node>span {display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:var(--fo-surface);border:1px solid var(--fo-line);font-size:10px;color:var(--fo-muted);position:absolute;top:-13px;left:5px;}
    .fo-progress-node b {display:block;font-size:11px;margin-top:6px;}.fo-progress-node small {display:block;font-size:9px;color:var(--fo-muted);margin-top:5px;}
    .fo-progress-node.current,.fo-progress-node.done {border-color:#AA8AE5;}.fo-progress-node.current>span,.fo-progress-node.done>span {background:#9873DB;color:white;border-color:#9873DB;}
    .fo-form-step {display:flex;align-items:center;gap:10px;padding:8px 0 12px;}.fo-form-step span {display:grid;place-items:center;width:26px;height:26px;background:var(--fo-soft);color:var(--fo-accent);border-radius:8px;font-size:12px;font-weight:650;}.fo-form-step b {font-size:14px;color:var(--fo-ink);}
    .fo-auth-story {min-height:610px;border-radius:24px;padding:35px 42px;position:relative;overflow:hidden;background:radial-gradient(ellipse at 85% 75%,#C4AEED88,transparent 55%),linear-gradient(145deg,#EEE8FD,#E6DEF8 70%,#DCD2F0);color:#38304F;}
    .fo-auth-story .fo-auth-logo {display:flex;align-items:center;gap:11px;font-size:23px;font-weight:750;letter-spacing:-.7px;}
    .fo-auth-story h1 {font-size:3.15rem!important;color:#302843;margin-top:68px;max-width:470px;line-height:1.12!important;letter-spacing:-.06em!important;}
    .fo-auth-story p {color:#79718B;font-size:14px;max-width:365px;}
    .fo-auth-benefit {display:flex;gap:9px;align-items:center;color:#635976;font-size:12px;margin:14px 0;}.fo-auth-benefit svg {color:#9478C5;}
    .fo-auth-orbit {position:absolute;bottom:-70px;right:-100px;width:320px;height:320px;border:1px solid #C8B7E4;border-radius:50%;}
    .fo-auth-orbit:before,.fo-auth-orbit:after {content:"";position:absolute;inset:33px;border:1px solid #C8B7E4;border-radius:50%;}.fo-auth-orbit:after {inset:68px;}
    .fo-orbit-message {position:absolute;right:65px;bottom:90px;width:74px;height:74px;display:grid;place-items:center;background:#FFFFFFB8;border:1px solid #FFF;border-radius:22px;box-shadow:0 18px 40px #7957D51A;transform:rotate(-8deg);color:#8F70C7;}
    .fo-auth-note {position:absolute;bottom:32px;left:42px;font-size:10px;letter-spacing:.04em;color:#898095;max-width:245px;}
    .st-key-auth_shell {padding-top:5px;}.st-key-auth_form {padding:28px 30px 0;}
    .st-key-auth_form [data-testid="stForm"] {background:transparent;border:0;padding:10px 0;box-shadow:none;}
    .st-key-auth_form [data-testid="stTabs"] [role="tablist"] {margin-top:12px;}
    .st-key-auth_form [data-testid="stTextInput"] {margin-bottom:5px;}
    .st-key-auth_form [data-testid="stFormSubmitButton"] {margin-top:13px;}
    .fo-auth-heading h2 {font-size:27px!important;letter-spacing:-1px!important;margin-bottom:4px;}.fo-auth-heading p {font-size:12px;color:var(--fo-muted);margin-bottom:21px;}
    .fo-mobile-brand {display:none;}.fo-auth-footer {font-size:10px;color:var(--fo-muted);margin-top:22px;}
    @media(max-width:1000px) { .block-container,[data-testid="stMainBlockContainer"] {padding:3.7rem 1.2rem 2rem!important;}.fo-auth-story {padding:30px 26px;}.fo-auth-story h1 {font-size:2.55rem!important;}.st-key-auth_form {padding:24px 10px 0;}.fo-auth-note {left:26px;}}
    @media(max-width:760px) {
      .st-key-auth_shell [data-testid="stColumn"]:has(.fo-auth-story) {display:none!important;}
      .st-key-auth_shell>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {flex:1 1 100%!important;min-width:100%!important;width:100%!important;}
      .fo-mobile-brand {display:flex;align-items:center;gap:9px;font-size:22px;font-weight:700;margin-bottom:28px;}
      .st-key-auth_form {padding:16px 8px;}.fo-welcome {padding:24px 22px 8px;}.fo-welcome h1 {font-size:1.9rem!important;}.st-key-home_actions {padding:0 22px 22px;}
      [data-testid="stHorizontalBlock"] {flex-wrap:wrap;}[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {min-width:min(100%,250px);}
      .st-key-workspace_topbar [data-testid="stColumn"] {min-width:0;}.fo-breadcrumb {font-size:10px;gap:6px;}
    }
    @media(prefers-reduced-motion:reduce) {* {animation:none!important;transition:none!important;scroll-behavior:auto!important;}}
    """ + "</style>", unsafe_allow_html=True)
