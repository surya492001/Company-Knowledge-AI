import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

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

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* ==========================================================================
   1. STREAMLIT ROOT VARIABLES & COMPLETE THEME INVERSION (NO WHITE LEAKS)
   ========================================================================== */

:root {
    /* Override Streamlit native CSS custom properties */
    --primary-color: #3b82f6 !important;
    --background-color: #060913 !important;
    --secondary-background-color: #0d1527 !important;
    --text-color: #f8fafc !important;
    --font: 'Plus Jakarta Sans', sans-serif !important;

    /* Custom Design Tokens */
    --bg-base: #060913;
    --glass-bg: rgba(13, 20, 38, 0.68);
    --glass-border: rgba(255, 255, 255, 0.08);
    --glass-border-bright: rgba(255, 255, 255, 0.18);
    --matte-surface: #0d1527;
    --matte-surface-elevated: #15223c;
    --accent-blue: #3b82f6;
    --accent-indigo: #6366f1;
    --accent-cyan: #06b6d4;
    --text-primary: #f8fafc;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
}

/* Force dark canvas on all structural HTML roots */
html, body, #root, .stApp {
    background-color: #060913 !important;
    color: #f8fafc !important;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    -webkit-font-smoothing: antialiased;
    margin: 0 !important;
    padding: 0 !important;
    box-sizing: border-box !important;
}

/* Eliminate horizontal scrollbar from overflowing elements */
body {
    overflow-x: hidden !important;
}

/* Streamlit main view container resets */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
section.main {
    background: transparent !important;
    background-color: transparent !important;
}

/* Remove default rainbow line at the top of Streamlit */
[data-testid="stDecoration"] {
    display: none !important;
    height: 0px !important;
}

/* Top fixed header: Matte frosted glass */
[data-testid="stHeader"] {
    background: rgba(6, 9, 19, 0.78) !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important;
}

[data-testid="stToolbar"] {
    color: #94a3b8 !important;
}

/* ==========================================================================
   2. ELIMINATE WHITE PATCHES IN STREAMLIT DOCKS & WIDGETS
   ========================================================================== */

/* 1. Bottom Dock (stBottom) - The #1 cause of the white bottom bar in Streamlit */
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stChatFloatingInputContainer"] {
    background: transparent !important;
    background-color: transparent !important;
}

/* Smooth glass gradient overlay on the bottom container */
[data-testid="stBottom"] {
    background: linear-gradient(
        180deg,
        rgba(6, 9, 19, 0) 0%,
        rgba(6, 9, 19, 0.85) 35%,
        rgba(6, 9, 19, 0.98) 100%
    ) !important;
    backdrop-filter: blur(14px) !important;
    -webkit-backdrop-filter: blur(14px) !important;
    padding-bottom: 0.85rem !important;
}

/* 2. Chat Input Floating Bar */
[data-testid="stChatInput"] {
    background: rgba(14, 21, 38, 0.88) !important;
    background-color: rgba(14, 21, 38, 0.88) !important;
    backdrop-filter: blur(24px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(24px) saturate(180%) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-top: 1px solid rgba(255, 255, 255, 0.22) !important;
    border-radius: 18px !important;
    box-shadow: 
        0 20px 48px -10px rgba(0, 0, 0, 0.65),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.16) !important;
    transition: all 0.25s ease;
    margin-bottom: 0.5rem;
}

[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] div {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
}

[data-testid="stChatInput"]:focus-within {
    border-color: rgba(96, 165, 250, 0.5) !important;
    box-shadow: 
        0 20px 48px -10px rgba(0, 0, 0, 0.75),
        0 0 0 3px rgba(59, 130, 246, 0.2),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.25) !important;
}

[data-testid="stChatInput"] textarea {
    color: #ffffff !important;
    background: transparent !important;
    background-color: transparent !important;
    caret-color: #38bdf8;
    font-size: 0.95rem;
    border: none !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #64748b !important;
}

