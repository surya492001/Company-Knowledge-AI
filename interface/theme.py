"""Shared dark theme. Call apply_theme() right after st.set_page_config on every page."""

import streamlit as st

BASE_CSS = """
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
    --text-muted: #9fb0c7;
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
    color: #9fb0c7 !important;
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
    color: #9fb0c7 !important;
    box-shadow: none !important;
    transform: none !important;
    cursor: not-allowed !important;
}

.stButton > button:disabled p, 
.stButton > button:disabled span {
    color: #9fb0c7 !important;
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

FIX_CSS = """<style>
/* ===== Readability and consistency fixes (shared by every page) ===== */
:root { --text-muted: #9fb0c7; --text-secondary: #b6c3d6; }

h1, h2, h3, h4, h5, h6 { color: #ffffff !important; letter-spacing: -0.01em; }
h1 { font-weight: 800 !important; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { color: #e2e8f0; line-height: 1.65; }
[data-testid="stMarkdownContainer"] strong { color: #ffffff; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, small {
    color: #aab8cc !important; opacity: 1 !important; }
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, label, label p {
    color: #e2e8f0 !important; opacity: 1 !important; font-weight: 500; }
::placeholder { color: #8fa0b8 !important; opacity: 1 !important; }

/* Sidebar page names start with a capital letter */
[data-testid^="stSidebarNav"] span, [data-testid="stSidebarNav"] a span {
    text-transform: capitalize; color: #e2e8f0 !important; font-weight: 600; }
[data-testid^="stSidebarNav"] a[aria-current="page"] span { color: #ffffff !important; }

/* Tabs */
[data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid rgba(255,255,255,0.12); }
[data-baseweb="tab"] { padding: 10px 16px !important; background: transparent !important; }
[data-baseweb="tab"] p { color: #b6c3d6 !important; font-weight: 600 !important; font-size: 0.95rem !important; }
[data-baseweb="tab"]:hover p { color: #ffffff !important; }
[data-baseweb="tab"][aria-selected="true"] p { color: #ffffff !important; }
[data-baseweb="tab-highlight"] { background: #3b82f6 !important; height: 3px !important; }
[data-baseweb="tab-border"] { background: transparent !important; }

/* Inputs, text areas, dropdowns */
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    background: #0d1527 !important; border: 1px solid rgba(255,255,255,0.2) !important;
    border-radius: 10px !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within,
[data-baseweb="select"] > div:focus-within { border-color: #3b82f6 !important; }
textarea, input, [data-baseweb="select"] div { color: #f8fafc !important; -webkit-text-fill-color: #f8fafc; }
[data-baseweb="popover"] ul, [data-baseweb="menu"] { background: #0d1527 !important; }
[data-baseweb="popover"] li, [data-baseweb="menu"] li { color: #f1f5f9 !important; background: #0d1527 !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="menu"] li:hover,
[data-baseweb="menu"] li[aria-selected="true"] { background: #15223c !important; }
[data-baseweb="checkbox"] span, [data-testid="stCheckbox"] p { color: #e2e8f0 !important; }

/* Tables in tool results (rating, analysis) */
[data-testid="stMarkdownContainer"] table { border-collapse: collapse; width: 100%; margin: 0.6rem 0 1rem; }
[data-testid="stMarkdownContainer"] th {
    background: #15223c; color: #ffffff !important; text-align: left; }
[data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {
    border: 1px solid rgba(255,255,255,0.14); padding: 9px 14px; color: #e2e8f0; }
[data-testid="stMarkdownContainer"] tr:nth-child(even) td { background: rgba(255,255,255,0.03); }
[data-testid="stMarkdownContainer"] code { color: #93c5fd; background: rgba(59,130,246,0.14); }

/* Status, alerts, code blocks */
[data-testid="stStatusWidget"] p, [data-testid="stExpander"] summary p { color: #e2e8f0 !important; }
[data-testid="stAlert"] p { color: #f8fafc !important; }
pre, [data-testid="stCode"] { background: #0a1224 !important; }
pre code { color: #e2e8f0 !important; }

/* Refresh button: primary blue instead of the red clear-chat style */
[data-testid="stSidebar"] div.st-key-refresh_kb .stButton > button, [data-testid="stSidebar"] .st-key-refresh_kb button,
.st-key-refresh_kb button { background: linear-gradient(135deg, #2563eb, #4f46e5) !important;
    border: 1px solid rgba(255,255,255,0.25) !important; color: #ffffff !important;
    box-shadow: 0 6px 18px rgba(59,130,246,0.30) !important; }
[data-testid="stSidebar"] .st-key-refresh_kb button:hover { filter: brightness(1.12); }
section[data-testid="stSidebar"] .st-key-refresh_kb .stButton > button p,
section[data-testid="stSidebar"] .st-key-refresh_kb .stButton > button span,
section[data-testid="stSidebar"] .st-key-refresh_kb .stButton > button { color: #ffffff !important; }
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span,
[data-testid="stSidebar"] [data-testid^="stSidebarNav"] span { color: #dbe4f0 !important; }

</style>"""


def apply_theme():
    st.markdown(BASE_CSS, unsafe_allow_html=True)
    st.markdown(FIX_CSS, unsafe_allow_html=True)
