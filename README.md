# CareerPilot AI: Multi-Agent Placement Preparation Assistant

CareerPilot AI is a multi-agent preparation system designed to assist students and job seekers in matching their resumes to job descriptions, identifying skill gaps, conducting simulated mock interviews, and generating personalized study plans powered by Retrieval-Augmented Generation (RAG) using their own notes.

Built as a capstone project for Google's AI Agents Intensive Course (Agents for Business Track).

---

## 1. System Architecture

CareerPilot AI operates on a **Hub-and-Spoke** coordination pattern. A central coordinator agent handles incoming requests, detects intent, and routes calls to specialized agents. 

```mermaid
graph TD
    User([User]) <--> UI[Streamlit Frontend]
    UI <--> Coord[Coordinator Agent]
    
    %% RAG Pipeline & Storage
    UI -->|Upload PDFs| Parser[PDF Parser]
    Parser -->|Text Chunks| FAISS[FAISS Vector Store]
    
    %% Routing
    Coord <-->|Route Intent| ResumeAgent[Resume Agent]
    Coord <-->|Route Intent| InterviewAgent[Interview Agent]
    Coord <-->|Route Intent| LearningAgent[Learning Agent]

    %% Querying
    ResumeAgent -.->|Read Context| FAISS
    InterviewAgent -.->|Read Context| FAISS
    LearningAgent -.->|Query Notes RAG| FAISS
```

### Flow of Execution
1. **Parsing & Vectorizing**: When a user uploads a Study Note PDF, it is parsed by `pdf_parser.py`, divided into overlapping chunks, vectorized using `text-embedding-004`, and indexed inside a local FAISS index.
2. **Intent Classification**: The `CoordinatorAgent` parses messages and classifies the intent into `RESUME_REVIEW`, `ATS_ANALYSIS`, `INTERVIEW_PREP`, `STUDY_PLAN`, `SKILL_GAP`, or `GENERAL_CHAT`.
3. **Execution**: The coordinator instantiates and delegates to the appropriate specialized agent.
4. **Retrieval (RAG)**: When generating a Study Plan, the `LearningAgent` queries the FAISS index to find matching study guide fragments and injects them as reference context inside the LLM prompt.

---

## 2. Project Directory Structure

```
careerpilot-ai/
│
├── requirements.txt            # Python dependencies
├── .env.template               # Template for environment settings
├── config.py                   # System logs and configuration parameters
├── app.py                      # Streamlit UI dashboard and tabs
│
├── utils/                      # Helper modules
│   ├── pdf_parser.py           # PyPDF parser
│   ├── security.py             # Prompt injection filters and path bounds
│   └── vector_store.py         # FAISS Index Manager
│
└── agents/                     # LLM agent definitions
    ├── base_agent.py           # Base agent wrapper
    ├── coordinator_agent.py    # Intent routing and coordination
    ├── resume_agent.py         # ATS alignment and resume critiques
    ├── interview_agent.py      # Q&A cards and live interview modes
    └── learning_agent.py       # Gap analysis and RAG study planner
```

---

## 3. Technology Stack

* **Front-end**: Streamlit (Sleek custom CSS styling, dark theme, interactive cards)
* **LLM Engine**: Google Gemini API (`gemini-1.5-flash` for high performance, configurable to `gemini-1.5-pro`)
* **Vector Store**: FAISS (Facebook AI Similarity Search) via `faiss-cpu`
* **Embeddings**: Gemini `text-embedding-004`
* **PDF Processing**: `pypdf`
* **Configuration**: `python-dotenv`

---

## 4. Getting Started

### Prerequisites
* Python 3.10 or higher
* A Gemini API Key from [Google AI Studio](https://aistudio.google.com/)

### Installation
1. Clone the repository to your local workspace:
   ```bash
   git clone <repository_url> careerpilot-ai
   cd careerpilot-ai
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment settings:
   * Copy the template to `.env`:
     ```bash
     cp .env.template .env
     ```
   * Open the `.env` file and insert your Gemini API Key:
     ```env
     GEMINI_API_KEY=AIzaSy...
     ```

### Running Locally
Run the Streamlit application:
```bash
streamlit run app.py
```
The app will launch in your browser (typically at `http://localhost:8501`).

---

## 5. Security & Protection Controls

CareerPilot AI is equipped with built-in defenses for enterprise safety:
1. **API Key Protection**: API keys are isolated inside a git-ignored `.env` file. Streamlit also supports dynamic session-based API key input in the sidebar as a fallback, preventing hardcoding.
2. **Local File Inclusion (LFI) & Path Traversal Guards**: The file system validation checks path arguments to verify they resolve exclusively within the workspace's sandbox folder (`data/uploads`), blocking attempts to read sensitive files (e.g. `../../etc/passwd`).
3. **Prompt Injection Mitigation**: System messages isolate user content starting and ending tags (`[USER INPUT START]` / `[USER INPUT END]`). An input scanner in `utils/security.py` blocks well-known bypass phrases ("system override", "ignore previous instructions").

---

## 6. Design & Architecture Rationale

* **Future ADK / SDK Integration**: The `BaseAgent` class in `agents/base_agent.py` uses standard properties (`name`, `role`, `system_instruction`) and simple invocation wrappers (`run()`, `run_json()`). This matches common design schemas of major AI Orchestration frameworks (such as AutoGen, CrewAI, LangChain, or Google's upcoming ADK), making future upgrades seamless.
* **Separation of Concerns**: Vector database, path validation, PDF cleaning, and agent logic are stored in distinct modules. If you need to switch from FAISS to a cloud service (e.g. Pinecone or Google Vertex AI Vector Search), you only need to modify `vector_store.py`.
* **Stateful Streamlit Interfaces**: Streamlit session state stores conversation history, interactive interview sessions, and parsing buffers, guaranteeing the application operates smoothly without page-refresh data loss.
