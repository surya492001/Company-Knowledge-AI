#  Company Knowledge AI

**An AI-powered internal knowledge assistant built using Retrieval-Augmented Generation (RAG), extended with a LangChain agent and custom knowledge-base tools.**

Company Knowledge AI is an intelligent chatbot that helps employees retrieve information from internal company documents. It uses semantic search, hybrid retrieval, reranking, and Large Language Models (LLMs) to provide relevant, context-aware answers with supporting source citations. An agent layer adds custom tools for summarising, document generation, data analysis and data quality rating.

The project demonstrates how AI agents and RAG pipelines can be applied to enterprise knowledge management.

## 🚀 Key Features

- **Google Drive Integration:** Download company documents from Google Drive.
- **Multi-Format Document Processing:** Supports JSON, XML, and PDF files.
- **Document Ingestion:** Extract, clean, and process information from different document formats.
- **On-Demand Ingestion:** Re-run the full ingestion pipeline from the command line or the "Refresh knowledge base" button; stale vectors are removed from Pinecone.
- **Intelligent Chunking:** Split documents into meaningful chunks while preserving metadata.
- **Semantic Search:** Retrieve relevant information using vector embeddings.
- **Hybrid Retrieval:** Combine semantic search and keyword-based search.
- **Reranking:** Improve retrieval relevance using a Cross-Encoder model.
- **RAG-Based Answer Generation:** Generate answers using retrieved company information.
- **Source Citations:** Display supporting document references with answers.
- **Structured Data Querying:** Calculate expense totals directly from structured records instead of relying on approximate LLM calculations.
- **Hallucination Control:** Instruct the model to answer only from available company documents and indicate when information is missing.
- **LangChain Agent with Custom Tools:** The LLM chooses between four custom tools: Knowledge Base Summarizer, Template-Based Document Generator, Data Analysis Tool and Data Quality Rating Tool.
- **Interactive Chat Interface:** Multipage Streamlit app with the chatbot, a KB Tools page (Summarizer, Document Generator, Data Analysis, Quality Rating and Agent Chat tabs), a "Refresh knowledge base" sidebar button on every page, and a shared dark theme.

## 🏗️ Architecture

```text
                  Google Drive
                       |
                       v
                Document Ingestion
                       |
                       v
              Document Processing
              (JSON, XML, PDF)
                       |
                       v
                Text Chunking
                       |
                       v
              Embedding Generation
                       |
                       v
                 Pinecone DB
                       |
                       v
User Question ---> Streamlit UI
                       |
                       v
                 Retrieval
                       |
              Hybrid Search + RRF
                       |
                       v
                   Reranking
                       |
                       v
                 Context Builder
                       |
                       v
                 OpenRouter LLM
                       |
                       v
              Answer + Citations
```

**Structured query path:** Expense-total questions are routed to a separate Python module that reads the complete expense dataset and calculates totals deterministically.

**Agent and tools path:**

```text
                 Streamlit UI
          (KB Tools page / Agent Chat)
                       |
                       v
                  Agent (agent.py)
             LLM chooses a tool
                  |          |
                  v          v
        KB tools          Analysis tools
     (summarizer,         (data analysis,
      doc generator)       quality rating)
                  |          |
                  v          v
        Local extracted data + Pinecone
        retrieval (hybrid retriever)
```

## 🤖 Agent and Custom Tools

The RAG chatbot is extended into a LangChain agent (`agent.py`, built with `create_agent`). It uses `ChatOpenAI` pointed at OpenRouter. The model is read from `OPENROUTER_AGENT_MODEL`, falling back to `OPENROUTER_MODEL`, then `openrouter/free`. The model must support tool calling.

| Tool | Name and signature | File | What it does |
|---|---|---|---|
| Knowledge Base Summarizer | `summarize_knowledge_base(topic, file_name, max_words)` | `tools/kb_tools.py` | Summarises one file (read from local extracted data) or a topic (retrieved through the hybrid retriever), with numbered `[n]` citations and a Sources list. |
| Template-Based Document Generator | `generate_document(template, topic)` | `tools/kb_tools.py` | Fills a template (built-in: `employee_profile`, `department_brief`, `policy_summary`) from retrieved records. Copies values exactly, cites every filled field and writes "Not found in knowledge base" when a field is missing. |
| Data Analysis Tool | `analyze_knowledge_base_data(criteria, file_name, deep)` | `tools/analysis_tools.py` | Finds data problems and reports findings with severity (High or Medium), file, record and reason. |
| Data Quality Rating Tool | `rate_document_quality(file_name)` | `tools/analysis_tools.py` | Rates a file from 1 to 10. |

**Summarizer and Document Generator:** both follow strict-RAG rules, show amounts in INR with the rupee symbol and Indian digit grouping, and retry with a larger token budget because free reasoning models can return empty output.

**Data Analysis Tool checks:**
- Rule checks: missing or empty fields, invalid salary/amount/year/email, duplicate IDs, near-duplicate records, numeric outliers by IQR.
- Cross-file checks: department not in `departments.xml`, `manager_id` with no employee, manager name mismatch, email domain outlier, duplicate emails.
- Optional plain-English `criteria` check, judged by the LLM (for example, "Annual leave must be at least 25 days").
- Optional contradiction check (`deep=True`): compares text passages across files with the free NLI model `cross-encoder/nli-deberta-v3-base` (about 700 MB, downloaded on first use) and lets the LLM confirm flagged pairs.

**Data Quality Rating Tool scoring:** rating = `round(1 + 9 x weighted score)`.

