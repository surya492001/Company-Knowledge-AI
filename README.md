#  Company Knowledge AI

**An AI-powered internal knowledge assistant built using Retrieval-Augmented Generation (RAG), extended with a LangChain agent and custom knowledge-base tools.**

Company Knowledge AI is an intelligent chatbot that helps employees retrieve information from internal company documents. It uses semantic search, hybrid retrieval, reranking, and Large Language Models (LLMs) to provide relevant, context-aware answers with supporting source citations. An agent layer adds custom tools for summarising, document generation, data analysis, data quality rating and data visualization.

The project demonstrates how AI agents and RAG pipelines can be applied to enterprise knowledge management.

## 📸 Screenshots

<!-- Save your screenshots in docs/images/ with exactly these file names and they will appear here. -->
> Put the image files in `docs/images/`, using the file names below.

### Chatbot

![Chatbot page](docs/images/chatbot.png)

### KB Tools

![KB Tools page](docs/images/kb_tools.png)

### Data Visualization

![Data Visualization tab](docs/images/data_visualization.png)

## 🚀 Key Features

- **Google Drive Integration:** Download company documents from Google Drive.
- **Multi-Format Document Processing:** Supports JSON, XML, and PDF files.
- **Document Ingestion:** Extract, clean, and process information from different document formats.
- **On-Demand Ingestion:** Re-run the full ingestion pipeline from the command line or the "Refresh knowledge base" button; stale vectors are removed from Pinecone. A file that fails keeps its old data, and the failure is reported.
- **Intelligent Chunking:** Split documents into meaningful chunks while preserving metadata.
- **Semantic Search:** Retrieve relevant information using vector embeddings.
- **Hybrid Retrieval:** Combine semantic search and keyword-based search.
- **Reranking:** Improve retrieval relevance using a Cross-Encoder model.
- **RAG-Based Answer Generation:** Generate answers using retrieved company information.
- **Source Citations:** Display supporting document references with answers.
- **Structured Data Querying:** Answer factual questions (expenses, salaries, employees, managers, projects, leave days) directly from the records instead of relying on approximate LLM answers.
- **Hallucination Control:** Instruct the model to answer only from available company documents and indicate when information is missing.
- **LangChain Agent with Custom Tools:** The LLM chooses between six custom tools: Company Fact Lookup, Knowledge Base Summarizer, Template-Based Document Generator, Data Analysis Tool, Data Quality Rating Tool and Data Visualization Tool.
- **Interactive Chat Interface:** Multipage Streamlit app with the chatbot, a KB Tools page (Summarizer, Document Generator, Data Analysis, Quality Rating, Data Visualization and Agent Chat tabs), a "Refresh knowledge base" sidebar button on every page, and a shared dark theme.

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

User Question ---> Streamlit UI
                       |
                       v
          Exact lookup understands it?
             |                   |
            yes                  no
             |                   |
             v                   v
      Answer built in      Hybrid Search + RRF
      code from the              |
      extracted records          v
      + citations            Reranking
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

**Data sources:** Google Drive is the source of truth. A refresh writes the same content to two places:

| Store | Used for |
|---|---|
| `data/extracted_documents.json` | Exact answers, charts, data analysis, quality rating, file summaries |
| Pinecone | Search for other chatbot questions, topic summaries and generated documents |

**Structured query path:** `retrieval/structured_query.py` answers factual questions in code, so the same question always gets the same answer. It answers only when it recognises every word of the question; everything else goes through RAG. The chatbot, the agent tools and the charts all read `data/extracted_documents.json`, which a refresh rebuilds from Google Drive. The sample files in `data/` are used only if that file is missing.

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
      doc generator)       quality rating,
                           fact lookup,
                           visualization)
                  |          |
                  v          v
        Local extracted data + Pinecone
        retrieval (hybrid retriever)
