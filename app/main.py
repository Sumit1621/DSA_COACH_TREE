"""
DSA Coach Tree - Main Streamlit Application
============================================

Project structure:

    app/
        main.py
        code_page.py

Normal DSA conversation:

    Streamlit
        ↓
    DSATreeOrchestrator
        ↓
    RAG Agent

Coding practice:

    Sidebar
        ↓
    💻 Code
        ↓
    code_page.py
        ↓
    StepEvaluatorSession
        ↓
    step_evaluator_agent.py
"""

import sys
import uuid
from pathlib import Path

import streamlit as st


# ============================================================
# 1. PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# 2. IMPORT RAG ORCHESTRATOR
# ============================================================

from agent.supervisor import DSATreeOrchestrator
from app.code_page import render_code_page
from rag.attachments import relevant_excerpts
from rag.retriever import get_retriever

# ============================================================
# 3. PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="DSA Coach Tree",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# 5. CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    /* ======================================================
       WELCOME SCREEN
       ====================================================== */

    .welcome-title {
        margin-top: 0px !important;
        margin-bottom: 0px !important;
        padding-bottom: 0px !important;
    }

    .welcome-subtitle {
        margin-top: -5px !important;
        padding-top: 0px !important;
        font-size: 18px;
    }


    /* ======================================================
       SIDEBAR
       ====================================================== */

    section[data-testid="stSidebar"] {
        padding-top: 1rem;
    }


    /* ======================================================
       CHAT INPUT
       ====================================================== */

    div[data-testid="stChatInput"] {
        margin-top: 0px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 6. SESSION STATE
# ============================================================

def new_chat():
    """
    Each chat owns its orchestrator, so reopening one from the history
    continues with that chat's memory instead of another chat's.
    """
    return {
        "id": str(uuid.uuid4()),
        "title": None,
        "messages": [],
        "pending": None,
        "orchestrator": DSATreeOrchestrator(),
    }


if "chat" not in st.session_state:

    st.session_state.chat = new_chat()


# Keyed by id, not title: two chats may start with the same question.
if "chat_sessions" not in st.session_state:

    st.session_state.chat_sessions = {}


if "show_file_uploader" not in st.session_state:

    st.session_state.show_file_uploader = False


if "uploaded_files" not in st.session_state:

    st.session_state.uploaded_files = []


# ============================================================
# 7. CURRENT PAGE
# ============================================================

if "current_page" not in st.session_state:

    st.session_state.current_page = "chat"


# ============================================================
# 8. SIDEBAR
# ============================================================

with st.sidebar:

    # --------------------------------------------------------
    # Logo
    # --------------------------------------------------------

    st.markdown(
        """
        <div style="
            padding: 5px 0 10px 0;
        ">
            <h2 style="
                margin: 0;
                padding: 0;
            ">
                🌳 DSA Coach Tree
            </h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()


    # ========================================================
    # Q&A
    # ========================================================

    if st.button(
        "💬 Q&A",
        width="stretch",
        key="sidebar_qa",
    ):

        st.session_state.current_page = "chat"

        st.rerun()


    # ========================================================
    # CODE
    # ========================================================

    if st.button(
        "💻 Code",
        width="stretch",
        key="sidebar_code",
    ):

        st.session_state.current_page = "code"

        st.rerun()


    # ========================================================
    # PROFILE
    # ========================================================

    st.button(
        "👤 Profile",
        width="stretch",
        key="sidebar_profile",
        disabled=True,
        help="Not available yet",
    )


    # ========================================================
    # NEW CHAT
    # ========================================================

    if st.button(
        "➕ New Chat",
        width="stretch",
        key="sidebar_new_chat",
    ):

        st.session_state.chat = new_chat()

        st.session_state.current_page = "chat"

        st.rerun()


    # ========================================================
    # SETTINGS
    # ========================================================

    st.button(
        "⚙️ Settings",
        width="stretch",
        key="sidebar_settings",
        disabled=True,
        help="Not available yet",
    )


    # ========================================================
    # LOGOUT
    # ========================================================

    st.button(
        "🚪 Logout",
        width="stretch",
        key="sidebar_logout",
        disabled=True,
        help="Not available yet",
    )


    st.divider()


    # ========================================================
    # CHAT HISTORY
    # ========================================================

    with st.expander(
        "📜 Chat History",
        expanded=True,
    ):

        search_text = st.text_input(
            "Search history",
            placeholder="Search history...",
            label_visibility="collapsed",
            key="history_search",
        )


        filtered_chats = [
            chat
            for chat in reversed(st.session_state.chat_sessions.values())
            if search_text.lower() in chat["title"].lower()
        ]


        if not filtered_chats:

            st.caption(
                "No matching chats."
                if st.session_state.chat_sessions
                else "No chats yet."
            )

        else:

            for chat in filtered_chats:

                title = chat["title"]

                display_title = (
                    title[:35] + "..."
                    if len(title) > 35
                    else title
                )


                if st.button(
                    display_title,
                    key=f"history_{chat['id']}",
                    width="stretch",
                ):

                    st.session_state.chat = chat

                    st.session_state.current_page = "chat"

                    st.rerun()


# ============================================================
# 9. PAGE ROUTING
# ============================================================
if st.session_state.current_page == "code":
    render_code_page()
    st.stop()
# ============================================================
# 10. MAIN CHAT PAGE
# ============================================================


chat = st.session_state.chat


# Load the knowledge base up front, so a setup problem is reported here
# instead of in the middle of an answer.
try:

    with st.spinner("🌳 Loading the knowledge base..."):

        get_retriever()

except Exception as error:

    st.warning(
        f"The knowledge base is not available: {error}"
    )


# ============================================================
# WELCOME SCREEN
# ============================================================

if not chat["messages"]:

    st.markdown(
        """
        <h1 class="welcome-title">
            💬 DSA Coach Tree
        </h1>

        <div class="welcome-subtitle">
            Ask me anything about Trees and Data Structures.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# 11. DISPLAY CONVERSATION
# ============================================================

else:

    for message in chat["messages"]:

        role = message["role"]

        content = message["content"]


        if role == "user":

            with st.chat_message("user"):

                st.markdown(content)


        elif role == "assistant":

            with st.chat_message("assistant"):

                st.markdown(content)


# ============================================================
# ANSWER THE PENDING QUESTION
# ============================================================

if chat["pending"]:

    with st.chat_message("assistant"), st.spinner("🌳 Thinking..."):

        try:

            reply = chat["orchestrator"].send_message(
                chat["pending"],
                attachments=relevant_excerpts(
                    st.session_state.uploaded_files,
                    chat["pending"],
                ),
            )

        except Exception as error:

            reply = (
                "⚠️ I couldn't process your question.\n\n"
                f"Error: `{error}`"
            )

    chat["messages"].append(
        {
            "role": "assistant",
            "content": reply,
        }
    )

    chat["pending"] = None

    st.rerun()


# ============================================================
# 12. FILE UPLOAD
# ============================================================

if st.session_state.show_file_uploader:

    uploaded_files = st.file_uploader(
        "Select files",
        type=[
            "pdf",
            "md",
            "txt",
            "csv",
            "json",
            "py",
            "ipynb",
        ],
        accept_multiple_files=True,
        label_visibility="visible",
        key="chat_file_uploader",
    )


    # Also when empty, so a removed file is no longer used.
    st.session_state.uploaded_files = [
        (file.name, file.getvalue())
        for file in uploaded_files
    ]

    if uploaded_files:

        st.success(
            f"{len(uploaded_files)} file(s) attached to your questions."
        )

        for file in uploaded_files:

            st.caption(
                f"📄 {file.name}"
            )


# ============================================================
# 13. INPUT CONTROL
# ============================================================

col_plus, col_input, col_voice = st.columns(
    [1, 12, 1],
    vertical_alignment="bottom",
)


# ============================================================
# 14. PLUS BUTTON
# ============================================================

with col_plus:

    if st.button(
        "＋",
        help="Attach files",
        width="stretch",
        key="chat_plus_button",
    ):

        st.session_state.show_file_uploader = (
            not st.session_state.show_file_uploader
        )

        st.rerun()


# ============================================================
# 15. CHAT INPUT
# ============================================================

with col_input:

    prompt = st.chat_input(
        "Ask your DSA question..."
    )


# ============================================================
# 16. VOICE BUTTON
# ============================================================

with col_voice:

    voice_clicked = st.button(
        "🎤",
        help="Voice input",
        width="stretch",
        key="chat_voice_button",
    )


if voice_clicked:

    st.info(
        "🎤 Voice input is not connected yet."
    )


# ============================================================
# 17. SEND MESSAGE
# ============================================================

if prompt:

    if chat["title"] is None:

        title = " ".join(prompt.split())

        chat["title"] = title[:45] + "..." if len(title) > 45 else title

        st.session_state.chat_sessions[chat["id"]] = chat


    # Rerun so the question is visible while the answer is generated.
    chat["messages"].append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    chat["pending"] = prompt

    st.rerun()
