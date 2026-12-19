"""LangChain agent (OpenRouter LLM) wired with the knowledge-base tools.

Add the 5 off-the-shelf tools to TOOLS later, e.g.
    from langchain_community.tools import DuckDuckGoSearchRun
"""

import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from tools.analysis_tools import ANALYSIS_TOOLS
from tools.fact_tools import FACT_TOOLS
from tools.kb_tools import KB_TOOLS
from tools.viz_tools import VIZ_TOOLS

load_dotenv()

TOOLS = [*FACT_TOOLS, *KB_TOOLS, *ANALYSIS_TOOLS, *VIZ_TOOLS]

# The agent needs a model that supports tool calling. 'openrouter/free' may
# route to one that doesn't; if tools are never called, set
# OPENROUTER_AGENT_MODEL in .env to a free model that lists "tools" support.
model = ChatOpenAI(
    model=os.getenv("OPENROUTER_AGENT_MODEL",
                    os.getenv("OPENROUTER_MODEL", "openrouter/free")),
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0,
    max_tokens=1500,
)

agent = create_agent(
    model=model,
    tools=TOOLS,
    system_prompt=(
        "You are a company knowledge assistant. For a factual question "
        "(amounts, salaries, people, managers, projects, leave days) call "
        "lookup_company_fact first. Use summarize_knowledge_base "
        "for summaries/briefs, generate_document for filling templates, "
        "analyze_knowledge_base_data to find inconsistencies or errors, "
        "rate_document_quality to rate a file from 1 to 10, and "
        "visualize_knowledge_base_data to show, chart or compare expenses, "
        "salaries or projects (e.g. 'show IT expenses'); the app draws the "
        "chart itself, so never draw one in text. "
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