[data-testid="stChatInput"] button {
    border-radius: 10px !important;
    color: #93c5fd !important;
    background: rgba(59, 130, 246, 0.25) !important;
    border: 1px solid rgba(96, 165, 250, 0.3) !important;
}

[data-testid="stChatInput"] button:hover {
    background: rgba(59, 130, 246, 0.45) !important;
    border-color: rgba(147, 197, 253, 0.6) !important;
    color: #ffffff !important;
}

[data-testid="stChatInput"] button svg {
    fill: #93c5fd !important;
}

/* 3. Auto-scroll iframe component - zero height and transparent to prevent white glitch line */
iframe[title="streamlit.components.v1.html"],
[data-testid="stCustomComponentV1"],
iframe {
    height: 0px !important;
    min-height: 0px !important;
    margin: 0px !important;
    padding: 0px !important;
    border: none !important;
    background: transparent !important;
    background-color: transparent !important;
    opacity: 0 !important;
    pointer-events: none !important;
}

/* 4. Selectbox & Dropdown Popovers (Attached to body) */
div[data-baseweb="popover"],
div[data-baseweb="menu"],
ul[role="listbox"] {
    background-color: #0d1527 !important;
    background: #0d1527 !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 12px !important;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.7) !important;
    color: #f8fafc !important;
}

li[role="option"] {
    background: transparent !important;
    color: #e2e8f0 !important;
    border-radius: 8px !important;
    margin: 3px 6px !important;
    white-space: normal !important;
    word-break: break-word !important;
    line-height: 1.45 !important;
    padding: 10px 14px !important;
    transition: background 0.15s ease !important;
}

li[role="option"]:hover,
li[role="option"][aria-selected="true"] {
    background: rgba(59, 130, 246, 0.25) !important;
    color: #ffffff !important;
}

[data-testid="stSelectbox"] {
    margin-bottom: 0.6rem;
    width: 100% !important;
}

[data-testid="stSelectbox"] [data-baseweb="select"] {
    background-color: transparent !important;
}

[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background: rgba(15, 23, 42, 0.75) !important;
    background-color: rgba(15, 23, 42, 0.75) !important;
    backdrop-filter: blur(14px) !important;
    -webkit-backdrop-filter: blur(14px) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-top: 1px solid rgba(255, 255, 255, 0.18) !important;
    border-radius: 12px !important;
    min-height: 48px !important;
    box-shadow: 
        0 4px 16px rgba(0, 0, 0, 0.25),
        inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
    transition: all 0.2s ease;
}

[data-testid="stSelectbox"] [data-baseweb="select"] > div:hover {
    border-color: rgba(147, 197, 253, 0.32) !important;
}

[data-testid="stSelectbox"] [data-baseweb="select"] * {
    color: #f1f5f9 !important;
    font-size: 0.92rem;
}

[data-testid="stSelectbox"] svg {
    fill: #94a3b8 !important;
    color: #94a3b8 !important;
}

