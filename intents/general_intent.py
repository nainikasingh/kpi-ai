# intent/general_intent.py
from datetime import datetime, timedelta
from utils.helpers import parse_time_range


def handle_general_intent(prompt: str, db):
    """
    Handles general KPI-related queries, such as performance trends,
    status summaries, and suggestions.
    """
    # Example: "Show me overall performance in the last 7 days"
    time_range = parse_time_range(prompt)

    if not time_range:
        return {"error": "Could not parse time range from your query."}

    start_date, end_date = time_range

    kpientries = db.kpientries.find({
        "date": {"$gte": start_date, "$lte": end_date}
    })

    total_score = 0
    total_count = 0

    for entry in kpientries:
        total_score += entry.get("score", 0)
        total_count += 1

    avg_score = total_score / total_count if total_count > 0 else 0

    return {
        "intent": "general",
        "average_score": avg_score,
        "period": f"{start_date.date()} to {end_date.date()}",
        "total_entries": total_count
    }
