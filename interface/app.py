import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

from sidebar_common import render_refresh_button
from theme import apply_theme

from retrieval.advanced_retriever import (
    load_models,
    connect_pinecone,
    retrieve
)

from answering.answer_generator import (
    connect_llm,
    generate_answer
)

from retrieval.structured_query import (
    is_expense_total_question,
    get_expense_total
)


# --------------------------------------------------
# 2. SAMPLE QUESTIONS
# --------------------------------------------------

SAMPLE_QUESTIONS = [
    "Who manages the IT department?",
    "What is Rahul Nair's employee ID?",
    "What is Priya Sharma's designation?",
    "Who manages the Finance department?",
    "What is the total IT department expenditure?",
    "How much was spent on IT hardware?",
    "How many annual leave days are available?",
    "How many sick leave days are available?",
    "What is the maternity leave policy?"
]


# --------------------------------------------------
# 3. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Company Knowledge AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# 4. CUSTOM CSS - ISOMETRIC, GLASS & MATTE (FIXED CLIPPING & WHITE PATCHES)
# --------------------------------------------------

apply_theme()


# --------------------------------------------------
# 5. BACKEND INITIALIZATION
# --------------------------------------------------

@st.cache_resource(show_spinner=False)
def initialize_backend():

    embedding_model, reranker = load_models()

    index = connect_pinecone()

    client = connect_llm()

    return embedding_model, reranker, index, client


# --------------------------------------------------
# 6. SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "scroll_to_bottom" not in st.session_state:
    st.session_state.scroll_to_bottom = False


# --------------------------------------------------
# 7. SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("## 🤖 Company Knowledge AI")

    st.caption("INTERNAL KNOWLEDGE ASSISTANT")

    st.divider()

    render_refresh_button()

    st.divider()

    st.markdown("### About")

    st.write(
        """
        Search and interact with your company's
        internal knowledge base.

        Get answers from indexed company documents
        with supporting source references.
        """
    )

    st.divider()

    st.markdown("### Capabilities")

    st.markdown(
        """
        - Employee information
        - Department details
        - Company expenses
        - HR policies
        - Document-based Q&A
        """
    )

    st.divider()

    if st.button(
        "🗑️  Clear Conversation",
        use_container_width=True,
        type="primary"
    ):

        st.session_state.messages = []

        st.session_state.scroll_to_bottom = False

        st.rerun()

    st.divider()

    st.markdown("### Technology")

    st.caption("Python · Streamlit · Pinecone")

    st.caption("Sentence Transformers · OpenRouter")


# --------------------------------------------------
# 8. MAIN HEADER
# --------------------------------------------------

