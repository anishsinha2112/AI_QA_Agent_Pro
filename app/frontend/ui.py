import importlib
import os
import sys
import requests
import streamlit as st

# ==========================================================
# Add Project Root
# ==========================================================

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.frontend.styles import load_css

# ==========================================================
# Backend Imports
# ==========================================================

from app.backend import url_scanner

url_scanner = importlib.reload(url_scanner)
scan_website = url_scanner.scan_website
generate_website_test_cases = url_scanner.generate_website_test_cases
generate_playwright_from_website = url_scanner.generate_playwright_from_website

from app.backend.analyzer import classify_failure

from app.backend.export_utils import (
    export_to_pdf,
    export_to_docx,
    export_to_excel,
)

# ==========================================================
# PAGE CONFIG
# ==========================================================

st.set_page_config(
    page_title="AI QA Agent",
    page_icon="🤖",
    layout="wide"
)
load_css()

# ==========================================================
# API URL
# ==========================================================

API_URL = (
    st.secrets.get("API_URL")
    or os.getenv("API_URL")
    or "https://ai-qa-agent-pro.onrender.com"
).rstrip("/")

# ==========================================================
# Authentication
# ==========================================================

st.session_state.setdefault("auth_token", None)
st.session_state.setdefault("auth_user", None)


def authenticate(endpoint, payload, login_attempt=False):
    try:
        response = requests.post(
            f"{API_URL}{endpoint}",
            json=payload,
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.auth_token = data["access_token"]
            st.session_state.auth_user = data["user"]
            st.rerun()

        if login_attempt and response.status_code in (401, 422):
            st.markdown(
                '<p style="color:#EF4444;font-weight:700;margin:0;">Password is incorrect.</p>',
                unsafe_allow_html=True,
            )
            return

        try:
            detail = response.json().get("detail", "Authentication failed")
        except ValueError:
            detail = response.text or "Authentication failed"
        st.error(detail)
    except requests.RequestException as exc:
        st.error(f"Unable to reach the authentication service: {exc}")


if st.session_state.auth_token:
    try:
        response = requests.get(
            f"{API_URL}/auth/me",
            headers={"Authorization": f"Bearer {st.session_state.auth_token}"},
            timeout=30,
        )
        if response.status_code == 200:
            st.session_state.auth_user = response.json()
        else:
            st.session_state.auth_token = None
            st.session_state.auth_user = None
    except requests.RequestException:
        st.session_state.auth_token = None
        st.session_state.auth_user = None

if not st.session_state.auth_token:
    st.session_state.setdefault("show_forgot_password", False)
    reset_token = st.query_params.get("reset_token")

    if reset_token:
        st.title("Reset Your Password")
        st.caption("Choose a new password for your AI QA Agent Pro account")

        with st.form("reset_password_form"):
            new_password = st.text_input(
                "New Password",
                type="password",
                key="reset_new_password",
            )
            confirm_password = st.text_input(
                "Confirm New Password",
                type="password",
                key="reset_confirm_password",
            )
            submitted = st.form_submit_button("Update Password", width="stretch")

        if submitted:
            if len(new_password) < 8:
                st.warning("Password must contain at least 8 characters.")
            elif new_password != confirm_password:
                st.warning("Passwords do not match.")
            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/reset-password",
                        json={
                            "token": str(reset_token),
                            "new_password": new_password,
                        },
                        timeout=30,
                    )
                    if response.status_code == 200:
                        st.success("Password updated successfully. You can now log in.")
                        st.query_params.clear()
                        st.rerun()
                    else:
                        try:
                            detail = response.json().get("detail", "Reset link is invalid or expired")
                        except ValueError:
                            detail = "Reset link is invalid or expired"
                        st.error(detail)
                except requests.RequestException as exc:
                    st.error(f"Unable to reach the authentication service: {exc}")

        st.stop()

    image_col, auth_col = st.columns([1, 1])

    with image_col:
        st.image(
            "app/frontend/assets/login_dashboard.png",
            width="stretch",
        )
        st.caption("AI QA Agent Pro dashboard preview")

    with auth_col:
        st.title("AI QA Agent Pro")
        st.caption("Sign in to access your AI testing workspace")

        if st.session_state.show_forgot_password:
            with st.form("forgot_password_form"):
                reset_email = st.text_input("Email", key="forgot_password_email")
                submitted = st.form_submit_button("Send Reset Link", width="stretch")

            if submitted:
                if not reset_email:
                    st.warning("Enter your email address.")
                else:
                    try:
                        response = requests.post(
                            f"{API_URL}/auth/forgot-password",
                            json={"email": reset_email},
                            timeout=30,
                        )
                        if response.status_code == 200:
                            st.success(
                                "If an account exists for that email, a password reset link has been sent."
                            )
                        else:
                            st.error("Unable to send the reset link. Please try again.")
                    except requests.RequestException as exc:
                        st.error(f"Unable to reach the authentication service: {exc}")

            if st.button("Back to Login", key="back_to_login"):
                st.session_state.show_forgot_password = False
                st.rerun()
        else:
            login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

            with login_tab:
                with st.form("login_form"):
                    email = st.text_input("Email", key="login_email")
                    password = st.text_input("Password", type="password", key="login_password")
                    submitted = st.form_submit_button("Login", width="stretch")

                if submitted:
                    if not email or not password:
                        st.warning("Enter your email and password.")
                    else:
                        authenticate(
                            "/auth/login",
                            {"email": email, "password": password},
                            login_attempt=True,
                        )

                if st.button("Forgot Password?", key="forgot_password_button"):
                    st.session_state.show_forgot_password = True
                    st.rerun()

            with signup_tab:
                with st.form("signup_form"):
                    full_name = st.text_input("Full Name", key="signup_name")
                    email = st.text_input("Email", key="signup_email")
                    password = st.text_input("Password", type="password", key="signup_password")
                    submitted = st.form_submit_button("Create Account", width="stretch")

                if submitted:
                    if len(full_name.strip()) < 2:
                        st.warning("Enter your full name.")
                    elif not email or len(password) < 8:
                        st.warning("Enter a valid email and a password with at least 8 characters.")
                    else:
                        authenticate(
                            "/auth/signup",
                            {
                                "full_name": full_name,
                                "email": email,
                                "password": password,
                            },
                        )

    st.stop()

