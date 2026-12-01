import streamlit as st
from backend import auth
from ui.components import icon
from ui.theme import theme_control


def login_page():
    with st.container(key="auth_shell"):
        story, form = st.columns([1.05, 1], gap="large", vertical_alignment="center")
        with story:
            st.markdown(f"""<div class="fo-auth-story">
              <div class="fo-auth-logo"><span class="fo-logo">F<span></span></span>FeedbackOps</div>
              <h1>Your order questions,<br>all in one place.</h1>
              <p>Start a conversation, follow every update and get help from the right support team.</p>
              <div class="fo-auth-benefit">{icon("message",17)}One conversation for every issue</div>
              <div class="fo-auth-benefit">{icon("sparkles",17)}AI-assisted replies, reviewed by people</div>
              <div class="fo-auth-benefit">{icon("shield",17)}Your complaints stay in your account</div>
              <div class="fo-auth-orbit" aria-hidden="true"></div>
              <div class="fo-orbit-message" aria-hidden="true">{icon("message",36)}</div>
              <div class="fo-auth-note">A clear record from your first question to the final resolution.</div>
            </div>""", unsafe_allow_html=True)
        with form, st.container(key="auth_form"):
            st.markdown('<div class="fo-mobile-brand"><span class="fo-logo">F<span></span></span>FeedbackOps</div><div class="fo-auth-heading"><h2>Welcome to your workspace</h2><p>Choose your account type to continue.</p></div>', unsafe_allow_html=True)
            account_type = st.segmented_control("Account type", ["Customer", "Support staff"],
                default="Customer", required=True, key="signin_account_type", width="stretch")
            _authentication_forms(account_type, account_type == "Support staff")
            with st.popover("Appearance", icon=":material/contrast:"):
                theme_control()
            st.markdown('<div class="fo-auth-footer">FeedbackOps · Local customer care workspace</div>', unsafe_allow_html=True)


def _authentication_forms(account_type, is_support):
    tabs = st.tabs(["Sign in"] if is_support else ["Sign in", "Create account"])
    with tabs[0]:
        with st.form("login"):
            st.subheader(f"{account_type} sign in")
            st.caption("Enter your staff email and password." if is_support else "Enter the email and password you registered with.")
            email = st.text_input("Account email", placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary", width="stretch"):
                account = auth.authenticate(email, password) if email.strip() and password else None
                expected_role = "support" if is_support else "customer"
                if not email.strip() or not password:
                    st.error("Enter your email and password to continue.")
                elif account and account["role"] != expected_role:
                    correct_type = "Support staff" if account["role"] == "support" else "Customer"
                    st.error(f"This is a {correct_type.lower()} account. Choose {correct_type} above, then sign in again.")
                elif account:
                    st.session_state["customer"] = account
                    st.session_state["notice"] = f"Welcome, {account['name']}. You are signed in as {account_type.lower()}."
                    st.rerun()
                else:
                    st.error("The email or password is incorrect. Please check them and try again.")
    if not is_support:
        signup_page(tabs[1])
    else:
        st.caption("Need a staff account? Ask the project administrator. Choose Customer above if you need help with your own order.")
    with st.expander("Need help signing in?"):
        st.write("1. Choose Customer or Support staff above.\n2. Enter the email and password for that account.\n3. Select Sign in.\n\nCustomers can create an account here. Support accounts are created by the administrator. If you forgot your password, contact the administrator; this local app does not send password-reset emails.")


def signup_page(tab):
    with tab:
        with st.form("register"):
            st.subheader("Create your customer account")
            st.caption("Create a customer account to submit and track complaints.")
            name = st.text_input("Your name", max_chars=100)
            new_email = st.text_input("Email address", max_chars=254)
            new_password = st.text_input("Create password", type="password", help="At least 10 characters.")
            confirmation = st.text_input("Confirm password", type="password")
            if st.form_submit_button("Create customer account", type="primary", width="stretch"):
                try:
                    st.session_state["customer"] = auth.register_customer(name, new_email, new_password, confirmation)
                    st.session_state["notice"] = "Your account is ready. Welcome to FeedbackOps."
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