```

## 🧰 KB Tools Page

| Tab | What it does |
|---|---|
| Summarizer | Short cited summary of a file or topic |
| Document Generator | Fills a built-in or custom template from company data |
| Data Analysis | Finds duplicates, missing or invalid values and mismatches between files |
| Quality Rating | Scores a file from 1 to 10 |
| Data Visualization | Bar charts chosen from a menu or a typed request; needs no LLM |
| Agent Chat | Chat with the agent, which picks the right tool and shows charts in the answer |

## 🤖 Agent and Custom Tools

The RAG chatbot is extended into a LangChain agent (`agent.py`, built with `create_agent`). It uses `ChatOpenAI` pointed at OpenRouter. The model is read from `OPENROUTER_AGENT_MODEL`, falling back to `OPENROUTER_MODEL`, then `openrouter/free`. The model must support tool calling.

| Tool | Name and signature | File | What it does |
|---|---|---|---|
| Company Fact Lookup | `lookup_company_fact(question)` | `tools/fact_tools.py` | Exact answers for factual questions, using the same lookup as the chatbot. |
| Knowledge Base Summarizer | `summarize_knowledge_base(topic, file_name, max_words)` | `tools/kb_tools.py` | Summarises one file (read from local extracted data) or a topic (retrieved through the hybrid retriever), with numbered `[n]` citations and a Sources list. |
| Template-Based Document Generator | `generate_document(template, topic)` | `tools/kb_tools.py` | Fills a template (built-in: `employee_profile`, `department_brief`, `policy_summary`) from retrieved records. Copies values exactly, cites every filled field and writes "Not found in knowledge base" when a field is missing. |
| Data Analysis Tool | `analyze_knowledge_base_data(criteria, file_name, deep)` | `tools/analysis_tools.py` | Finds data problems and reports findings with severity (High or Medium), file, record and reason. |
| Data Quality Rating Tool | `rate_document_quality(file_name)` | `tools/analysis_tools.py` | Rates a file from 1 to 10. |
| Data Visualization Tool | `visualize_knowledge_base_data(request)` | `tools/viz_tools.py` | Draws a bar chart for a plain request such as "show IT expenses": expenses by department or category, salaries by employee, average salary by department, projects by status or budget. Values are calculated in code from `data/extracted_documents.json`. |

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

If a file fails to download or extract, its previous data and vectors are kept, and the refresh names the file instead of reporting "up to date". Vectors are removed only for content that is really gone from Drive. If Drive returns no files at all, nothing is changed.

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
│   ├── records.py
│   └── structured_query.py
│
├── tools/
│   ├── __init__.py
│   ├── kb_tools.py
│   ├── analysis_tools.py
│   ├── fact_tools.py
│   └── viz_tools.py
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
├── docs/
│   └── images/            # README screenshots
│
├── credentials/           # not in git
│
├── agent.py
├── ingest_all.py
├── test_kb_tools.py
├── test_analysis_tools.py
├── test_viz_tools.py
├── test_chunking.py
├── test_structured_query.py
├── test_refresh.py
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

Create Google OAuth credentials through Google Cloud Console, enable the Google Drive API, and save your OAuth client file as `credentials/client_secret.json`. Set `FOLDER_ID` in `ingestion/document_loader.py` to your Drive folder.

Then load the data once. The first run opens a browser for Google sign-in:

```bash
python ingest_all.py
```

### 6. Run the application

```bash
streamlit run interface/app.py
```

The application will open in your browser. The **KB Tools** page appears in the sidebar.

## 🧪 Testing

Run the offline unit tests (44 tests, no API keys needed):

```bash
python -m unittest test_kb_tools test_analysis_tools test_viz_tools test_structured_query test_refresh
```

Command-line usage of the tools:

```bash
python -m tools.kb_tools
python -m tools.analysis_tools analyze ["criteria" [file]] [--deep]
python -m tools.analysis_tools rate <file_name>
python -m tools.viz_tools "show IT expenses"
```

## 💬 Example Questions

Try asking:

- Who manages the IT department?
- What is the annual IT expenditure?
- What is the status of PRJ003?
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
- Show IT expenses (draws a chart)
- Criteria check: "Annual leave must be at least 25 days"

The chatbot uses company documents to answer questions and provides supporting source references.

## ⚠️ Known Limitations

- `openrouter/free` picks a different model per request, so the wording of RAG, summary and document answers can vary. Set `OPENROUTER_MODEL` to one specific model for steadier results.
- LLM-written text can still contain mistakes. Check important figures in summaries and generated documents.
- Free OpenRouter models have a per-minute rate limit.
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



---

⭐ If you find this project interesting, feel free to explore the repository and share your feedback.