/* 5. Supporting Sources Expander */
[data-testid="stExpander"],
details[data-testid="stExpander"] {
    background: rgba(11, 18, 34, 0.65) !important;
    background-color: rgba(11, 18, 34, 0.65) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 14px !important;
    margin-top: 1rem !important;
    width: 100% !important;
    box-sizing: border-box !important;
    overflow: hidden;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

[data-testid="stExpander"] summary {
    background: transparent !important;
    background-color: transparent !important;
    color: #93c5fd !important;
    font-weight: 600;
    font-size: 0.88rem;
    padding: 0.8rem 1.1rem !important;
    transition: all 0.2s ease;
}

[data-testid="stExpander"] summary:hover {
    color: #bfdbfe !important;
    background: rgba(255, 255, 255, 0.03) !important;
}

[data-testid="stExpander"] summary span {
    color: #93c5fd !important;
}

[data-testid="stExpander"] [data-testid="stExpanderDetails"],
[data-testid="stExpanderDetails"] {
    padding: 0.85rem 1.3rem 1.3rem 1.3rem !important;
    border-top: 1px solid rgba(255, 255, 255, 0.06) !important;
    background: rgba(6, 10, 20, 0.45) !important;
    background-color: rgba(6, 10, 20, 0.45) !important;
    overflow-wrap: break-word !important;
}

[data-testid="stExpander"] svg {
    fill: #93c5fd !important;
    color: #93c5fd !important;
}

/* ==========================================================================
   3. CLIPPING PREVENTION (VIEWPORT, SPACING & RESPONSIVENESS)
   ========================================================================== */

/* Clearance against fixed stHeader and fixed stBottom */
.block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 1140px !important;
    width: 100% !important;
    padding-top: 5rem !important;      /* Clears top header - no title cut */
    padding-bottom: 12rem !important;  /* Clears bottom chat dock - no answer/sources cut */
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    box-sizing: border-box !important;
    position: relative !important;
    z-index: 1 !important;
}

/* Ambient Radial Glow Fields */
.stApp {
    background-image: 
        radial-gradient(at 0% 0%, rgba(30, 58, 138, 0.25) 0px, transparent 55%),
        radial-gradient(at 100% 0%, rgba(99, 102, 241, 0.18) 0px, transparent 50%),
        radial-gradient(at 50% 100%, rgba(6, 182, 212, 0.12) 0px, transparent 60%) !important;
    background-attachment: fixed !important;
}

/* Isometric geometric projection grid using inset: 0 to prevent 100vw horizontal overflow */
.stApp::before {
    content: "";
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 0;
    opacity: 0.15;
    background-image: 
        linear-gradient(30deg, rgba(99, 102, 241, 0.15) 1px, transparent 1px),
        linear-gradient(150deg, rgba(99, 102, 241, 0.15) 1px, transparent 1px),
        linear-gradient(90deg, rgba(99, 102, 241, 0.09) 1px, transparent 1px);
    background-size: 56px 97px;
}

/* Matte custom scrollbar */
::-webkit-scrollbar {
    width: 7px;
    height: 7px;
}
::-webkit-scrollbar-track {
    background: rgba(6, 9, 19, 0.4);
}
::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.16);
    border-radius: 9999px;
    border: 2px solid transparent;
    background-clip: padding-box;
}
::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.28);
    background-clip: padding-box;
}

/* ==========================================================================
   4. CHAT MESSAGES - OBSIDIAN MATTE GLASS (NO CLIPPING, UNIVERSAL SELECTOR)
   ========================================================================== */

[data-testid="stChatMessage"] {
    background: rgba(14, 21, 38, 0.72) !important;
    background-color: rgba(14, 21, 38, 0.72) !important;
    backdrop-filter: blur(16px) saturate(160%) !important;
    -webkit-backdrop-filter: blur(16px) saturate(160%) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-top: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 16px !important;
    padding: 1.25rem 1.45rem !important;
    margin-bottom: 1.15rem !important;
    box-shadow: 
        0 10px 28px -5px rgba(0, 0, 0, 0.42),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.08) !important;
    width: 100% !important;
    box-sizing: border-box !important;
    overflow-wrap: break-word !important;
    word-break: break-word !important;
    transition: border-color 0.2s ease;
}

[data-testid="stChatMessage"]:hover {
    border-color: rgba(255, 255, 255, 0.15) !important;
}

[data-testid="stChatMessageContent"],
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
    background: transparent !important;
    background-color: transparent !important;
    min-width: 0 !important;
    width: 100% !important;
    overflow-wrap: break-word !important;
    word-break: break-word !important;
}

[data-testid="stChatMessage"] p, 
[data-testid="stChatMessage"] li {
    color: #e2e8f0 !important;
    line-height: 1.7;
    font-size: 0.96rem;
}

[data-testid="stChatMessage"] strong {
    color: #ffffff;
}

