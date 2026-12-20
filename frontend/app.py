
import streamlit as st
import streamlit.components.v2 as components_v2
import json
import streamlit.components.v1 as components
from streamlit_mic_recorder import speech_to_text
import pandas as pd
import requests
from streamlit_option_menu import option_menu
import altair as alt
import html
# THEME CONFIGURATION
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "Dark"


def update_theme():
    st.session_state["app_theme"] = (
        "Dark" if st.session_state.get("theme_toggle", True)
        else "Light"
    )

VOICE_HTML = """

<div class="voice-container">
    <button id="askVoice">🎤 Ask by Voice</button>
    <button id="stopVoice" disabled>⏹ Stop Recording</button>
    <span id="voiceStatus">Ready</span>
</div>

"""


VOICE_CSS = """
.voice-container {
    display: flex;
    align-items: center;
    gap: 12px;
}

#askVoice {
    background: #3157D5;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 11px 18px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
}

#askVoice:hover {
    background: #2446B5;
}

#stopVoice {
    background: #DC2626;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 11px 18px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
}

#stopVoice:hover {
    background: #B91C1C;
}

#stopVoice:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

#voiceStatus {
    font-size: 13px;
    color: var(--st-text-color);
}
"""



VOICE_JS = """
export default function(component) {
    const { parentElement, setTriggerValue } = component;

    const button = parentElement.querySelector("#askVoice");
    const stopButton = parentElement.querySelector("#stopVoice");
    const status = parentElement.querySelector("#voiceStatus");

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        status.textContent = "Voice recognition is not supported.";
        button.disabled = true;
        stopButton.disabled = true;
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.continuous = false;

    button.onclick = () => {
        status.textContent = "Listening...";
        button.disabled = true;
        stopButton.disabled = false;

        recognition.start();
    };

    stopButton.onclick = () => {
        recognition.abort();
        status.textContent = "Recording stopped";
        button.disabled = false;
        stopButton.disabled = true;
    };

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;

        setTriggerValue("transcript", transcript);

        status.textContent = "Question captured!";
        button.disabled = false;
        stopButton.disabled = true;
    };

    recognition.onerror = (event) => {
        status.textContent = "Error: " + event.error;
        button.disabled = false;
        stopButton.disabled = true;
    };

    recognition.onend = () => {
        button.disabled = false;
        stopButton.disabled = true;

        if (status.textContent === "Listening...") {
            status.textContent = "Ready";
        }
    };

    return () => recognition.abort();
}
"""


voice_component = st.components.v2.component(
    "intellidoc_voice_input",
    html=VOICE_HTML,
    css=VOICE_CSS,
    js=VOICE_JS
)


# =====================================================
# CONFIGURATION
# =====================================================

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="IntelliDoc AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# SESSION STATE
# =====================================================


defaults = {
    "active_document_id": None,
    "last_answer": None,
    "last_sources": [],
    "last_answer_document_id": None,
    "document_preview": None,
    "document_download": None,
    "access_token": None,
    "user_email": None,
    "upload_widget_version": 0
}


for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value
# Authentication headers for protected APIs
def get_auth_headers():
    token = st.session_state.get("access_token")

    if not token:
        return {}

    return {
        "Authorization": f"Bearer {token}"
    }

# =====================================================
# API HELPER FUNCTIONS
# =====================================================

def load_documents():
    try:
        response = requests.get(
            f"{API_URL}/documents",
            headers=get_auth_headers(),
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        st.error(f"Could not load documents: {error}")
        return []


def load_chat_history(document_id):
    try:
        response = requests.get(
            f"{API_URL}/documents/{document_id}/chat-history",
            headers=get_auth_headers(),
            timeout=15
        )
        response.raise_for_status()
        return response.json().get("chat_history", [])
    except requests.exceptions.RequestException as error:
        st.error(f"Could not load chat history: {error}")
        return []


def get_document(document_id, documents):
    return next(
        (doc for doc in documents if doc["id"] == document_id),
        None
    )


def show_api_error(response, action):
    """Display a clear error message returned by the FastAPI backend."""
    try:
        error_data = response.json()
    except ValueError:
        error_data = {}

    detail = error_data.get("detail") if isinstance(error_data, dict) else None

    if isinstance(detail, list):
        detail = "; ".join(
            str(item.get("msg", item)) if isinstance(item, dict) else str(item)
            for item in detail
        )

    if detail:
        message = str(detail)
    elif response.status_code == 404:
        message = "The requested document or resource was not found."
    elif response.status_code == 413:
        message = "The uploaded file is too large. Please choose a smaller file."
    elif response.status_code >= 500:
        message = "The server encountered an error. Please try again."
    else:
        message = response.text.strip() or "An unexpected error occurred."

    st.error(f"{action} failed: {message}")


# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown("""
            

<style>

/* Main application background */
.stApp {
    background-color: #F5F7FB;
    color: #1E293B;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1400px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #101B33;
}

[data-testid="stSidebar"] * {
    color: #FFFFFF;
}

/* Main content text */
[data-testid="stAppViewContainer"] .main {
    color: #1E293B !important;
}

.main h1,
.main h2,
.main h3,
.main h4,
.main p,
.main label,
.main span,
.main li,
.main strong {
    color: #1E293B;
}

/* Titles */
.main-title {
    font-size: 32px;
    font-weight: 800;
    color: #172554 !important;
}

.subtitle {
    color: #64748B !important;
    font-size: 15px;
}

.section-title {
    font-size: 22px;
    font-weight: 700;
    color: #172554 !important;
}
            /* Dashboard Metric Cards */

/* Premium Dashboard Metric Cards */

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #FFFFFF 0%, #F4F7FF 100%);
    padding: 24px 20px;
    border-radius: 18px;
    border: 1px solid #DCE6F8;
    border-left: 5px solid #3157D5;
    box-shadow: 0 6px 20px rgba(30, 64, 175, 0.07);
    min-height: 125px;
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 26px rgba(30, 64, 175, 0.14);
    border-color: #A5BDF5;
}

div[data-testid="stMetricLabel"] {
    color: #64748B !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    letter-spacing: 0.3px;
}