st.markdown(
    """
    <div class="header-container">
        <div class="isometric-badge">✦ Enterprise Intelligence · Verified RAG</div>
        <div class="main-header">
            Company Knowledge AI
        </div>
        <div class="main-subtitle">
            Your intelligent assistant for company information, department records, and internal policies with citation transparency.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# 9. INITIALIZE BACKEND
# --------------------------------------------------

try:

    with st.spinner("Connecting to AI services..."):

        (
            embedding_model,
            reranker,
            index,
            client
        ) = initialize_backend()

except Exception as error:

    st.error("Unable to initialize the AI backend.")

    st.exception(error)

    st.stop()


# --------------------------------------------------
# 10. WELCOME SCREEN
# --------------------------------------------------

if not st.session_state.messages:

    st.html("""
    <div class="welcome-card">
        <div class="welcome-layout">
            <div class="welcome-content">
                <div class="welcome-title">
                    Welcome! How can I help you today?
                </div>
                <div class="welcome-description">
                    Ask questions about team members, department structures, operational expenditures, and company policies. I will retrieve verified records from company documentation with exact source citations.
                </div>
                <div class="welcome-features">
                    <span class="feature-pill">📐 Isometric Grid Layering</span>
                    <span class="feature-pill">💎 Frosted Glass Surfaces</span>
                    <span class="feature-pill">🛡️ Verified Citations</span>
                </div>
            </div>
            <svg class="isometric-cube-visual" viewBox="0 0 160 160" fill="none" xmlns="http://www.w3.org/2000/svg">
                <!-- Ambient Back Glow -->
                <circle cx="80" cy="80" r="60" fill="url(#heroGlow)" opacity="0.45" filter="blur(12px)"/>
                
                <!-- Bottom Base: Isometric Grid Slab -->
                <g opacity="0.7">
                    <path d="M80 140 L135 108 L80 76 L25 108 Z" fill="url(#slabTop)" stroke="rgba(99,102,241,0.4)" stroke-width="1.2"/>
                    <path d="M25 108 L80 140 L80 148 L25 116 Z" fill="url(#slabLeft)" stroke="rgba(99,102,241,0.3)" stroke-width="1"/>
                    <path d="M80 140 L135 108 L135 116 L80 148 Z" fill="url(#slabRight)" stroke="rgba(99,102,241,0.3)" stroke-width="1"/>
                </g>

                <!-- Middle Layer: Frosted Glass Prism -->
                <g opacity="0.85">
                    <path d="M80 110 L125 84 L80 58 L35 84 Z" fill="url(#glassTop)" stroke="rgba(147,197,253,0.5)" stroke-width="1.2"/>
                    <path d="M35 84 L80 110 L80 118 L35 92 Z" fill="url(#glassLeft)" stroke="rgba(147,197,253,0.35)" stroke-width="1"/>
                    <path d="M80 110 L125 84 L125 92 L80 118 Z" fill="url(#glassRight)" stroke="rgba(147,197,253,0.35)" stroke-width="1"/>
                </g>

                <!-- Floating Glowing Core Cube -->
                <g>
                    <!-- Top Face with Specular Reflection -->
                    <path d="M80 65 L115 45 L80 25 L45 45 Z" fill="url(#coreTop)" stroke="rgba(255,255,255,0.75)" stroke-width="1.4"/>
                    <!-- Left Face -->
                    <path d="M45 45 L80 65 L80 92 L45 72 Z" fill="url(#coreLeft)" stroke="rgba(56,189,248,0.55)" stroke-width="1.2"/>
                    <!-- Right Face -->
                    <path d="M80 65 L115 45 L115 72 L80 92 Z" fill="url(#coreRight)" stroke="rgba(99,102,241,0.65)" stroke-width="1.2"/>
                    <!-- Center Beacon Node -->
                    <circle cx="80" cy="45" r="3.5" fill="#ffffff" filter="drop-shadow(0 0 5px #38bdf8)"/>
                </g>

                <!-- Gradients -->
                <defs>
                    <radialGradient id="heroGlow" cx="50%" cy="50%" r="50%">
                        <stop offset="0%" stop-color="#38bdf8"/>
                        <stop offset="60%" stop-color="#6366f1"/>
                        <stop offset="100%" stop-color="transparent"/>
                    </radialGradient>
                    <linearGradient id="slabTop" x1="25" y1="76" x2="135" y2="140" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#1e1b4b" stop-opacity="0.85"/>
                        <stop offset="100%" stop-color="#0f172a" stop-opacity="0.95"/>
                    </linearGradient>
                    <linearGradient id="slabLeft" x1="25" y1="108" x2="80" y2="148" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#0f172a"/>
                        <stop offset="100%" stop-color="#020617"/>
                    </linearGradient>
                    <linearGradient id="slabRight" x1="80" y1="140" x2="135" y2="116" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#1e1b4b"/>
                        <stop offset="100%" stop-color="#090d1a"/>
                    </linearGradient>
                    <linearGradient id="glassTop" x1="35" y1="58" x2="125" y2="110" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.45"/>
                        <stop offset="100%" stop-color="#6366f1" stop-opacity="0.25"/>
                    </linearGradient>
                    <linearGradient id="glassLeft" x1="35" y1="84" x2="80" y2="118" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#1d4ed8" stop-opacity="0.55"/>
                        <stop offset="100%" stop-color="#0f172a" stop-opacity="0.75"/>
                    </linearGradient>
                    <linearGradient id="glassRight" x1="80" y1="110" x2="125" y2="92" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#4338ca" stop-opacity="0.55"/>
                        <stop offset="100%" stop-color="#172554" stop-opacity="0.75"/>
                    </linearGradient>
                    <linearGradient id="coreTop" x1="45" y1="25" x2="115" y2="65" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#ffffff"/>
                        <stop offset="40%" stop-color="#7dd3fc"/>
                        <stop offset="100%" stop-color="#38bdf8"/>
                    </linearGradient>
                    <linearGradient id="coreLeft" x1="45" y1="45" x2="80" y2="92" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#0284c7"/>
                        <stop offset="100%" stop-color="#1e3a8a"/>
                    </linearGradient>
                    <linearGradient id="coreRight" x1="80" y1="65" x2="115" y2="72" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#4f46e5"/>
                        <stop offset="100%" stop-color="#312e81"/>
                    </linearGradient>
                </defs>
            </svg>
        </div>
    </div>
    """)

    st.markdown("### 💡 Try asking something")

    st.caption(
        "Choose a sample question below or type your own question."
    )


# --------------------------------------------------
# 11. SAMPLE QUESTION SELECTOR
# --------------------------------------------------

selected_question = st.selectbox(
    "Select a sample question",
    options=SAMPLE_QUESTIONS,
    index=None,
    placeholder="Choose a question to get started...",
    label_visibility="collapsed"
)

ask_sample = st.button(
    "Ask Selected Question",
    disabled=selected_question is None,
    use_container_width=True
)


# --------------------------------------------------
# 12. DISPLAY CHAT HISTORY
# --------------------------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            sources = message.get("sources", [])

            if sources:

                with st.expander(
                    "📚 View Supporting Sources"
                ):

                    for source in sources:

                        st.markdown(
                            f"""
                            **Source {source['source_number']}**

                            - Document: `{source['file_name']}`
                            - Record ID: `{source['record_id']}`
                            """
                        )


# --------------------------------------------------
# 13. AUTOMATIC SCROLL
# --------------------------------------------------

if st.session_state.scroll_to_bottom:

    components.html(
        """
        <script>

        function scrollToLatestMessage() {

            const doc = window.parent.document;

            const main = doc.querySelector(
                '[data-testid="stAppViewContainer"]'
            );

            if (main) {

                main.scrollTo({
                    top: main.scrollHeight,
                    behavior: "smooth"
                });

            } else {

                window.parent.scrollTo({
                    top: doc.body.scrollHeight,
                    behavior: "smooth"
                });

            }
        }

        scrollToLatestMessage();

        setTimeout(scrollToLatestMessage, 300);

        setTimeout(scrollToLatestMessage, 800);

        </script>
        """,
        height=1,
        scrolling=False
    )

    st.session_state.scroll_to_bottom = False


# --------------------------------------------------
# 14. CHAT INPUT
# --------------------------------------------------

typed_question = st.chat_input(
    "Ask anything about your company..."
)


# --------------------------------------------------
# 15. SELECT QUESTION
# --------------------------------------------------

question = None

if ask_sample and selected_question:

    question = selected_question

elif typed_question:

    question = typed_question.strip()


# --------------------------------------------------
# 16. PROCESS QUESTION
# --------------------------------------------------

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        try:

            # Expense totals are calculated from the complete structured
            # expense dataset, not from the limited top-K RAG results.
            if is_expense_total_question(question):
                with st.spinner("Calculating expense total from company records..."):
                    result = get_expense_total(question)
            else:
                with st.spinner("Searching company documents..."):
                    retrieved_documents = retrieve(
                        question,
                        embedding_model,
                        reranker,
                        index
                    )

                with st.spinner("Generating answer..."):
                    result = generate_answer(
                        client,
                        question,
                        retrieved_documents
                    )

            answer = result.get("answer")
            sources = result.get("sources") or []

            if not isinstance(answer, str) or not answer.strip():
                answer = (
                    "The AI service is temporarily unavailable. "
                    "Please try again later."
                )
                sources = []
            else:
                answer = answer.strip()

            st.markdown(answer)

            if sources:

                with st.expander(
                    "📚 View Supporting Sources",
                    expanded=True
                ):

                    for source in sources:

                        st.markdown(
                            f"""
                            **Source {source['source_number']}**

                            - Document: `{source['file_name']}`
                            - Record ID: `{source['record_id']}`
                            """
                        )

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources
            })

        except Exception as error:

            error_message = (
                "Something went wrong while processing "
                "your question. Please try again."
            )

            print("Question processing error:", repr(error))
            st.error(error_message)

            st.session_state.messages.append({
                "role": "assistant",
                "content": error_message,
                "sources": []
            })

    st.session_state.scroll_to_bottom = True

    st.rerun()