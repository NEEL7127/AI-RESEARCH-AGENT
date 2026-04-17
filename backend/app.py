import sys
import os

# So backend/ can import from project root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uuid

from agent import run_agent

app = FastAPI(title="Research Agent API")

# Allow frontend to call the backend (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store: { job_id: { status, step, pdf_path, error } }
jobs: dict = {}


class QueryRequest(BaseModel):
    query: str


def run_job(job_id: str, query: str):
    """
    Background task that runs the full agent pipeline.
    Updates jobs[job_id] at each step so frontend can poll.
    """
    try:
        # Safe filename from query
        safe_name = query[:40].replace(" ", "_").replace("/", "-")
        output_path = f"outputs/{job_id}_{safe_name}.pdf"
        os.makedirs("outputs", exist_ok=True)

        jobs[job_id]["step"] = "refining_query"
        jobs[job_id]["status"] = "running"

        # We'll monkey-patch the agent's print to update steps
        # Instead, just call run_agent with step callbacks
        run_agent_with_hooks(query, output_path, job_id)

        jobs[job_id]["status"] = "done"
        jobs[job_id]["step"] = "complete"
        jobs[job_id]["pdf_path"] = output_path

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = str(e)


def run_agent_with_hooks(query: str, output_path: str, job_id: str):
    """
    Runs the agent pipeline step by step, updating job status.
    This is the same logic as agent.py but with step hooks.
    """
    import json
    from groq import Groq
    from tools.tavily_tool import search_web
    from tools.pdf_tool import generate_pdf
    from dotenv import load_dotenv

    load_dotenv()
    llm = Groq(api_key=os.getenv("GROQ_API_KEY"))

    # Step 1: Refine query
    jobs[job_id]["step"] = "refining_query"
    refine_prompt = f"""
You are a research assistant. The user asked: "{query}"
Rewrite this into a precise, detailed search query for academic/technical results.
Return ONLY the refined query string.
"""
    r1 = llm.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": refine_prompt}],
        temperature=0.3
    )
    refined_query = r1.choices[0].message.content.strip()

    # Step 2: Web search
    jobs[job_id]["step"] = "searching_web"
    results = search_web(refined_query, max_results=5)
    sources = []
    combined_context = ""
    for r in results:
        combined_context += f"\n\nSource: {r['title']}\n{r['content']}"
        sources.append(r["url"])

    # Step 3: Synthesize
    jobs[job_id]["step"] = "synthesizing"
    synthesis_prompt = f"""
You are an academic document writer. Using ONLY the context below, generate a 
structured, exam-ready document about: "{query}"

CONTEXT:
{combined_context}

OUTPUT FORMAT — Return ONLY valid JSON (no markdown, no backticks):
{{
  "title": "Full document title",
  "sections": [
    {{"heading": "Introduction",    "body": "..."}},
    {{"heading": "Main Concepts",   "body": "..."}},
    {{"heading": "How It Works",    "body": "..."}},
    {{"heading": "Advantages",      "body": "- point1\\n- point2\\n..."}},
    {{"heading": "Applications",    "body": "- point1\\n- point2\\n..."}},
    {{"heading": "Conclusion",      "body": "..."}}
  ]
}}
Rules: paragraph form for Introduction/Concepts/Working/Conclusion, bullets for Advantages/Applications.
Do NOT add any text outside the JSON.
"""
    r3 = llm.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": synthesis_prompt}],
        temperature=0.4,
        max_tokens=3000
    )
    raw = r3.choices[0].message.content.strip()

    # Step 4: Parse JSON
    jobs[job_id]["step"] = "parsing"
    clean = raw.replace("```json", "").replace("```", "").strip()
    structured = json.loads(clean)
    structured["sources"] = sources

    # Step 5: PDF
    jobs[job_id]["step"] = "generating_pdf"
    generate_pdf(structured, output_path=output_path)


@app.post("/research")
async def start_research(req: QueryRequest, background_tasks: BackgroundTasks):
    """Start a research job. Returns job_id immediately."""
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {"status": "queued", "step": "queued", "pdf_path": None, "error": None}
    background_tasks.add_task(run_job, job_id, req.query)
    return {"job_id": job_id}


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    """Poll this to get live step updates."""
    if job_id not in jobs:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    return jobs[job_id]


@app.get("/download/{job_id}")
async def download_pdf(job_id: str):
    """Download the final PDF."""
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        return JSONResponse({"error": "PDF not ready"}, status_code=400)
    return FileResponse(
        job["pdf_path"],
        media_type="application/pdf",
        filename=os.path.basename(job["pdf_path"])
    )


# Serve frontend
# Look for frontend folder in project root (one level up from backend/app.py)
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")