div[data-testid="stMetricValue"] {
    color: #172554 !important;
    font-size: 34px !important;
    font-weight: 850 !important;
    margin-top: 8px;
}

div[data-testid="stMetricDelta"] {
    font-size: 12px !important;
    font-weight: 600 !important;
}


/* Metrics */
[data-testid="stMetricLabel"] {
    color: #64748B !important;
}

[data-testid="stMetricValue"] {
    color: #172554 !important;
    font-weight: 750;
}


/* Premium Quick Action Cards */
.info-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #EEF2FF 100%);
    padding: 28px;
    border-radius: 20px;
    border: 1px solid #D7E1F5;
    border-top: 4px solid #536DFE;
    min-height: 190px;
    box-shadow: 0 8px 24px rgba(49, 87, 213, 0.09);
    transition: all 0.3s ease;
}

.info-card:hover {
    transform: translateY(-6px);
    box-shadow: 0 15px 30px rgba(49, 87, 213, 0.16);
    border-color: #A5B4FC;
}

.info-card h3 {
    font-size: 21px;
    font-weight: 800;
    margin-top: 12px;
    margin-bottom: 10px;
}

.info-card p {
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 0;
}

/* Buttons */
.stButton > button {
    background-color: #3157D5;
    color: #FFFFFF !important;
    border: none;
    border-radius: 9px;
    font-weight: 600;
    padding: 10px 18px;
}

.stButton > button:hover {
    background-color: #2446B5;
    color: #FFFFFF !important;
    border: none;
}

/* General Inputs */
.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] {
    color: #1E293B !important;
}

/* Sidebar brand */
.sidebar-brand {
    font-size: 25px;
    font-weight: 800;
    color: #FFFFFF !important;
    padding: 15px 5px;
}

.sidebar-description {
    color: #A5B4FC !important;
    font-size: 13px;
}

/* Document uploader styling */
[data-testid="stFileUploaderDropzone"] {
    background-color: #FFFFFF !important;
    border: 2px dashed #3157D5 !important;
    border-radius: 12px !important;
}

[data-testid="stFileUploaderDropzone"] * {
    color: #1E293B !important;
}

[data-testid="stFileUploaderDropzone"] button {
    background-color: #3157D5 !important;
    color: #FFFFFF !important;
    border: none !important;
}

[data-testid="stFileUploader"] small {
    color: #64748B !important;
}

/* AI Assistant chat input visibility */
[data-testid="stBottom"] {
    background-color: #F5F7FB !important;
}

[data-testid="stChatInput"] {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 12px !important;
}

[data-testid="stChatInput"] textarea {
    background-color: #FFFFFF !important;
    color: #1E293B !important;
    -webkit-text-fill-color: #1E293B !important;
    caret-color: #3157D5 !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #64748B !important;
    -webkit-text-fill-color: #64748B !important;
    opacity: 1 !important;
}

[data-testid="stChatInput"] button {
    background-color: #3157D5 !important;
    color: #FFFFFF !important;
}

/* AI Assistant response text visibility */
[data-testid="stChatMessage"] {
    background-color: #FFFFFF !important;
    color: #1E293B !important;
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] strong,
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3,
[data-testid="stChatMessage"] ul,
[data-testid="stChatMessage"] ol {
    color: #1E293B !important;
}

[data-testid="stChatMessage"] code {
    color: #1D4ED8 !important;
    background-color: #EFF6FF !important;
}

/* Document preview text readability */
.preview-content {
    background-color: #FFFFFF;
    color: #172033 !important;
    border: 1px solid #D7DFEA;
    border-radius: 10px;
    padding: 18px;
    font-size: 16px;
    line-height: 1.8;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    max-height: 500px;
    overflow-y: auto;
}

.preview-content * {
    color: #172033 !important;
}

/* Match chat input area with dashboard */
[data-testid="stBottom"],
.stBottom {
    background: #F5F7FB !important;
    background-color: #F5F7FB !important;
}

[data-testid="stBottom"] > div {
    background: #F5F7FB !important;
}

[data-testid="stChatInput"] {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
}

/* Login and Sign Up input visibility */
div[data-testid="stTextInput"] input,
div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextInput"] input[type="password"],
div[data-testid="stTextInput"] input[type="text"] {
    background-color: #FFFFFF !important;
    color: #172554 !important;
    -webkit-text-fill-color: #172554 !important;
    opacity: 1 !important;
    caret-color: #3157D5 !important;
}

