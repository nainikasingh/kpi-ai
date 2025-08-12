# intent/department_intent.py
from utils.helpers import parse_time_range


def handle_department_intent(prompt: str, db):
    """
    Handles KPI-related queries specific to a department.
    Example: "Show marketing department performance last month"
    """
    department_name = None
    words = prompt.lower().split()

    # Simple keyword match for department name
    departments = [d["name"].lower() for d in db.departments.find({})]
    for word in words:
        if word in departments:
            department_name = word
            break

    if not department_name:
        return {"error": "No department found in your query."}

    time_range = parse_time_range(prompt)
    if not time_range:
        return {"error": "Could not parse time range from your query."}

    start_date, end_date = time_range

    kpientries = db.kpientries.find({
        "department": department_name,
        "date": {"$gte": start_date, "$lte": end_date}
    })

    total_score = 0
    total_count = 0

    for entry in kpientries:
        total_score += entry.get("score", 0)
        total_count += 1

    avg_score = total_score / total_count if total_count > 0 else 0

    return {
        "intent": "department",
        "department": department_name,
        "average_score": avg_score,
        "period": f"{start_date.date()} to {end_date.date()}",
        "total_entries": total_count
    }
