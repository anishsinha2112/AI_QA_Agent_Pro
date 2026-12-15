import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests
import streamlit as st

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.frontend.styles import load_css

st.set_page_config(
    page_title="AI QA Agent Admin",
    page_icon="🛡️",
    layout="wide",
)
load_css()

BACKEND_URL = "https://ai-qa-agent-pro.onrender.com"
configured_api_url = (
    st.secrets.get("BACKEND_API_URL")
    or st.secrets.get("API_URL")
    or os.getenv("BACKEND_API_URL")
    or os.getenv("API_URL")
    or BACKEND_URL
).rstrip("/")

if "streamlit.app" in configured_api_url.lower():
    configured_api_url = BACKEND_URL

API_URL = configured_api_url
IST = ZoneInfo("Asia/Kolkata")

st.session_state.setdefault("admin_token", None)
st.session_state.setdefault("admin_user", None)


def format_ist(value):
    if not value:
        return ""

    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")


def authenticate_admin(email: str, password: str) -> None:
    try:
        response = requests.post(
            f"{API_URL}/auth/login",
            json={"email": email, "password": password},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            user = data["user"]
            if user.get("role") != "admin":
                st.error("This account does not have administrator access.")
                return

            st.session_state.admin_token = data["access_token"]
            st.session_state.admin_user = user
            st.rerun()

        if response.status_code in (401, 422):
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


def refresh_admin_user() -> bool:
    try:
        response = requests.get(
            f"{API_URL}/auth/me",
            headers={"Authorization": f"Bearer {st.session_state.admin_token}"},
            timeout=30,
        )
        if response.status_code == 200:
            user = response.json()
            if user.get("role") != "admin":
                st.session_state.admin_token = None
                st.session_state.admin_user = None
                return False
            st.session_state.admin_user = user
            return True

        st.session_state.admin_token = None
        st.session_state.admin_user = None
        return False
    except requests.RequestException:
        st.session_state.admin_token = None
        st.session_state.admin_user = None
        return False


if st.session_state.admin_token:
    refresh_admin_user()

if not st.session_state.admin_token:
    st.title("AI QA Agent Admin")
    st.caption("Administrator login")

    with st.form("admin_login_form"):
        email = st.text_input("Email", key="admin_login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="admin_login_password",
        )
        submitted = st.form_submit_button("Login", width="stretch")

    if submitted:
        if not email or not password:
            st.warning("Enter your email and password.")
        else:
            authenticate_admin(email, password)

    st.stop()

AUTH_HEADERS = {
    "Authorization": f"Bearer {st.session_state.admin_token}",
}

account_col, logout_col = st.columns([5, 1])
with account_col:
    st.caption(f"Signed in as {st.session_state.admin_user['email']}")
with logout_col:
    if st.button("Log out", key="admin_logout", width="stretch"):
        st.session_state.admin_token = None
        st.session_state.admin_user = None
        st.rerun()

title_col, refresh_col = st.columns([5, 1])
with title_col:
    st.title("🛡️ AI QA Agent Admin")
with refresh_col:
    if st.button("🔄 Refresh", key="admin_refresh", width="stretch"):
        st.rerun()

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

        display_users = [
            {
                **user,
                "created_at": format_ist(user.get("created_at")),
                "last_login_at": format_ist(user.get("last_login_at")),
                "password_status": "Configured" if user.get("password_configured") else "Missing",
            }
            for user in filtered_users
        ]
        st.dataframe(
            display_users,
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

            password_status = (
                "Configured" if selected_user.get("password_configured") else "Missing"
            )
            st.caption(f"Password status: {password_status}")

            account_active = st.checkbox(
                "Account active",
                value=selected_user["is_active"],
                key=f"admin_account_active_{selected_user['id']}",
            )

            if st.button("Send Password Reset Link", key="send_password_reset"):
                reset_response = requests.post(
                    f"{API_URL}/admin/users/{selected_user['id']}/reset-password",
                    headers=AUTH_HEADERS,
                    timeout=30,
                )
                if reset_response.status_code == 200:
                    st.success(
                        f"Password reset link sent to {selected_user['email']}."
                    )
                else:
                    try:
                        detail = reset_response.json().get(
                            "detail",
                            "Unable to send password reset link",
                        )
                    except ValueError:
                        detail = "Unable to send password reset link"
                    st.error(detail)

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
                        detail = status_response.json().get(
                            "detail",
                            "Unable to update account",
                        )
                    except ValueError:
                        detail = "Unable to update account"
                    st.error(detail)
        else:
            st.info("No users match the search.")
except requests.RequestException as exc:
    st.error(f"Unable to reach the admin service: {exc}")
