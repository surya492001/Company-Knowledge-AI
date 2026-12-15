"""LangChain agent (OpenRouter LLM) wired with the knowledge-base tools.

Add the 5 off-the-shelf tools to TOOLS later, e.g.
    from langchain_community.tools import DuckDuckGoSearchRun
"""

import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from tools.analysis_tools import ANALYSIS_TOOLS
from tools.kb_tools import KB_TOOLS

load_dotenv()

TOOLS = [*KB_TOOLS, *ANALYSIS_TOOLS]

# The agent needs a model that supports tool calling. 'openrouter/free' may
# route to one that doesn't; if tools are never called, set
# OPENROUTER_AGENT_MODEL in .env to a free model that lists "tools" support.
model = ChatOpenAI(
    model=os.getenv("OPENROUTER_AGENT_MODEL",
                    os.getenv("OPENROUTER_MODEL", "openrouter/free")),
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.1,
    max_tokens=1500,
)

agent = create_agent(
    model=model,
    tools=TOOLS,
    system_prompt=(
        "You are a company knowledge assistant. Use summarize_knowledge_base "
        "for summaries/briefs, generate_document for filling templates, "
        "analyze_knowledge_base_data to find inconsistencies or errors, and "
        "rate_document_quality to rate a file from 1 to 10. "
        "Pass the tool output to the user as-is, keeping its Sources list. "
        "Never add facts the tools did not return. Call each tool at most once "
        "per question, then answer from its result."
    ),
)

if __name__ == "__main__":
    while True:
        question = input("\nAsk (or 'exit'): ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if question:
            result = agent.invoke({"messages": [("user", question)]})
            print("\n" + result["messages"][-1].content)
