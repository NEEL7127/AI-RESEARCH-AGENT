# AI Research Agent with PDF Generation

AI-powered research assistant. Refines queries, searches web (Tavily), synthesizes data (Groq/Llama 3.3), and generates structured PDF reports.

## Features
- **Query Refinement:** Optimizes user input for better search.
- **Web Search:** Fetches latest data via Tavily API.
- **LLM Synthesis:** Structured JSON output using Llama 3.3 on Groq.
- **PDF Export:** Generates exam-ready PDF documents with sources.

## Tech Stack
- **Backend:** Python, Groq (Llama 3.3), Tavily API
- **PDF Generation:** ReportLab
- **Environment:** python-dotenv

## Setup

1. **Clone repository:**
   ```bash
   git clone https://github.com/NEEL7127/AI-RESEARCH-AGENT.git
   cd AI-RESEARCH-AGENT
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   Create `.env` file:
   ```env
   GROQ_API_KEY=your_groq_key
   TAVILY_API_KEY=your_tavily_key
   ```

## Usage

### CLI Mode
Run `main.py` and enter your research topic:
```bash
python main.py
```

### Web Mode (Backend)
Run `backend/app.py` for FastAPI server:
```bash
python backend/app.py
```

## Structure
- `main.py`: CLI entry point.
- `agent.py`: Core logic pipeline.
- `tools/`: Tavily search and PDF generation logic.
- `backend/`: FastAPI implementation.
- `frontend/`: Static HTML interface.