/* Login and Sign Up tabs */
[data-testid="stTabs"] [role="tab"] {
    background-color: #E2E8F0 !important;
    color: #172554 !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}

[data-testid="stTabs"] [role="tab"] * {
    color: #172554 !important;
    opacity: 1 !important;
}

[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    background-color: #3157D5 !important;
    color: #FFFFFF !important;
    border-bottom: 3px solid #3157D5 !important;
}

[data-testid="stTabs"] [role="tab"][aria-selected="true"] * {
    color: #FFFFFF !important;
}

</style>

"""
, unsafe_allow_html=True)


# DYNAMIC DARK MODE
if st.session_state.get("app_theme", "Dark") == "Dark":
    st.markdown(
        """
        <style>

        /* Main background */
        .stApp,
        [data-testid="stAppViewContainer"] {
            background-color: #0F172A !important;
            color: #F1F5F9 !important;
        }

        /* Main content text */
        .main h1,
        .main h2,
        .main h3,
        .main h4,
        .main p,
        .main label,
        .main span,
        .main li,
        .main strong,
        .main-title,
        .section-title {
            color: #F1F5F9 !important;
        }

        .subtitle {
            color: #94A3B8 !important;
        }

        /* Metric cards */
        div[data-testid="stMetric"],
        .info-card {
            background: #1E293B !important;
            border-color: #334155 !important;
            color: #F1F5F9 !important;
        }

        div[data-testid="stMetricLabel"],
        div[data-testid="stMetricValue"] {
            color: #F1F5F9 !important;
        }

        /* Inputs */
        .stTextInput input,
        .stTextArea textarea,
        [data-baseweb="select"] {
            background-color: #1E293B !important;
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
        }

        /* Chat area */
        [data-testid="stBottom"],
        [data-testid="stBottom"] > div {
            background-color: #0F172A !important;
        }

        [data-testid="stChatInput"],
        [data-testid="stChatInput"] textarea {
            background-color: #1E293B !important;
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
        }

        /* Chat messages */
        [data-testid="stChatMessage"] {
            background-color: #1E293B !important;
            color: #F1F5F9 !important;
        }

        [data-testid="stChatMessage"] p,
        [data-testid="stChatMessage"] li,
        [data-testid="stChatMessage"] span,
        [data-testid="stChatMessage"] strong,
        [data-testid="stChatMessage"] h1,
        [data-testid="stChatMessage"] h2,
        [data-testid="stChatMessage"] h3 {
            color: #F1F5F9 !important;
        }

        /* Document uploader */
        [data-testid="stFileUploaderDropzone"] {
            background-color: #1E293B !important;
        }

        [data-testid="stFileUploaderDropzone"] * {
            color: #F1F5F9 !important;
        }

        /* Document preview */
        .preview-content {
            background-color: #1E293B !important;
            color: #F1F5F9 !important;
            border-color: #475569 !important;
        }

        .preview-content * {
            color: #F1F5F9 !important;
        }

        /* Tables */
        [data-testid="stDataFrame"],
        [data-testid="stTable"] {
            background-color: #1E293B !important;
        }

        /* Expanders */
        [data-testid="stExpander"] {
            background-color: #1E293B !important;
            border-color: #334155 !important;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# BACKEND CONNECTION
# =====================================================

backend_connected = False

try:
    health_response = requests.get(
        f"{API_URL}/health",
        timeout=5
    )

    if health_response.status_code == 200:
        backend_connected = True

except requests.exceptions.RequestException:
    backend_connected = False

# =====================================================
# LOGIN AND SIGN UP
# =====================================================


# =====================================================
# PASSWORD RESET PAGE
# =====================================================

# Read reset token from the email link
reset_token = st.query_params.get("reset_token", "")

if reset_token:
    st.session_state["password_reset_token"] = reset_token

if st.session_state.get("password_reset_token"):

    st.title("🔐 Reset Your Password")
    st.write("Enter your new password below.")

    new_password = st.text_input(
        "New Password",
        type="password",
        key="new_reset_password"
    )

    confirm_new_password = st.text_input(
        "Confirm New Password",
        type="password",
        key="confirm_reset_password"
    )

    if st.button("Reset Password", use_container_width=True):

        if not new_password or not confirm_new_password:
            st.warning("Please fill in both password fields.")

        elif len(new_password) < 8:
            st.warning("Password must contain at least 8 characters.")

        elif new_password != confirm_new_password:
            st.error("Passwords do not match.")

        else:
            try:
                response = requests.post(
                    f"{API_URL}/auth/reset-password",
                    json={
                        "token": st.session_state["password_reset_token"],
                        "new_password": new_password
                    },
                    timeout=15
                )

                if response.status_code == 200:
                    st.session_state["password_reset_success"] = True
                    st.session_state.pop("password_reset_token", None)
                    st.query_params.clear()
                    st.rerun()

                else:
                    st.error(
                        response.json().get(
                            "detail",
                            "Unable to reset password."
                        )
                    )

            except requests.exceptions.RequestException:
                st.error("Backend connection error. Please try again.")

    if st.button("Back to Login", use_container_width=True):
        st.session_state.pop("password_reset_token", None)
        st.query_params.clear()
        st.rerun()

    st.stop()


# =====================================================
# LOGIN AND SIGN UP PAGE
# =====================================================

if not st.session_state.access_token:

    st.title("📚 Welcome to IntelliDoc AI")
    st.write("Login or create an account to continue.")

    if st.session_state.get("password_reset_success"):
        st.success("Password reset successfully! Please log in with your new password.")

        if st.button("Continue to Login"):
            st.session_state.pop("password_reset_success", None)
            st.rerun()

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

    # ---------------- LOGIN ----------------

    with login_tab:

        st.subheader("Login to your account")

        login_email = st.text_input(
            "Email Address",
            key="login_email"
        )

        login_password = st.text_input(
            "Password",
            type="password",
            key="login_password",
            autocomplete="off"
        )

        if st.button("Login", use_container_width=True):

            if not login_email or not login_password:
                st.warning("Please enter your email and password.")

            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/login",
                        json={
                            "email": login_email,
                            "password": login_password
                        },
                        timeout=15
                    )

                    if response.status_code == 200:

                        data = response.json()

                        st.session_state.access_token = data["access_token"]
                        st.session_state.user_email = data["email"]

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error(
                            response.json().get(
                                "detail",
                                "Login failed."
                            )
                        )

                except requests.exceptions.RequestException as e:
                    st.error(f"Backend connection error: {e}")

        # ---------------- FORGOT PASSWORD ----------------

        with st.expander("Forgot Password?"):

            st.write(
                "Enter your registered email address "
                "to receive a password reset link."
            )

            reset_email = st.text_input(
                "Registered Email Address",
                key="reset_email"
            )

            if st.button(
                "Send Reset Link",
                use_container_width=True
            ):

                if not reset_email:
                    st.warning("Please enter your email address.")

                else:
                    try:
                        response = requests.post(
                            f"{API_URL}/auth/forgot-password",
                            json={
                                "email": reset_email
                            },
                            timeout=15
                        )

                        if response.status_code == 200:
                            st.success(response.json()["message"])

                        else:
                            st.error("Unable to process your request.")

                    except requests.exceptions.RequestException:
                        st.error(
                            "Backend connection error. Please try again."
                        )

    # ---------------- SIGN UP ----------------

    with signup_tab:

        st.subheader("Create a new account")

        signup_email = st.text_input(
            "Email Address",
            key="signup_email"
        )

        signup_password = st.text_input(
            "Create Password",
            type="password",
            key="signup_password",
            autocomplete="new-password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password",
            autocomplete="new-password"
        )

        if st.button("Create Account", use_container_width=True):

            if not signup_email or not signup_password or not confirm_password:
                st.warning("Please fill in all fields.")

            elif signup_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(signup_password) < 8:
                st.warning("Password must contain at least 8 characters.")

            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/register",
                        json={
                            "email": signup_email,
                            "password": signup_password
                        },
                        timeout=15
                    )

                    if response.status_code == 200:
                        st.success(
                            "Account created successfully! Please login."
                        )

                    else:
                        st.error(
                            response.json().get(
                                "detail",
                                "Registration failed."
                            )
                        )

                except requests.exceptions.RequestException as e:
                    st.error(f"Backend connection error: {e}")

    st.stop()

# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

   
with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">📚 IntelliDoc AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sidebar-description">'
        'Intelligent Document Assistant'
        '</div>',
        unsafe_allow_html=True
    )

    st.divider()
    # Handle navigation from Dashboard Quick Actions
    if st.session_state.get("requested_page"):
        st.session_state["main_menu"] = st.session_state.requested_page
        st.session_state.requested_page = None
    selected_page = option_menu(
        menu_title="MAIN MENU",
        options=[
            "Dashboard",
            "Documents",
            "AI Assistant",
            "Analytics",
            "Settings"
        ],
        icons=[
            "grid",
            "file-earmark-text",
            "robot",
            "bar-chart",
            "gear"
        ],
        menu_icon="cast",
        default_index=0,
        styles={
            "container": {
                "padding": "5px",
                "background-color": "#101B33"
            },
            "icon": {
                "color": "#A5B4FC",
                "font-size": "18px"
            },
            "nav-link": {
                "font-size": "15px",
                "text-align": "left",
                "margin": "5px",
                "color": "#FFFFFF",
                "background-color": "#101B33"
            },
            "nav-link-selected": {
                "background-color": "#3157D5",
                "color": "#FFFFFF",
                "font-weight": "600"
            }
        },
        key="main_menu"
    )

    st.divider()

    if backend_connected:
        st.success("Backend Connected")
    else:
        st.error("Backend Disconnected")

    st.caption("Powered by Groq + FAISS")
        # THEME TOGGLE
    st.divider()

    st.markdown("### 🎨 Appearance")

    st.toggle(
    "🌙 Dark Mode",
    value=(st.session_state.app_theme == "Dark"),
    key="theme_toggle",
    on_change=update_theme
)

    # USER ACCOUNT SECTION
    st.divider()

    st.markdown("### 👤 My Account")

    st.caption(st.session_state.user_email)

    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.upload_widget_version += 1

        st.session_state.access_token = None
        st.session_state.user_email = None
        st.session_state.active_document_id = None
        st.session_state.last_answer = None
        st.session_state.last_sources = []
        st.session_state.last_answer_document_id = None
        st.session_state.document_preview = None
        st.session_state.document_download = None

        st.rerun()

# =====================================================
# GLOBAL DATA
# =====================================================

documents = []

if backend_connected:
    documents = load_documents()


# =====================================================
# PAGE 1: DASHBOARD
# =====================================================