[data-testid="stChatMessageAvatar"] {
    background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    border-radius: 12px !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3) !important;
    flex-shrink: 0 !important;
}

/* ==========================================================================
   5. WELCOME HERO - FLUID RESPONSIVE (PREVENTS CUTOFF ON SMALL/MEDIUM SCREENS)
   ========================================================================== */

.welcome-card {
    position: relative;
    background: linear-gradient(
        135deg,
        rgba(23, 37, 84, 0.55) 0%,
        rgba(30, 27, 75, 0.5) 50%,
        rgba(15, 23, 42, 0.72) 100%
    );
    backdrop-filter: blur(24px) saturate(180%);
    -webkit-backdrop-filter: blur(24px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-top: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 20px;
    padding: 2.2rem 2.4rem;
    margin: 1.2rem 0 2rem 0;
    box-shadow: 
        0 24px 48px -12px rgba(0, 0, 0, 0.55),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.2),
        inset 0 0 24px rgba(59, 130, 246, 0.08);
    width: 100%;
    box-sizing: border-box;
    overflow: hidden;
}

.welcome-card::after {
    content: "";
    position: absolute;
    top: -40%;
    right: -15%;
    width: 360px;
    height: 360px;
    background: radial-gradient(circle, rgba(99, 102, 241, 0.28) 0%, transparent 70%);
    pointer-events: none;
    filter: blur(40px);
}

.welcome-layout {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 2rem;
    position: relative;
    z-index: 1;
    width: 100%;
    box-sizing: border-box;
}

.welcome-content {
    flex: 1 1 320px;
    min-width: 0;
}

.welcome-title {
    font-size: 1.75rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #ffffff !important;
    margin-bottom: 0.75rem;
}

.welcome-description {
    font-size: 0.96rem;
    color: #cbd5e1 !important;
    line-height: 1.75;
    width: 100%;
}

.welcome-features {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-top: 1.4rem;
}

.feature-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 6px 14px;
    background: rgba(255, 255, 255, 0.05);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 9999px;
    font-size: 0.82rem;
    font-weight: 500;
    color: #e2e8f0;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12);
}

.isometric-cube-visual {
    width: 130px;
    height: 130px;
    flex: 0 0 130px;
    filter: drop-shadow(0 18px 30px rgba(59, 130, 246, 0.35));
}

@media (max-width: 900px) {
    .welcome-layout {
        flex-direction: column-reverse;
        align-items: flex-start;
        gap: 1.5rem;
    }
    .isometric-cube-visual {
        width: 95px;
        height: 95px;
        flex: 0 0 95px;
    }
    .welcome-card {
        padding: 1.6rem 1.6rem;
    }
}

/* ==========================================================================
   6. SIDEBAR & BUTTON RESETS (DARK MATTE ENFORCED)
   ========================================================================== */

section[data-testid="stSidebar"] {
    background: rgba(9, 14, 28, 0.88) !important;
    background-color: rgba(9, 14, 28, 0.88) !important;
    backdrop-filter: blur(24px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(24px) saturate(180%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
    box-shadow: 8px 0 32px rgba(0, 0, 0, 0.45);
}

section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"],
section[data-testid="stSidebar"] > div {
    background: transparent !important;
    background-color: transparent !important;
    padding-top: 1.25rem;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #ffffff !important;
    font-size: 1.15rem;
    letter-spacing: -0.02em;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] li {
    color: #94a3b8 !important;
    font-size: 0.88rem;
    line-height: 1.6;
}

section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.08) !important;
    margin: 1.25rem 0 !important;
}

[data-testid="stSidebarCollapseButton"] button {
    background: transparent !important;
    color: #94a3b8 !important;
}

[data-testid="stSidebarCollapseButton"] svg {
    fill: #94a3b8 !important;
}