AUTH_HEADERS = {
    "Authorization": f"Bearer {st.session_state.auth_token}",
}

logout_col, account_col = st.columns([1, 5])
with logout_col:
    if st.button("Log out", key="logout_button", use_container_width=True):
        st.session_state.auth_token = None
        st.session_state.auth_user = None
        st.rerun()
with account_col:
    st.caption(f"Signed in as {st.session_state.auth_user['email']}")

st.markdown(
    """
    <header class="qa-hero">
        <div class="qa-eyebrow">AI TESTING PLATFORM</div>
        <h1>✺ AI QA Agent Pro</h1>
        <p class="qa-tagline">Intelligent Testing. Smarter Quality.</p>
        <p class="qa-description">
            Your AI-powered workspace for test engineering, automation,
            quality analysis and intelligent bug detection.
        </p>
        <div class="qa-feature-list">
            <span class="qa-feature">TEST GENERATION</span>
            <span class="qa-feature">AUTOMATION</span>
            <span class="qa-feature">AI ANALYSIS</span>
            <span class="qa-feature">BUG REPORTING</span>
        </div>
    </header>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# TABS
# ==========================================================

tab_labels = [
    "📝 Test Generation",
    "🌐 Website Scanner",
    "🐞 Failure Analysis",
    "📋 Test Strategy",
    "🤖 AI QA Assistant",
    "📷 Screenshot Analyzer",
    "🐛 Bug Report Generator",
]

is_admin = st.session_state.auth_user.get("role") == "admin"
if is_admin:
    tab_labels.append("🛡️ Admin Dashboard")

tabs = st.tabs(tab_labels)
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = tabs[:7]
admin_tab = tabs[7] if is_admin else None

# ==========================================================
# TAB 1 - TEST GENERATION
# ==========================================================

with tab1:

    st.subheader("Generate Test Cases & Automation Scripts")

    requirement = st.text_area(
        "Requirement / User Story",
        height=180,
        placeholder="Example: Login page with Email and Password"
    )

    col1, col2 = st.columns(2)

    # ------------------------------------------------------
    # Generate Test Cases
    # ------------------------------------------------------

    with col1:

        if st.button("📝 Generate Test Cases"):

            if requirement:

                with st.spinner("Generating Test Cases..."):

                    try:

                        response = requests.post(
                            f"{API_URL}/generate-testcases",
                            json={
                                "requirement": requirement
                            },
                            headers=AUTH_HEADERS,
                            timeout=180
                        )

                        if response.status_code == 200:

                            result = response.json()["result"]

                            st.success("✅ Test Cases Generated")

                            st.markdown(result)

                            pdf_file = export_to_pdf(
                                "AI Generated Test Cases",
                                result
                            )

                            docx_file = export_to_docx(
                                "AI Generated Test Cases",
                                result
                            )
                            excel_file = export_to_excel(
                            "AI Generated Test Cases",
                            result
                            )

                            pdf_col, doc_col, excel_col = st.columns(3)

                            with pdf_col:

                                st.download_button(
                                    "📄 Download PDF",
                                    data=pdf_file,
                                    file_name="AI_Test_Cases.pdf",
                                    mime="application/pdf"
                                )

                            with doc_col:

                                st.download_button(
                                    "📝 Download Word",
                                    data=docx_file,
                                    file_name="AI_Test_Cases.docx",
                                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                                )

                            with excel_col:

                                st.download_button(
                                   "📊 Download Excel",
                                   data=excel_file,
                                   file_name="AI_Test_Cases.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                                )

                        else:

                            st.error(response.text)

                    except Exception as e:

                        st.error(f"Backend Error\n\n{e}")

            else:

                st.warning("Please enter a requirement.")

    # ------------------------------------------------------
    # Generate Playwright Script
    # ------------------------------------------------------

    with col2:

        if st.button("⚡ Generate Playwright Script"):

            if requirement:

                with st.spinner("Generating Playwright Script..."):

                    try:

                        response = requests.post(
                            f"{API_URL}/generate-playwright",
                            json={
                                "requirement": requirement
                            },
                            headers=AUTH_HEADERS,
                            timeout=180
                        )

                        if response.status_code == 200:

                            result = response.json()["result"]

                            st.success("✅ Playwright Script Generated")

                            st.code(
                                result,
                                language="python"
                            )

                            st.download_button(
                                "📥 Download Python Script",
                                data=result,
                                file_name="generated_playwright.py",
                                mime="text/x-python"
                            )

                        else:

                            st.error(response.text)

                    except Exception as e:

                        st.error(f"Backend Error\n\n{e}")

            else:

                st.warning("Please enter a requirement.")
                # ==========================================================
# TAB 2 - WEBSITE SCANNER
# ==========================================================

with tab2:

    st.subheader("🌐 Website URL Scanner")

    url = st.text_input(
        "Website URL",
        placeholder="https://example.com"
    )

    # ------------------------------------------------------
    # Analyze Website
    # ------------------------------------------------------

    if st.button("🔍 Analyze Website"):

        if url:

            with st.spinner("Scanning Website..."):

                scan_result = scan_website(url)

            if "error" in scan_result:
                st.error(f"Website scan failed: {scan_result['error']}")
            else:
                st.success("✅ Website Scan Completed")

                count_columns = st.columns(4)
                for column, label, key in zip(
                    count_columns,
                    ("Forms", "Buttons", "Links", "Inputs"),
                    ("forms", "buttons", "links", "inputs"),
                ):
                    column.metric(label, scan_result.get(key, 0))

                audit_keys = ("seo", "accessibility", "performance")
                missing_audits = [key for key in audit_keys if key not in scan_result]
                if missing_audits:
                    st.warning(
                        "This scan returned the older count-only result format. "
                        "Deploy the matching app/backend/url_scanner.py version to enable detailed audits."
                    )

                performance = scan_result.get("performance") or {}
                if "response_time_ms" in performance and "html_size_bytes" in performance:
                    performance_columns = st.columns(2)
                    performance_columns[0].metric(
                        "HTML response time",
                        f"{performance['response_time_ms']} ms",
                    )
                    performance_columns[1].metric(
                        "HTML document size",
                        f"{performance['html_size_bytes']:,} bytes",
                    )
                else:
                    st.info("Performance metrics are not available in this scan result.")

                for title, key in (
                    ("SEO", "seo"),
                    ("Accessibility", "accessibility"),
                    ("Performance", "performance"),
                ):
                    st.subheader(title)
                    audit = scan_result.get(key) or {}
                    checks = audit.get("checks")
                    if checks is None:
                        st.info(f"{title} audit details are not available in this scan result.")
                        continue

                    issues = [check for check in checks if check["status"] != "pass"]
                    passed_count = len(checks) - len(issues)
                    st.caption(f"{len(issues)} finding(s) · {passed_count} check(s) passed")

                    if issues:
                        for check in issues:
                            icon = "🔴" if check["status"] == "error" else "🟠"
                            with st.expander(f"{icon} {check['title']}"):
                                st.write(check["details"])
                                if check["recommendation"]:
                                    st.markdown(f"**Recommendation:** {check['recommendation']}")
                    else:
                        st.success(f"No issues found in the {title.lower()} checks.")

                    passed_checks = [check for check in checks if check["status"] == "pass"]
                    if passed_checks:
                        with st.expander(f"Passed checks ({len(passed_checks)})"):
                            for check in passed_checks:
                                st.markdown(f"- **{check['title']}:** {check['details']}")

                with st.expander("Raw scan data"):
                    st.json(scan_result)

        else:

            st.warning("Please enter a website URL.")

    # ------------------------------------------------------
    # Generate Test Cases From Website
    # ------------------------------------------------------

    if st.button("📝 Generate Test Cases From Website"):

        if url:

            with st.spinner("Generating AI Test Cases..."):

                scan_result = scan_website(url)

                result = generate_website_test_cases(
                    scan_result
                )

            st.success("✅ Test Cases Generated")

            st.markdown(result)

            pdf_file = export_to_pdf(
                "Website Test Cases",
                result
            )

            docx_file = export_to_docx(
                "Website Test Cases",
                result
            )

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    "📄 Download PDF",
                    data=pdf_file,
                    file_name="Website_Test_Cases.pdf",
                    mime="application/pdf"
                )

            with col2:

                st.download_button(
                    "📝 Download Word",
                    data=docx_file,
                    file_name="Website_Test_Cases.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )

        else:

            st.warning("Please enter a website URL.")

    # ------------------------------------------------------
    # Generate Playwright Script
    # ------------------------------------------------------

    if st.button("⚡ Generate Playwright Script From Website"):

        if url:

            with st.spinner("Generating Playwright Script..."):

                scan_result = scan_website(url)

                result = generate_playwright_from_website(
                    url,
                    scan_result
                )

            st.success("✅ Playwright Script Generated")

            st.code(
                result,
                language="python"
            )

            st.download_button(
                "📥 Download Python Script",
                data=result,
                file_name="website_playwright.py",
                mime="text/x-python"
            )

        else:

            st.warning("Please enter a website URL.")

# ==========================================================
# TAB 3 - FAILURE ANALYSIS
# ==========================================================

with tab3:

    st.subheader("🐞 AI Failure Analysis")

    failure_log = st.text_area(
        "Paste Selenium / Playwright / Appium / API Error Log",
        height=250,
        placeholder="Paste automation failure logs here..."
    )

    if st.button("🔍 Analyze Failure"):

        if failure_log:

            with st.spinner("Analyzing Failure..."):

                result = classify_failure(failure_log)

            st.success("✅ Failure Analysis Completed")

            st.markdown(result)

            pdf_file = export_to_pdf(
                "Failure Analysis Report",
                result
            )

            docx_file = export_to_docx(
                "Failure Analysis Report",
                result
            )

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    "📄 Download PDF",
                    data=pdf_file,
                    file_name="Failure_Analysis_Report.pdf",
                    mime="application/pdf"
                )

            with col2:

                st.download_button(
                    "📝 Download Word",
                    data=docx_file,
                    file_name="Failure_Analysis_Report.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )

        else:

            st.warning("Please paste the failure log.")

# ==========================================================
# TAB 4 - TEST STRATEGY
# ==========================================================

with tab4:

    st.subheader("📋 AI Test Strategy Generator")

    strategy_requirement = st.text_area(
        "Software Requirement",
        height=200,
        placeholder="""
Example:
Build an Online Banking Application with Login,
Fund Transfer,
Transaction History,
Bill Payments,
Admin Portal,
Notification Service.
"""
    )

    if st.button("📋 Generate Test Strategy"):

        if strategy_requirement:

            with st.spinner("Generating AI Test Strategy..."):

                try:

                    response = requests.post(
                        f"{API_URL}/generate-test-strategy",
                        json={
                            "requirement": strategy_requirement
                        },
                        headers=AUTH_HEADERS,
                        timeout=240
                    )

                    if response.status_code == 200:

                        result = response.json()["result"]

                        st.success("✅ Test Strategy Generated Successfully")

                        st.markdown(result)

                        # -----------------------------------------
                        # Export Files
                        # -----------------------------------------

                        pdf_file = export_to_pdf(
                            "AI Test Strategy",
                            result
                        )

                        docx_file = export_to_docx(
                            "AI Test Strategy",
                            result
                        )

                        excel_file = export_to_excel(
                          "Screenshot Analysis",
                           result
                        )

                        col1, col2, col3 = st.columns(3)

                        with col1:

                            st.download_button(
                                "📄 Download PDF",
                                data=pdf_file,
                                file_name="AI_Test_Strategy.pdf",
                                mime="application/pdf"
                            )

                        with col2:

                            st.download_button(
                                "📝 Download Word",
                                data=docx_file,
                                file_name="Screenshot_Analysis.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )

                        with col3:

                            st.download_button(
                                "📥 Download Excel",
                                data=excel_file,
                                file_name="Screenshot_Analysis.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )

                    else:

                        st.error(response.text)

                except Exception as e:

                    st.error(f"Backend Error\n\n{e}")

        else:

            st.warning("Please enter a software requirement.")





# ==========================================================
# TAB 5 - AI QA Assistant
# ==========================================================

with tab5:

    st.subheader("🤖 AI QA Assistant")

    st.write(
        "Ask anything related to QA, Selenium, Playwright, APIs, SQL, Python, Appium, Test Strategy, CI/CD, or software testing."
    )

    question = st.text_area(
        "Ask Your Question",
        height=180,
        placeholder="Example: Explain Selenium TimeoutException."
    )

    if st.button("🤖 Ask AI"):

        if question.strip():

            with st.spinner("Thinking..."):

                try:

                    response = requests.post(
                        f"{API_URL}/chat",
                        json={"question": question},
                        headers=AUTH_HEADERS,
                        timeout=180
                    )

                    if response.status_code == 200:

                        result = response.json()["result"]

                        st.success("✅ Response Generated")

                        st.markdown(result)

                    else:

                        st.error(response.text)

                except Exception as e:

                    st.error(f"Backend Error\n\n{e}")

        else:

            st.warning("Please enter a question.")




# ==========================================================
# TAB 6 - Screenshot Analyzer
# ==========================================================

with tab6:

    st.subheader("📷 AI Screenshot Analyzer")

    st.info(
        """
Upload a UI screenshot and optionally provide additional QA context.

Examples:
• Requirement
• Steps Performed
• Expected Result
• Actual Result
• Error Messages
• Notes
"""
    )

    uploaded_file = st.file_uploader(
        "Upload a UI Screenshot",
        type=["png", "jpg", "jpeg"]
    )

    context = st.text_area(
        "📝 Additional QA Context (Optional)",
        height=180,
        placeholder="""
Feature:
Create New Group

Steps Performed:
1. Clicked Create New Group
2. Entered Group Name
3. Clicked Save

Expected Result:
Group should be created successfully.

Actual Result:
Nothing happens after clicking Save.

Additional Notes:
No error message displayed.
"""
    )

    if uploaded_file:

        st.image(
            uploaded_file,
            caption="Uploaded Screenshot",
            use_container_width=True
        )

        if st.button("🔍 Analyze Screenshot"):

            with st.spinner("🔍 AI is analyzing the screenshot..."):

                try:

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type,
                        )
                    }

                    data = {
                        "context": context
                    }

                    response = requests.post(
                        f"{API_URL}/analyze-image",
                        files=files,
                        data=data,
                        headers=AUTH_HEADERS,
                        timeout=300,
                    )

                    if response.status_code == 200:

                        result = response.json()["result"]

                        st.success("✅ Screenshot Analysis Completed")

                        st.divider()

                        st.subheader("🤖 AI Analysis Report")

                        st.markdown(result)

                        pdf_file = export_to_pdf(
                            "Screenshot Analysis",
                            result
                        )

                        docx_file = export_to_docx(
                            "Screenshot Analysis",
                            result
                        )

                        excel_file = export_to_excel(
                            "Screenshot Analysis",
                            result
                        )

                        col1, col2, col3 = st.columns(3)

                        with col1:

                            st.download_button(
                                "📄 Download PDF",
                                data=pdf_file,
                                file_name="Screenshot_Analysis.pdf",
                                mime="application/pdf"
                            )

                        with col2:

                            st.download_button(
                                "📝 Download Word",
                                data=docx_file,
                                file_name="Screenshot_Analysis.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )

                        with col3:

                            st.download_button(
                                "📊 Download Excel",
                                data=excel_file,
                                file_name="Screenshot_Analysis.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )

                    else:

                        st.error(response.text)

                except Exception as e:

                    st.error(f"Backend Error\n\n{e}")

# ==========================================================
# TAB 7 - Bug Report Generator
# ==========================================================

with tab7:

    st.subheader("🐛 AI Bug Report Generator")

    uploaded_bug_image = st.file_uploader(
        "Upload Bug Screenshot",
        type=["png", "jpg", "jpeg"],
        key="bug_report_image"
    )

    bug_requirement = st.text_area(
        "Requirement",
        height=120,
        placeholder="Describe the expected functionality...",
        key="bug_requirement"
    )

    bug_log = st.text_area(
        "Error Log",
        height=180,
        placeholder="Paste automation logs or error messages...",
        key="bug_log"
    )

    if uploaded_bug_image:

        st.image(
            uploaded_bug_image,
            caption="Uploaded Screenshot",
            use_container_width=True
        )

    if st.button(
        "🐛 Generate Bug Report",
        key="generate_bug_report"
    ):

        if uploaded_bug_image:

            with st.spinner("Generating AI Bug Report..."):

                try:

                    files = {
                        "file": (
                            uploaded_bug_image.name,
                            uploaded_bug_image.getvalue(),
                            uploaded_bug_image.type,
                        )
                    }

                    data = {
                        "requirement": bug_requirement,
                        "error_log": bug_log,
                    }

                    response = requests.post(
                        f"{API_URL}/generate-bug-report",
                        files=files,
                        data=data,
                        headers=AUTH_HEADERS,
                        timeout=300,
                    )

                    if response.status_code == 200:

                        result = response.json()["result"]

                        st.success("✅ Bug Report Generated")

                        st.divider()

                        st.subheader("🐛 AI Bug Report")

                        st.markdown(result)

                        # --------------------------------------------------
                        # Export Files
                        # --------------------------------------------------

                        pdf_file = export_to_pdf(
                            "AI Bug Report",
                            result
                        )

                        docx_file = export_to_docx(
                            "AI Bug Report",
                            result
                        )

                        excel_file = export_to_excel(
                            "AI Bug Report",
                            result
                        )

                        col1, col2, col3 = st.columns(3)

                        with col1:

                            st.download_button(
                                "📄 Download PDF",
                                data=pdf_file,
                                file_name="AI_Bug_Report.pdf",
                                mime="application/pdf"
                            )

                        with col2:

                            st.download_button(
                                "📝 Download Word",
                                data=docx_file,
                                file_name="AI_Bug_Report.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )

                        with col3:

                            st.download_button(
                                "📊 Download Excel",
                                data=excel_file,
                                file_name="AI_Bug_Report.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )

                    else:

                        st.error(response.text)
                    

                except Exception as e:

                    st.error(f"Backend Error\n\n{e}")

        else:

            st.warning("Please upload a screenshot.")

# ==========================================================
# ADMIN DASHBOARD
# ==========================================================

if admin_tab:
    with admin_tab:
        st.subheader("🛡️ Admin Dashboard")
        st.caption("Account metadata and login activity. Passwords are never displayed.")

        try:
            stats_response = requests.get(
                f"{API_URL}/admin/stats",
                headers=AUTH_HEADERS,
                timeout=30,
            )
            users_response = requests.get(
                f"{API_URL}/admin/users",
                headers=AUTH_HEADERS,
                timeout=30,
            )

            if stats_response.status_code != 200 or users_response.status_code != 200:
                st.error("Unable to load the admin dashboard.")
            else:
                stats = stats_response.json()
                users = users_response.json()

                metric_columns = st.columns(4)
                metric_columns[0].metric("Total Users", stats["total_users"])
                metric_columns[1].metric("Active Users", stats["active_users"])
                metric_columns[2].metric("Administrators", stats["admin_users"])
                metric_columns[3].metric("Users With Logins", stats["users_with_logins"])

                search = st.text_input("Search users", placeholder="Name or email")
                filtered_users = users
                if search:
                    query = search.strip().lower()
                    filtered_users = [
                        user for user in users
                        if query in user["full_name"].lower()
                        or query in user["email"].lower()
                    ]

                st.dataframe(
                    filtered_users,
                    width="stretch",
                    hide_index=True,
                )

                if filtered_users:
                    selected_email = st.selectbox(
                        "Select account to manage",
                        [user["email"] for user in filtered_users],
                    )
                    selected_user = next(
                        user for user in filtered_users
                        if user["email"] == selected_email
                    )

                    account_active = st.checkbox(
                        "Account active",
                        value=selected_user["is_active"],
                        key=f"admin_account_active_{selected_user['id']}",
                    )

                    if st.button("Update Account Status", key="update_account_status"):
                        status_response = requests.patch(
                            f"{API_URL}/admin/users/{selected_user['id']}/status",
                            json={"is_active": account_active},
                            headers=AUTH_HEADERS,
                            timeout=30,
                        )
                        if status_response.status_code == 200:
                            st.success("Account status updated.")
                            st.rerun()
                        else:
                            try:
                                detail = status_response.json().get("detail", "Unable to update account")
                            except ValueError:
                                detail = "Unable to update account"
                            st.error(detail)
                else:
                    st.info("No users match the search.")

        except requests.RequestException as exc:
            st.error(f"Unable to reach the admin service: {exc}")

# ==========================================================
# FOOTER
# ==========================================================

st.markdown(
    """
<footer class="qa-footer">
    <strong>AI QA Agent Pro</strong>
    <span> &nbsp;·&nbsp; Intelligent quality engineering, powered by AI</span>
</footer>
""",
    unsafe_allow_html=True,
)