if selected_page == "Dashboard":

    st.markdown(
        """
    <div style="background: linear-gradient(120deg, #172554 0%, #3157D5 60%, #6366F1 100%); padding: 32px; border-radius: 20px; margin-bottom: 12px; box-shadow: 0 10px 28px rgba(49, 87, 213, 0.20);">
    <h1 style="color: #FFFFFF; font-size: 32px; font-weight: 800; margin-bottom: 12px;">Welcome to IntelliDoc AI 👋</h1>
    <p style="color: #E0E7FF; font-size: 16px; margin-bottom: 22px;">Your intelligent workspace for document management and AI-powered answers.</p>
    <span style="background: rgba(255,255,255,0.18); color: #FFFFFF; padding: 8px 14px; border-radius: 20px; font-size: 13px; font-weight: 600;">✨ Intelligent Document Assistant</span>
    </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()





    if not backend_connected:
        st.error("Start your FastAPI backend to use IntelliDoc AI.")
        st.stop()

    
    total_documents = len(documents)

    indexed_documents = sum(
    1 for doc in documents
    if doc.get("status") == "indexed"
     )

    processed_documents = sum(
    1 for doc in documents
    if doc.get("status") == "processed"
    )

    total_questions = 0

    for doc in documents:
        history = load_chat_history(doc["id"])
        total_questions += len(history)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Documents",
        total_documents,
        help="Total documents uploaded by your account"
    )

    col2.metric(
        "Indexed Documents",
        indexed_documents
    )

    col3.metric(
        "Processed Documents",
        processed_documents
    )

    col4.metric(
        "Total Questions Asked",
        total_questions,
        help="Total questions saved in your chat history"
    )


    st.divider()
    
    st.subheader("🚀 Quick Actions")

    action1, action2 = st.columns(2)

    with action1:
        st.markdown(
            """
            <div class="info-card">
                <div style="font-size: 30px;">📄</div>
                <h3 style="color: #172554;">Document Management</h3>
                <p style="color: #64748B;">
                    Upload documents, process text, create vector indexes
                    and manage your files.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "📂 Open Documents",
            key="dashboard_open_documents",
            use_container_width=True,
            type="primary"
):
            st.session_state.requested_page = "Documents"
            st.rerun()

    with action2:
        st.markdown(
            """
            <div class="info-card">
                <div style="font-size: 30px;">🤖</div>
                <h3 style="color: #172554;">AI Assistant</h3>
                <p style="color: #64748B;">
                    Ask questions about your documents and get
                    AI-powered answers.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "🤖 Open AI Assistant",
            key="dashboard_open_ai",
            use_container_width=True,
            type="primary"
):
            st.session_state.requested_page = "AI Assistant"
            st.rerun()

    st.divider()


    
   
    st.subheader("🕒 Recent Activity")

    if documents:

        for doc in documents[:5]:

            with st.container(border=True):

                col1, col2, col3 = st.columns([3, 1, 1])

                with col1:
                    st.markdown(
                        f"📄 **{doc['filename']}**"
                    )

                with col2:
                    st.caption(f"Document ID: {doc['id']}")

                with col3:
                    status = doc.get("status", "Unknown").title()

                    status_colors = {
                        "Indexed": "#16A34A",
                        "Processed": "#2563EB",
                        "Uploaded": "#D97706"
                    }

                    status_color = status_colors.get(
                        status, "#64748B"
                    )

                    st.markdown(
                        f"""
                        <span style="
                            background-color: {status_color}20;
                            color: {status_color};
                            padding: 6px 12px;
                            border-radius: 20px;
                            font-size: 12px;
                            font-weight: 700;
                        ">
                            {status}
                        </span>
                        """,
                        unsafe_allow_html=True
                    )

    else:
        st.info(
            "No recent activity yet. Upload your first document!"
        )


# =====================================================
# PAGE 2: DOCUMENT MANAGEMENT
# =====================================================

elif selected_page == "Documents":

    st.title("📁 Document Management")

    st.write(
        "Upload, process, index and manage your documents."
    )

    if not backend_connected:
        st.error("Backend is disconnected.")
        st.stop()

    st.divider()

    # Document statistics
    total_docs = len(documents)

    indexed_docs = sum(
        1 for doc in documents
        if doc.get("status") == "indexed"
    )

    processed_docs = sum(
        1 for doc in documents
        if doc.get("status") == "processed"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Documents", total_docs)
    col2.metric("Indexed", indexed_docs)
    col3.metric("Processed", processed_docs)

    st.divider()

    # Upload section
    st.subheader("📤 Upload New Document")

    with st.container(border=True):

        st.markdown("### Add your document")

        st.write(
            "Supported formats: PDF, DOCX and TXT"
        )

        st.caption("Maximum file size: 20 MB per file.")
        if st.session_state.get("upload_success_message"):
            st.success(st.session_state.upload_success_message)
            st.session_state.upload_success_message = None
        uploaded_file = st.file_uploader(
            "Choose your document",
            type=["pdf", "docx", "txt"],
            key=f"document_upload_{st.session_state.upload_widget_version}",
            max_upload_size=20
        )

        if uploaded_file is not None:

            file_size_mb = uploaded_file.size / (1024 * 1024)

            st.info(
                f"Selected: {uploaded_file.name} "
                f"({file_size_mb:.2f} MB)"
            )

            if file_size_mb > 20:
                st.error("File exceeds the 20 MB backend limit.")

            elif st.button(
                "⬆️ Upload Document",
                type="primary",
                use_container_width=True
            ):

                try:
                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type
                        )
                    }

                    with st.spinner("Uploading document..."):

                        response = requests.post(
                            f"{API_URL}/documents/upload",
                            headers=get_auth_headers(),
                            files=files,
                            timeout=120
                        )

                    if response.status_code == 200:

                        result = response.json()

                        st.session_state.active_document_id = (
                            result["document_id"]
                        )

                        st.session_state.upload_success_message = (
                            f"Document '{uploaded_file.name}' uploaded successfully!"
                        )

                        st.rerun()

                    else:
                        show_api_error(response, "Document upload")

                except requests.exceptions.Timeout:
                    st.error("Document upload timed out. Please try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Could not connect to the backend. Check that FastAPI is running.")
                except requests.exceptions.RequestException as error:
                    st.error(f"Document upload failed: {error}")

    st.divider()

    # Document list
    st.subheader("📚 Your Documents")

    if not documents:

        with st.container(border=True):

            st.markdown("### 📂 Your document library is empty")

            st.write(
                "You haven't uploaded any documents yet. "
                "Upload a PDF, DOCX or TXT file to get started."
            )

    else:

        st.write(f"**{len(documents)} document(s) available**")

        document_ids = [doc["id"] for doc in documents]

        default_index = 0

        if st.session_state.active_document_id in document_ids:
            default_index = document_ids.index(
                st.session_state.active_document_id
            )

        selected_document_id = st.selectbox(
            "Select a document to manage",
            options=document_ids,
            index=default_index,
            format_func=lambda doc_id: next(
                f"{doc['filename']} (ID: {doc['id']})"
                for doc in documents
                if doc["id"] == doc_id
            )
        )

        selected_document = get_document(
            selected_document_id,
            documents
        )

        st.session_state.active_document_id = selected_document_id

        if selected_document:

            with st.container(border=True):

                st.markdown("### 📄 Document Details")

                st.write("**Filename:**", selected_document["filename"])

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Document ID",
                    selected_document["id"]
                )

                col2.metric(
                    "Status",
                    selected_document.get(
                        "status", "Unknown"
                    ).title()
                )

                col3.metric(
                    "File Type",
                    selected_document.get(
                        "file_type", "Unknown"
                    ).upper().replace(".", "")
                )

            # Download original document
            st.subheader("⬇️ Download Original Document")

            download_state = st.session_state.document_download
            if (
                download_state is not None
                and download_state.get("document_id") != selected_document_id
            ):
                st.session_state.document_download = None
                download_state = None

            if st.button(
                "Prepare Document Download",
                key=f"prepare_download_{selected_document_id}",
                use_container_width=True
            ):
                try:
                    with st.spinner("Preparing your document..."):
                        download_response = requests.get(
                            f"{API_URL}/documents/{selected_document_id}/download",
                            headers=get_auth_headers(),
                            timeout=60
                        )

                    if download_response.status_code == 200:
                        st.session_state.document_download = {
                            "document_id": selected_document_id,
                            "filename": selected_document["filename"],
                            "content": download_response.content,
                            "mime_type": download_response.headers.get(
                                "content-type",
                                "application/octet-stream"
                            )
                        }
                        st.success("Your document is ready to download.")
                        st.rerun()
                    else:
                        show_api_error(download_response, "Document download")
                        

                except requests.exceptions.RequestException as error:
                    st.error(f"Download request failed: {error}")

            download_state = st.session_state.document_download
            if (
                download_state is not None
                and download_state.get("document_id") == selected_document_id
            ):
                st.download_button(
                    label="📥 Download Document",
                    data=download_state["content"],
                    file_name=download_state["filename"],
                    mime=download_state["mime_type"],
                    key=f"download_file_{selected_document_id}",
                    use_container_width=True
                )

            st.divider()

            # Document preview
            st.subheader("👁️ Document Preview")
            st.write(
                "Preview the extracted text from your uploaded PDF, DOCX or TXT file."
            )

            preview_state = st.session_state.document_preview
            if (
                preview_state is not None
                and preview_state.get("document_id") != selected_document_id
            ):
                st.session_state.document_preview = None
                preview_state = None

            if st.button(
                "📖 Preview Document",
                use_container_width=True
            ):
                try:
                    with st.spinner("Loading document preview..."):
                        preview_response = requests.get(
                            f"{API_URL}/documents/{selected_document_id}/preview",
                            headers=get_auth_headers(),
                            timeout=60
                        )

                    if preview_response.status_code == 200:
                        preview_result = preview_response.json()
                        st.session_state.document_preview = {
                            "document_id": selected_document_id,
                            "filename": preview_result.get("filename", selected_document["filename"]),
                            "pages": preview_result.get("pages", [])
                        }
                        st.rerun()
                    else:
                        show_api_error(preview_response, "Document preview")
                                

                except requests.exceptions.RequestException as error:
                    st.error(f"Preview request failed: {error}")

            preview_state = st.session_state.document_preview
            if (
                preview_state is not None
                and preview_state.get("document_id") == selected_document_id
            ):
                preview_pages = preview_state.get("pages", [])

                with st.container(border=True):
                    st.markdown(f"**{preview_state.get('filename', 'Document')}**")

                    if not preview_pages:
                        st.info("No readable text was found in this document.")
                    else:
                        st.caption(f"{len(preview_pages)} page(s) or text section(s)")

                        for page_index, page in enumerate(preview_pages, start=1):
                            page_number = page.get("page", page_index)
                            page_text = page.get("text", "")

                            with st.expander(f"Page / Section {page_number}", expanded=(page_index == 1)):
                                if page_text.strip():
                                    safe_text = html.escape(page_text)

                                    st.markdown(
                                        f'<div class="preview-content">{safe_text}</div>',
                                        unsafe_allow_html=True
                                    )
                                else:
                                    st.caption("This page or section contains no extractable text.")

                if st.button(
                    "✖ Close Preview",
                    key=f"close_preview_{selected_document_id}"
                ):
                    st.session_state.document_preview = None
                    st.rerun()

            st.divider()

            # Process document
            st.subheader("1️⃣ Process Document")

            st.write(
                "Extract text from your uploaded document."
            )

            if st.button(
                "⚙️ Process Document",
                use_container_width=True
            ):

                try:
                    with st.spinner("Processing document..."):

                        response = requests.post(
                            f"{API_URL}/documents/{selected_document_id}/process",
                            headers=get_auth_headers(),
                            timeout=180
                        )

                    if response.status_code == 200:
                        st.success("Document processed successfully!")
                        st.json(response.json())
                        

                    else:
                        show_api_error(response, "Document processing")

                except requests.exceptions.Timeout:
                    st.error("Document processing took too long. Please try again.")

                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to the backend. Check whether FastAPI is running.")

                except requests.exceptions.RequestException as error:
                    st.error(f"Document processing failed: {error}")
            st.divider()

            # Create vector index
            st.subheader("2️⃣ Create Vector Index")

            st.write(
                "Generate embeddings and store document vectors in FAISS."
            )

            if st.button(
                "🔍 Create Vector Index",
                type="primary",
                use_container_width=True
            ):

                try:
                    with st.spinner("Generating embeddings and indexing..."):

                        response = requests.post(
                            f"{API_URL}/documents/{selected_document_id}/index",
                            headers=get_auth_headers(),
                            timeout=300
                        )

                    if response.status_code == 200:
                        st.success("Document indexed successfully!")
                        st.json(response.json())
                        

                    else:
                        show_api_error(response, "Document indexing")

                except requests.exceptions.Timeout:
                    st.error("Vector indexing took too long. Please try again.")

                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to the backend. Check whether FastAPI is running.")

                except requests.exceptions.RequestException as error:
                    st.error(f"Document indexing failed: {error}")

            st.divider()

            # Delete document
            st.subheader("3️⃣ Delete Document")

            st.warning(
                "Deleting this document permanently removes its "
                "uploaded file, MySQL record, chat history and FAISS files."
            )

            confirm_delete = st.checkbox(
                f"I confirm deletion of {selected_document['filename']}",
                key=f"confirm_delete_{selected_document_id}"
            )

            if st.button(
                "🗑️ Delete Document",
                disabled=not confirm_delete,
                use_container_width=True
            ):

                try:
                    with st.spinner("Deleting document..."):

                        response = requests.delete(
                            f"{API_URL}/documents/{selected_document_id}",
                            headers=get_auth_headers(),
                            timeout=30
                        )

                    if response.status_code == 200:

                        st.session_state.active_document_id = None

                        st.success("Document deleted successfully!")
                        st.rerun()

                    else:
                        show_api_error(response, "Document deletion")

                except requests.exceptions.RequestException as error:
                    st.error(f"Deletion failed: {error}")



# =====================================================
# PAGE 3: AI ASSISTANT
# =====================================================

elif selected_page == "AI Assistant":

    st.title("🤖 IntelliDoc AI Assistant")

    st.write(
        "Ask questions and get answers from your uploaded documents."
    )

    if not backend_connected:
        st.error("Backend is disconnected.")
        st.stop()

    indexed_documents = [
        doc for doc in documents
        if doc.get("status") == "indexed"
    ]

    if not indexed_documents:

        st.warning(
            "No indexed documents available. "
            "Upload and index a document first."
        )

    else:

        document_ids = [
            doc["id"] for doc in indexed_documents
        ]

        default_index = 0

        if st.session_state.active_document_id in document_ids:
            default_index = document_ids.index(
                st.session_state.active_document_id
            )

        selected_document_id = st.selectbox(
            "Choose a document to chat with",
            options=document_ids,
            index=default_index,
            format_func=lambda doc_id: next(
                doc["filename"]
                for doc in indexed_documents
                if doc["id"] == doc_id
            )
        )

        st.session_state.active_document_id = selected_document_id

        selected_document = get_document(
            selected_document_id,
            indexed_documents
        )

        st.info(
            f"Currently chatting with: {selected_document['filename']}"
        )

        st.divider()

        # Load chat history
        chat_history = load_chat_history(selected_document_id)

        st.subheader("💬 Conversation History")

        if chat_history:

            st.caption(
                f"{len(chat_history)} saved conversation(s)"
            )

            if st.button("🗑️ Clear Chat History"):

                try:
                    response = requests.delete(
                        f"{API_URL}/documents/{selected_document_id}/chat-history",
                        headers=get_auth_headers(),
                        timeout=15
                    )

                    if response.status_code == 200:

                        st.success("Chat history cleared successfully!")

                        st.session_state.last_answer = None
                        st.session_state.last_sources = []
                        st.rerun()

                    else:
                        show_api_error(response, "Clear chat history")

                except requests.exceptions.RequestException as error:
                    st.error(f"Could not clear history: {error}")

            st.divider()

            for chat in chat_history:

                with st.chat_message("user"):
                    st.write(chat["question"])

                with st.chat_message("assistant"):
                    st.markdown(chat["answer"])

                    st.caption(
                        f"Saved at: {chat.get('created_at', 'Unknown')}"
                    )

        else:
            st.info("No previous conversations yet. Ask your first question!")
        
        # Voice Output
        if (
            st.session_state.last_answer
            and st.session_state.last_answer_document_id == selected_document_id
        ):
            answer_text = st.session_state.last_answer
            answer_json = json.dumps(answer_text)

            components.html(
                fr"""
                <div style="display: flex; gap: 10px;">
                    <button
                        id="speakAnswer"
                        style="background-color: #3157D5; color: white; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-size: 14px;"
                    >
                        🔊 Listen to Answer
                    </button>
                    <button
                        id="stopAnswer"
                        style="background-color: #DC2626; color: white; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-size: 14px;"
                    >
                        ⏹ Stop Listening
                    </button>
                </div>
                <script>
                    let answerText = {answer_json};
                    answerText = answerText
                        .replace(/\*\*(.*?)\*\*/g, '$1')
                        .replace(/\*(.*?)\*/g, '$1')
                        .replace(/#{{1,6}}\s/g, '')
                        .replace(/`/g, '')
                        .replace(/\[(.*?)\]\(.*?\)/g, '$1');

                    document.getElementById("speakAnswer").onclick = function() {{
                        window.speechSynthesis.cancel();
                        let voices = window.speechSynthesis.getVoices();
                        const speak = () => {{
                            voices = window.speechSynthesis.getVoices();
                            const selectedVoice = voices.find(voice =>
                                voice.lang.toLowerCase().startsWith("en")
                            );
                            if (!selectedVoice) {{
                                alert("No English voice is available in your browser.");
                                return;
                            }}
                            const speech = new SpeechSynthesisUtterance(answerText);
                            speech.lang = "en-IN";
                            speech.voice = selectedVoice;
                            speech.rate = 0.9;
                            window.speechSynthesis.speak(speech);
                        }};
                        if (voices.length === 0) {{
                            window.speechSynthesis.onvoiceschanged = speak;
                        }} else {{
                            speak();
                        }}
                    }};

                    document.getElementById("stopAnswer").onclick = function() {{
                        window.speechSynthesis.cancel();
                    }};
                </script>
                """,
                height=75
            )

        # Sources from the latest answer in this session
        if (
            st.session_state.last_answer
            and st.session_state.last_answer_document_id == selected_document_id
            and st.session_state.last_sources
        ):
            with st.expander("📚 Sources from latest answer"):
                for source in st.session_state.last_sources:
                    st.write(f"**Chunk:** {source['chunk_id']}")
                    st.write(f"**Page:** {source['page']}")
                    st.write(f"**Similarity:** {source['similarity_score']}")
                    st.write(source["text"])
                    st.divider()

        # Voice widget counter
        if "voice_widget_version" not in st.session_state:
            st.session_state.voice_widget_version = 0

        # Voice Input
        with st.container():
            
            voice_result = voice_component(
                key="intellidoc_voice_input",
                on_transcript_change=lambda: None
            )

            voice_question = getattr(
                voice_result,
                "transcript",
                None
            )


        # Text Input
        text_question = st.chat_input(
            "Ask anything about your document...",
            key="text_question"
        )

        question = None

        if voice_question:
            question = voice_question
            st.session_state.voice_widget_version += 1

        elif text_question:
            question = text_question

        # Ask Question
        if question:

            try:
                with st.spinner(
                    "Searching your document and generating answer..."
                ):

                    response = requests.post(
                        f"{API_URL}/documents/{selected_document_id}/ask",
                        headers=get_auth_headers(),
                        params={
                            "question": question,
                            "top_k": 3
                            
                        },
                        timeout=120
                    )

                if response.status_code == 200:

                    result = response.json()

                    st.session_state.last_answer = result["answer"]
                    st.session_state.last_sources = result["sources"]
                    st.session_state.last_answer_document_id = (
                        selected_document_id
                    )

                    st.rerun()

                else:
                    show_api_error(response, "Question")

            except requests.exceptions.RequestException as error:
                st.error(f"Question failed: {error}")


# =====================================================
# PAGE 4: ANALYTICS
# =====================================================

elif selected_page == "Analytics":

    st.title("📊 Analytics Dashboard")

    st.write(
        "View document and conversation statistics."
    )

    if not backend_connected:
        st.error("Backend is disconnected.")
        st.stop()

    total_documents = len(documents)

    indexed_documents = sum(
        1 for doc in documents
        if doc.get("status") == "indexed"
    )

    processed_documents = sum(
        1 for doc in documents
        if doc.get("status") == "processed"
    )

    uploaded_documents = sum(
        1 for doc in documents
        if doc.get("status") == "uploaded"
    )

    
    total_questions = 0

    for doc in documents:
        history = load_chat_history(doc["id"])
        total_questions += len(history)

    st.subheader("📌 Performance Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Documents",
            total_documents,
            help="Total documents uploaded"
        )

    with col2:
        st.metric(
            "Indexed Documents",
            indexed_documents,
            help="Documents ready for AI search"
        )

    with col3:
        st.metric(
            "Processed Documents",
            processed_documents,
            help="Documents with extracted text"
        )

    with col4:
        st.metric(
            "Total Questions",
            total_questions,
            help="Total questions saved in chat history"
        )

    st.divider()


    st.divider()

    
    st.subheader("📈 Document Status Distribution")

    if documents:

        chart_data = [
            {"Status": "Indexed", "Documents": indexed_documents},
            {"Status": "Processed", "Documents": processed_documents},
            {"Status": "Uploaded", "Documents": uploaded_documents}
        ]

        chart = alt.Chart(
            alt.Data(values=chart_data)
        ).mark_bar(
            cornerRadiusTopLeft=10,
            cornerRadiusTopRight=10,
            size=65
        ).encode(
            x=alt.X(
                "Status:N",
                title=None,
                sort=["Indexed", "Processed", "Uploaded"],
                axis=alt.Axis(
                    labelColor="#334155",
                    labelFontSize=13,
                    labelFontWeight="bold",
                    ticks=False,
                    domain=False
                )
            ),
            y=alt.Y(
                "Documents:Q",
                title="Number of Documents",
                axis=alt.Axis(
                    labelColor="#64748B",
                    titleColor="#334155",
                    gridColor="#E2E8F0",
                    tickMinStep=1,
                    domain=False
                )
            ),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(
                    domain=["Indexed", "Processed", "Uploaded"],
                    range=["#16A34A", "#3157D5", "#F59E0B"]
                ),
                legend=None
            ),
            tooltip=[
                alt.Tooltip("Status:N", title="Document Status"),
                alt.Tooltip("Documents:Q", title="Total Documents")
            ]
        ).properties(
            height=320,
            background="#FFFFFF"
        ).configure_view(
            stroke=None
        ).configure_axis(
            grid=True,
            labelFontSize=12,
            titleFontSize=13
        )

        st.altair_chart(
            chart,
            use_container_width=True,
            theme=None
        )


        
        st.subheader("📋 Document Details")

        document_table = []

        for doc in documents:
            document_table.append({
                "Document ID": doc["id"],
                "Filename": doc["filename"],
                "Status": doc.get("status", "Unknown").title(),
                "File Type": doc.get("file_type", "Unknown").upper().replace(".", "")
            })

        if document_table:
            st.dataframe(
                document_table,
                use_container_width=True,
                hide_index=True,
                height=min(350, 38 * (len(document_table) + 1) + 3),
                column_config={
                    "Document ID": st.column_config.NumberColumn(
                        "Document ID",
                        format="%d"
                    ),
                    "Filename": st.column_config.TextColumn(
                        "Document Name",
                        width="large"
                    ),
                    "Status": st.column_config.TextColumn(
                        "Processing Status"
                    ),
                    "File Type": st.column_config.TextColumn(
                        "File Format"
                    )
                }
            )


    else:
        st.info("Upload documents to see analytics.")


# =====================================================
# PAGE 5: SETTINGS
# =====================================================

elif selected_page == "Settings":

    
    st.markdown(
        """
<div style="background: linear-gradient(120deg, #172554 0%, #3157D5 60%, #6366F1 100%); padding: 28px; border-radius: 18px; margin-bottom: 20px; box-shadow: 0 8px 24px rgba(49, 87, 213, 0.15);">
    <h1 style="color: white; font-size: 30px; font-weight: 800; margin-bottom: 10px;">
        ⚙️ Application Settings
    </h1>
    <p style="color: #E0E7FF; font-size: 15px; margin-bottom: 0;">
        Manage configuration, explore technologies and learn about IntelliDoc AI.
    </p>
</div>
        """,
        unsafe_allow_html=True
    )

    st.divider()


    st.divider()

    
    st.subheader("🔌 Backend Configuration")

    with st.container(border=True):

        st.markdown("### FastAPI Server")

        col1, col2 = st.columns(2)

        with col1:
            st.caption("BACKEND API URL")
            st.code(API_URL, language=None)

        with col2:
            st.caption("CONNECTION STATUS")

            if backend_connected:
                st.success("🟢 Connected")
                st.caption("FastAPI backend is running successfully.")
            else:
                st.error("🔴 Disconnected")
                st.caption("Please start your FastAPI backend.")

    st.divider()


    
    st.subheader("🧠 Technology Stack")

    technologies = {
        "Frontend": "Streamlit",
        "Backend": "FastAPI",
        "Programming Language": "Python",
        "LLM Provider": "Groq",
        "Embedding Model": "all-MiniLM-L6-v2",
        "Vector Database": "FAISS",
        "Metadata Database": "MySQL",
        "Architecture": "Retrieval-Augmented Generation (RAG)"
    }

    tech_items = list(technologies.items())

    for i in range(0, len(tech_items), 2):

        col1, col2 = st.columns(2)

        for col, (name, value) in zip(
            [col1, col2],
            tech_items[i:i + 2]
        ):

            with col:
                with st.container(border=True):
                    st.caption(name.upper())
                    st.markdown(f"### {value}")

    st.divider()

    
    st.subheader("📚 About IntelliDoc AI")

    st.markdown(
        """
        <div class="info-card">
            <h3>🚀 Intelligent Document Assistant</h3>
            <p>
                IntelliDoc AI is a RAG-based document assistant that helps
                users upload documents, understand their content and get
                intelligent answers using AI.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### ✨ Key Features")

    features = [
        ("📄", "Document Upload", "Upload PDF, DOCX and TXT files."),
        ("🔍", "Text Processing", "Extract text and split it into chunks."),
        ("🧠", "Semantic Search", "Generate embeddings and search using FAISS."),
        ("🤖", "AI Question Answering", "Get document-based answers using Groq."),
        ("💬", "Chat History", "Save conversations in MySQL."),
        ("🔐", "User Authentication", "Secure login and separate user documents.")
    ]

    for i in range(0, len(features), 2):

        col1, col2 = st.columns(2)

        for col, (emoji, title, description) in zip(
            [col1, col2],
            features[i:i + 2]
        ):
            with col:
                with st.container(border=True):
                    st.markdown(f"### {emoji} {title}")
                    st.caption(description)



# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "IntelliDoc AI | FastAPI | Streamlit | MySQL | FAISS | Groq"
)
