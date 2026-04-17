from tavily import TavilyClient
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Tavily client with your API key from .env
client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_web(query: str, max_results: int = 5) -> list[dict]:
    """
    Takes a query string, searches the web via Tavily,
    returns a list of result dicts: {title, url, content}
    """
    response = client.search(
        query=query,
        search_depth="advanced",   # deeper crawl = better content
        max_results=max_results,
        include_answer=True        # Tavily also gives a short summary
    )

    results = []

    # response["results"] is a list of page objects
    for item in response.get("results", []):
        results.append({
            "title":   item.get("title", "No Title"),
            "url":     item.get("url", ""),
            "content": item.get("content", "")   # scraped page text
        })

    return results