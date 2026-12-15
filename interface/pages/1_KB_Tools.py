import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import re

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # interface/
from sidebar_common import render_refresh_button
from theme import apply_theme

from tools.analysis_tools import analyze, rate
from tools.kb_tools import EXTRACTED_PATH, TEMPLATES, build_document, summarize

st.set_page_config(page_title="Knowledge Base Tools", page_icon="🛠️",
                   layout="wide", initial_sidebar_state="expanded")
apply_theme()

st.title("Knowledge Base Tools")
st.caption("Summarize, generate documents, analyze data quality and chat with the agent.")

with st.sidebar:
    render_refresh_button()

tab_sum, tab_doc, tab_ana, tab_rate, tab_chat = st.tabs(
    ["Summarizer", "Document Generator", "Data Analysis",
     "Quality Rating", "Agent Chat"]
)


# Each tab is a fragment: clicking a button in one tab reruns only that tab,
# so the other tabs never turn grey and their results are kept.
files = sorted({
    d["metadata"]["file_name"]
    for d in json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
    if d.get("metadata", {}).get("file_name")
})


# ---------------------------------------------------------- Summarizer
@st.fragment
def render_sum():
    mode = st.radio("Summarize by", ["File", "Topic"], horizontal=True)
    file_name = st.selectbox("File", files) if mode == "File" else ""
    topic = st.text_input("Topic", key="sum_topic") if mode == "Topic" else ""
    words = st.slider("Max words", 50, 300, 150)
    if st.button("Summarize"):
        with st.spinner("Summarizing..."):
            try:
                st.markdown(summarize(topic=topic, file_name=file_name,
                                      max_words=words))
            except Exception as error:
                st.error(f"Summarizer failed: {error}")


# ------------------------------------------------- Document generator
@st.fragment
def render_doc():
    choice = st.selectbox("Template", [*TEMPLATES, "custom"])
    if choice == "custom":
        template = st.text_area("Custom template", "# Title\n- Field:\n- Field:\n")
    else:
        template = choice
        st.code(TEMPLATES[choice], language="markdown")
    doc_topic = st.text_input("Document topic", key="doc_topic",
                              placeholder="e.g. IT department")
    if st.button("Generate document"):
        with st.spinner("Generating..."):
            try:
                st.markdown(build_document(template, doc_topic))
            except Exception as error:
                st.error(f"Generation failed: {error}")


# -------------------------------------------------------- Data analysis
@st.fragment
def render_ana():
    st.caption("Finds duplicate IDs, missing or invalid values and mismatches "
               "between files. Add criteria for an extra check.")
    scope = st.selectbox("Check", ["All files", *files], key="ana_file")
    criteria = st.text_area("Criteria (optional)", key="ana_criteria",
                            placeholder="e.g. Every manager must earn more than "
                                        "the employees in their department")
    deep = st.checkbox("Also check for contradicting text (slow, uses an NLI model)")
    if st.button("Run analysis"):
        with st.spinner("Analyzing..."):
            try:
                st.markdown(analyze(criteria, "" if scope == "All files" else scope, deep))
            except Exception as error:
                st.error(f"Analysis failed: {error}")


# ------------------------------------------------------- Quality rating
@st.fragment
def render_rate():
    rate_file = st.selectbox("File to rate", files, key="rate_file")
    if st.button("Rate quality"):
        with st.spinner("Rating..."):
            try:
                st.markdown(rate(rate_file))
            except Exception as error:
                st.error(f"Rating failed: {error}")


# ---------------------------------------------------------- Agent chat
@st.cache_resource(show_spinner="Starting agent...")
def load_agent():
    from agent import agent  # builds the OpenRouter-backed agent once
    return agent


@st.fragment
def render_chat():
    st.caption("The agent picks the right tool itself. Needs a free "
               "OpenRouter model that supports tool calling "
               "(OPENROUTER_AGENT_MODEL in .env).")
    history = st.session_state.setdefault("kb_chat", [])
    for role, text in history:
        with st.chat_message(role):
            st.markdown(text)

    # Inside a tab, st.chat_input renders inline instead of pinned.
    prompt = st.chat_input("Ask the knowledge-base agent...")
    if prompt:
        history.append(("user", prompt))
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    result = load_agent().invoke(
                        {"messages": [(r, t) for r, t in history]},
                        config={"recursion_limit": 8},
                    )
                    reply = result["messages"][-1].content
                    reply = re.sub(r"</?\w*(?:answer|think|response)\w*>", "", str(reply)).strip()
                    used = [m.name for m in result["messages"]
                            if getattr(m, "type", "") == "tool"]
                    counts = {n: used.count(n) for n in dict.fromkeys(used)}
                    trace = ", ".join(f"{n} x{c}" if c > 1 else n
                                      for n, c in counts.items())
                    reply += f"\n\n*Tools used: {trace or 'none'}*"
                except Exception as error:
                    reply = f"Agent error: {error}"
            st.markdown(reply)
        history.append(("assistant", reply))


# ------------------------------------------------------------- Layout
with tab_sum:
    render_sum()
with tab_doc:
    render_doc()
with tab_ana:
    render_ana()
with tab_rate:
    render_rate()
with tab_chat:
    render_chat()
