import os
import json
from groq import Groq
from dotenv import load_dotenv
from tools.tavily_tool import search_web
from tools.pdf_tool import generate_pdf

load_dotenv()

# Initialize Groq client
llm = Groq(api_key=os.getenv("GROQ_API_KEY"))


def run_agent(user_query: str, output_pdf: str = "output.pdf"):
    """
    Full agent pipeline:
    1. Refine query
    2. Search web via Tavily
    3. Synthesize + structure content via LLM
    4. Generate PDF
    """

    print(f"\n[Agent] Starting for query: '{user_query}'\n")

    # ────────────────────────────────────────────
    # STEP 1: Refine the user query for better search
    # ────────────────────────────────────────────
    print("[Step 1] Refining query...")

    refine_prompt = f"""
You are a research assistant. The user asked: "{user_query}"
Rewrite this into a precise, detailed search query that will return
high-quality academic/technical results. Return ONLY the refined query string.
"""

    refine_response = llm.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": refine_prompt}],
        temperature=0.3
    )

    refined_query = refine_response.choices[0].message.content.strip()
    print(f"[Step 1] Refined Query: {refined_query}")

    # ────────────────────────────────────────────
    # STEP 2: Fetch web results via Tavily
    # ────────────────────────────────────────────
    print("\n[Step 2] Searching web...")

    search_results = search_web(refined_query, max_results=5)
    print(f"[Step 2] Got {len(search_results)} results")

    # Combine all result content into one big context string
    combined_context = ""
    sources = []

    for r in search_results:
        combined_context += f"\n\nSource: {r['title']}\n{r['content']}"
        sources.append(r["url"])

    # ────────────────────────────────────────────
    # STEP 3: Synthesize + Structure via LLM
    # ────────────────────────────────────────────
    print("\n[Step 3] Synthesizing content...")

    synthesis_prompt = f"""
You are an academic document writer. Using ONLY the context below, generate a 
structured, exam-ready document about: "{user_query}"

CONTEXT:
{combined_context}

OUTPUT FORMAT — Return ONLY valid JSON (no markdown, no backticks):
{{
  "title": "Full document title",
  "sections": [
    {{"heading": "Introduction",    "body": "...paragraph or bullet lines..."}},
    {{"heading": "Main Concepts",   "body": "..."}},
    {{"heading": "How It Works",    "body": "..."}},
    {{"heading": "Advantages",      "body": "- point1\\n- point2\\n..."}},
    {{"heading": "Applications",    "body": "- point1\\n- point2\\n..."}},
    {{"heading": "Conclusion",      "body": "..."}}
  ]
}}

Rules:
- Use paragraph form for Introduction, Concepts, How It Works, Conclusion
- Use bullet lines (starting with "- ") for Advantages, Applications
- Be clear, detailed, and accurate
- Do NOT add any text outside the JSON
"""

    synthesis_response = llm.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": synthesis_prompt}],
        temperature=0.4,
        max_tokens=3000
    )

    raw_output = synthesis_response.choices[0].message.content.strip()

    # ────────────────────────────────────────────
    # STEP 4: Parse JSON safely
    # ────────────────────────────────────────────
    print("\n[Step 4] Parsing structured content...")

    try:
        # Strip any accidental markdown fences
        clean_json = raw_output.replace("```json", "").replace("```", "").strip()
        structured_content = json.loads(clean_json)
    except json.JSONDecodeError as e:
        print(f"[Error] JSON parse failed: {e}")
        print("[Raw Output]:", raw_output[:500])
        return

    # Attach sources list to the structured content
    structured_content["sources"] = sources

    # ────────────────────────────────────────────
    # STEP 5: Generate PDF
    # ────────────────────────────────────────────
    print("\n[Step 5] Generating PDF...")
    generate_pdf(structured_content, output_path=output_pdf)
    print(f"\n✅ Done! PDF saved as: {output_pdf}")