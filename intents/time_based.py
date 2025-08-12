# intents/time_based.py
from utils.helpers import parse_time_range, extract_numeric_from_fields
from logic.mongo_queries import get_kpi_by_name, get_kpi_entries_in_range
from datetime import datetime
from typing import Dict,Any
from logic.formatter import html_css_bar_chart

async def handle_time_based(db, prompt: str, kpi_name_guess: str = None) -> Dict[str,Any]:
    """
    Handles queries like 'Compare last month vs this month' or 'How has HR changed over last 3 months?'
    """
    start, end = parse_time_range(prompt)

    # detect KPI or department - simple approach
    # If user asked about a department (e.g., "HR"), we'll compare aggregated KPI averages for the dept.
    # For now, try KPI name detection
    kpi_name = kpi_name_guess
    if not kpi_name:
        for kw in ["sales","revenue","profit","csat","bug","uptime","aht","mttr"]:
            if kw in prompt.lower():
                kpi_name = kw
                break

    if not kpi_name:
        return {"type":"text","content":"Please specify which KPI or department you'd like compared (e.g., 'sales')."}

    kdoc = await get_kpi_by_name(kpi_name)
    if not kdoc:
        return {"type":"text","content":f"Could not find KPI named '{kpi_name}'."}

    # compare last period vs previous same-length period
    period_days = (end - start).days or 30
    prev_start = start - (end - start)
    prev_end = start

    entries_this = await db.kpientries.find({"kpiDefinitionId": kdoc["_id"], "createdAt": {"$gte": start, "$lte": end}}).to_list(length=1000)
    entries_prev = await db.kpientries.find({"kpiDefinitionId": kdoc["_id"], "createdAt": {"$gte": prev_start, "$lte": prev_end}}).to_list(length=1000)

    def avg_entries(entries):
        vals = [extract_numeric_from_fields(e.get("fields",{})) for e in entries]
        vals = [v for v in vals if v is not None]
        return sum(vals)/len(vals) if vals else None

    avg_this = avg_entries(entries_this)
    avg_prev = avg_entries(entries_prev)

    if avg_this is None:
        return {"type":"text","content":"No recent data for that KPI."}

    pct_change = ((avg_this - avg_prev)/avg_prev*100) if avg_prev not in (None,0) else None
    chart_html = html_css_bar_chart([f"{prev_start.date()}→{prev_end.date()}", f"{start.date()}→{end.date()}"], [avg_prev or 0, avg_this])

    text = f"For KPI {kdoc.get('displayName') or kdoc.get('name')}: current period average = {avg_this:.2f}"
    if pct_change is not None:
        text += f" ({pct_change:+.1f}% vs previous period)."

    return {"type":"html", "content": f"<p>{text}</p>{chart_html}"}