| Dimension | Weight |
|---|---|
| Completeness | 0.25 |
| Validity | 0.20 |
| Consistency | 0.20 |
| Clarity | 0.15 |
| Uniqueness | 0.10 |
| Timeliness | 0.10 |

- Dimensions that do not apply are skipped and their weights are shared.
- JSON and XML files are scored by code only. PDFs use an LLM rubric for completeness and clarity plus code checks.
- A file with any High finding is capped at 6; a file with no readable text is capped at 2.
- Timeliness is currently skipped because the last-modified date is not stored.

**Code vs LLM:** code does the checks and scoring. The LLM is used only for the criteria check, PDF rating, contradiction confirmation, and summaries/documents.

## 🔄 On-Demand Ingestion

`ingest_all.py` exposes `run_ingestion()`, which runs `document_loader` -> `chunking` -> `vector_store` and then removes stale vectors from Pinecone. Run it with:

```bash
python ingest_all.py
```

or click **Refresh knowledge base** in the sidebar of any Streamlit page.

> **Note:** Google OAuth apps in Testing mode expire refresh tokens after 7 days. When that happens, the loader asks you to sign in again. Publishing the OAuth app avoids this.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit (multipage, dark theme) |
| LLM API | OpenRouter |
| Agent Framework | LangChain (`langchain`, `langchain-openai`, `langchain-core`) |
| Embedding Model | Sentence Transformers - all-MiniLM-L6-v2 |
| Reranking Model | Cross-Encoder - ms-marco-MiniLM-L-6-v2 |
| Contradiction Check (optional) | NLI Cross-Encoder - nli-deberta-v3-base |
| Vector Database | Pinecone |
| Document Processing | PyMuPDF, JSON, XML |
| RAG Framework | Custom retrieval and generation pipeline |
| Version Control | Git and GitHub |

## 📂 Project Structure

```text
company-knowledge-ai/
│
├── answering/
│   └── answer_generator.py
│
├── ingestion/
│   ├── drive_loader.py
│   └── document_loader.py
│
├── processing/
│   └── chunking.py
│
├── retrieval/
│   ├── vector_store.py
│   ├── retriever.py
│   ├── advanced_retriever.py
│   └── structured_query.py
│
├── tools/
│   ├── __init__.py
│   ├── kb_tools.py
│   └── analysis_tools.py
│
├── interface/
│   ├── app.py
│   ├── theme.py
│   ├── sidebar_common.py
│   └── pages/
│       └── 1_KB_Tools.py
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   ├── downloads/
│   ├── extracted_documents.json
│   ├── ingestion_report.json
│   └── chunks.json
│
├── credentials/
│
├── agent.py
├── ingest_all.py
├── test_kb_tools.py
├── test_analysis_tools.py
├── test_chunking.py
├── test_structured_query.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/company-knowledge-ai.git

cd company-knowledge-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**macOS / Linux**
```bash
source venv/bin/activate
```

**Windows**
```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Requirements now also include `openai`, `langchain`, `langchain-openai` and `langchain-core`.

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=company-knowledge-ai-v3

OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openrouter/free

# Optional: model for the agent (must support tool calling).
# Falls back to OPENROUTER_MODEL, then openrouter/free.
OPENROUTER_AGENT_MODEL=your_tool_calling_model

MIN_RERANK_SCORE=-4.0
```

Use your own API credentials. Never commit the `.env` file to GitHub.

### 5. Configure Google Drive

Create Google OAuth credentials through Google Cloud Console, enable the Google Drive API, and place your OAuth client credentials in the `credentials/` directory.

### 6. Run the application

```bash
python -m streamlit run interface/app.py
```

The application will open in your browser. The **KB Tools** page appears in the sidebar.

## 🧪 Testing

Run the offline unit tests (22 tests, no API keys needed):

```bash
python -m unittest test_kb_tools test_analysis_tools
```

Command-line usage of the tools:

```bash
python -m tools.kb_tools
python -m tools.analysis_tools analyze ["criteria" [file]] [--deep]
python -m tools.analysis_tools rate <file_name>
```

## 💬 Example Questions

Try asking:

- Who manages the IT department?
- What is Rahul Nair's employee ID?
- Who manages the Finance department?
- What is the total IT department expenditure?
- How much was spent on IT hardware?
- How many annual leave days are available?
- How many sick leave days are available?
- What is the maternity leave policy?

Tool examples (KB Tools page or Agent Chat):

- Summarize the IT department expenses
- Generate an employee profile for Priya Sharma
- Check the company data for errors and inconsistencies
- Rate the quality of expenses.json
- Criteria check: "Annual leave must be at least 25 days"

The chatbot uses company documents to answer questions and provides supporting source references.

## ⚠️ Known Limitations

- Free OpenRouter models sometimes call extra tools or add stray tags.
- The timeliness score is skipped because the last-modified date is not stored.
- The contradiction check needs the one-time NLI model download (about 700 MB).
- The 5 planned ready-made tools are not yet part of the project.

## 🔒 Security Considerations

- API keys and credentials should be stored in environment variables or local credential files.
- Sensitive credentials must not be committed to GitHub.
- Use synthetic or appropriately anonymized data when demonstrating the project publicly.

## 🎯 Project Objective

The objective of Company Knowledge AI is to demonstrate how Retrieval-Augmented Generation can improve enterprise knowledge discovery by connecting structured and unstructured company data with intelligent retrieval and grounded answer generation.

## 👨‍💻 Author

**Suryanarayan Satheesh Pillai**

MBA in Business Analytics | Full Stack Developer | AI Engineering Enthusiast


---

⭐ If you find this project interesting, feel free to explore the repository and share your feedback.
