from utils.helpers import parse_time_range

def handle_performance_intent(prompt, db):
    """
    Handles queries about overall or individual performance.
    Example prompts:
      - "What is the performance of John last month?"
      - "How did the sales team perform last quarter?"
    """

    # Extract time range from prompt
    start_date, end_date = parse_time_range(prompt)

    query = {}
    if start_date and end_date:
        query["date"] = {"$gte": start_date, "$lte": end_date}

    # Example: fetch performance data from MongoDB
    results = list(db.kpientries.find(query))

    if not results:
        return "No performance data found for the given time period."

    avg_score = sum(r.get("score", 0) for r in results) / len(results)
    return f"📊 Average performance score for the period: {avg_score:.2f}"