/* Sidebar action button: Subtle Matte Crimson Glass */
section[data-testid="stSidebar"] .stButton > button {
    background: linear-gradient(135deg, rgba(239, 68, 68, 0.16) 0%, rgba(185, 28, 28, 0.28) 100%) !important;
    color: #fca5a5 !important;
    border: 1px solid rgba(248, 113, 113, 0.3) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    min-height: 44px !important;
    backdrop-filter: blur(10px) !important;
    box-shadow: 0 4px 14px rgba(239, 68, 68, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
}

section[data-testid="stSidebar"] .stButton > button p,
section[data-testid="stSidebar"] .stButton > button span {
    color: #fca5a5 !important;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background: linear-gradient(135deg, rgba(239, 68, 68, 0.3) 0%, rgba(185, 28, 28, 0.45) 100%) !important;
    border-color: rgba(248, 113, 113, 0.6) !important;
    color: #ffffff !important;
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(239, 68, 68, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
}

section[data-testid="stSidebar"] .stButton > button:hover p,
section[data-testid="stSidebar"] .stButton > button:hover span {
    color: #ffffff !important;
}

/* Main action button: Blue specular glass */
.stButton > button {
    background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    border-top: 1px solid rgba(255, 255, 255, 0.3) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    min-height: 46px !important;
    backdrop-filter: blur(12px) !important;
    box-shadow: 
        0 8px 22px -4px rgba(37, 99, 235, 0.42),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.28) !important;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
}

.stButton > button p, .stButton > button span {
    color: #ffffff !important;
    font-weight: 600 !important;
}

.stButton > button:hover {
    background: linear-gradient(135deg, #1d4ed8 0%, #4338ca 100%) !important;
    border-color: rgba(255, 255, 255, 0.35) !important;
    transform: translateY(-2px);
    box-shadow: 
        0 12px 28px -4px rgba(37, 99, 235, 0.58),
        inset 0 1px 0 0 rgba(255, 255, 255, 0.35) !important;
}

.stButton > button:active {
    transform: translateY(1px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3) !important;
}

/* Disabled button state (CRITICAL: prevents grey/white default disabled button in Streamlit) */
.stButton > button:disabled,
button[disabled] {
    background: rgba(30, 41, 59, 0.35) !important;
    background-color: rgba(30, 41, 59, 0.35) !important;
    border-color: rgba(255, 255, 255, 0.06) !important;
    color: #64748b !important;
    box-shadow: none !important;
    transform: none !important;
    cursor: not-allowed !important;
}

.stButton > button:disabled p, 
.stButton > button:disabled span {
    color: #64748b !important;
}

/* ==========================================================================
   7. TYPOGRAPHY, ALERTS & FOOTER
   ========================================================================== */

.stApp p, .stApp label, .stApp li, .stApp span, .stApp div {
    color: inherit;
}

h1, h2, h3, h4 {
    color: var(--text-primary) !important;
    font-weight: 750;
    letter-spacing: -0.03em;
}

.stMarkdown p {
    color: #cbd5e1;
    line-height: 1.7;
}

.stCaption, [data-testid="stCaptionContainer"] {
    color: var(--text-secondary) !important;
    font-size: 0.85rem;
}

code {
    font-family: 'JetBrains Mono', monospace !important;
    background: rgba(30, 41, 59, 0.75) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 6px !important;
    padding: 0.15rem 0.45rem !important;
    font-size: 0.85em !important;
    color: #93c5fd !important;
}

[data-testid="stAlert"] {
    background: rgba(15, 23, 42, 0.85) !important;
    background-color: rgba(15, 23, 42, 0.85) !important;
    backdrop-filter: blur(14px) !important;
    -webkit-backdrop-filter: blur(14px) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 14px !important;
    color: #e2e8f0 !important;
}

div[data-testid="stSpinner"] > div {
    border-top-color: #38bdf8 !important;
}

hr {
    border-color: rgba(255, 255, 255, 0.08) !important;
}

footer {
    visibility: hidden;
}

</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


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