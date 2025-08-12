from utils.helpers import parse_time_range

def handle_time_based_intent(prompt, db):
    """
    Handles queries specifically related to a certain time frame.
    Example prompts:
      - "Show me the KPI report for the last 7 days"
      - "Data for Q2 2024"
    """

    start_date, end_date = parse_time_range(prompt)

    if not (start_date and end_date):
        return "❌ Could not detect a valid time range in your query."

    query = {"date": {"$gte": start_date, "$lte": end_date}}
    results = list(db.kpientries.find(query))

    if not results:
        return f"No KPI data found between {start_date} and {end_date}."

    total_score = sum(r.get("score", 0) for r in results)
    avg_score = total_score / len(results)
    return f"📅 KPI report ({start_date} → {end_date}): Average Score = {avg_score:.2f}"
