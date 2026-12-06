# 🤖 Company Knowledge AI

**An AI-powered internal knowledge assistant built using Retrieval-Augmented Generation (RAG).**

Company Knowledge AI is an intelligent chatbot that helps employees retrieve information from internal company documents. It uses semantic search, hybrid retrieval, reranking, and Large Language Models (LLMs) to provide relevant, context-aware answers with supporting source citations.

The project demonstrates how AI agents and RAG pipelines can be applied to enterprise knowledge management.

## 🚀 Key Features

- **Google Drive Integration:** Download company documents from Google Drive.
- **Multi-Format Document Processing:** Supports JSON, XML, and PDF files.
- **Document Ingestion:** Extract, clean, and process information from different document formats.
- **Intelligent Chunking:** Split documents into meaningful chunks while preserving metadata.
- **Semantic Search:** Retrieve relevant information using vector embeddings.
- **Hybrid Retrieval:** Combine semantic search and keyword-based search.
- **Reranking:** Improve retrieval relevance using a Cross-Encoder model.
- **RAG-Based Answer Generation:** Generate answers using retrieved company information.
- **Source Citations:** Display supporting document references with answers.
- **Structured Data Querying:** Calculate expense totals directly from structured records instead of relying on approximate LLM calculations.
- **Hallucination Control:** Instruct the model to answer only from available company documents and indicate when information is missing.
- **Interactive Chat Interface:** Streamlit-based interface for querying company information.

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

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| LLM API | OpenRouter |
| Embedding Model | Sentence Transformers - all-MiniLM-L6-v2 |
| Reranking Model | Cross-Encoder - ms-marco-MiniLM-L-6-v2 |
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
├── interface/
│   └── app.py
│
├── data/
│   ├── downloads/
│   ├── extracted_documents.json
│   ├── ingestion_report.json
│   └── chunks.json
│
├── credentials/
│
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

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=company-knowledge-ai-v3

OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openrouter/free

MIN_RERANK_SCORE=-4.0
```

Use your own API credentials. Never commit the `.env` file to GitHub.

### 5. Configure Google Drive

Create Google OAuth credentials through Google Cloud Console, enable the Google Drive API, and place your OAuth client credentials in the `credentials/` directory.

### 6. Run the application

```bash
python -m streamlit run interface/app.py
```

The application will open in your browser.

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

The chatbot uses company documents to answer questions and provides supporting source references.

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
