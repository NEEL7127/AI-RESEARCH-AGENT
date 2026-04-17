from agent import run_agent

if __name__ == "__main__":
    # Change this query to anything you want to research
    query = input("Enter your research query: ").strip()

    # Output file name (auto-named from query)
    safe_name = query[:40].replace(" ", "_").replace("/", "-")
    output_file = f"{safe_name}.pdf"

    run_agent(user_query=query, output_pdf=output_file)