from utils.helpers import parse_time_range

def handle_target_intent(prompt, db):
    """
    Handles queries about target achievement.
    Example prompts:
      - "Did the marketing team achieve their target last quarter?"
      - "Target completion for John in July?"
    """

    # Extract time range
    start_date, end_date = parse_time_range(prompt)

    query = {}
    if start_date and end_date:
        query["date"] = {"$gte": start_date, "$lte": end_date}

    # Fetch KPI data
    results = list(db.kpientries.find(query))

    if not results:
        return "No target data available for the given period."

    achieved = sum(1 for r in results if r.get("achieved", False))
    total = len(results)
    percentage = (achieved / total) * 100 if total > 0 else 0

    return f"🎯 Target achievement rate: {percentage:.2f}% ({achieved}/{total})"
