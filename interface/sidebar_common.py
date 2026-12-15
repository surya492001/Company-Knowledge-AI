"""Sidebar widget shared by every page (chatbot and KB Tools)."""

import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXTRACTED = ROOT / "data" / "extracted_documents.json"


def render_refresh_button():
    """Call inside `with st.sidebar:`."""
    st.markdown("### Knowledge base")
    if EXTRACTED.exists():
        st.caption("Last refreshed: " + datetime.fromtimestamp(
            EXTRACTED.stat().st_mtime).strftime("%d %b %Y, %H:%M"))
    st.caption("Run after changing files in Google Drive. Takes a few minutes.")
    if st.button("🔄 Refresh knowledge base", use_container_width=True, key="refresh_kb",
                 help="Re-ingest Drive data into Pinecone"):
        from ingest_all import run_ingestion
        with st.status("Refreshing knowledge base...", expanded=True) as status:
            try:
                run_ingestion(log=st.write)
                status.update(label="Knowledge base refreshed", state="complete")
            except Exception as error:
                status.update(label="Refresh failed", state="error")
                import traceback
                st.error(f"Refresh failed: {error}")
                st.code(traceback.format_exc(limit=-6), language="text")
