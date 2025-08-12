# intents/performance.py
from utils.helpers import parse_time_range, extract_numeric_from_fields, safe_float
from logic.mongo_queries import get_kpi_entries_in_range, get_departments_list, get_users_list
from logic.formatter import html_table_unachieved, html_css_bar_chart
from datetime import datetime
from typing import Optional
from bson import ObjectId
import statistics

async def handle_performance_intent(db, prompt: str, entity: Optional[str]=None):
    """
    Returns HTML summary + chart for performance questions.
    entity: optional - e.g., 'sales' or department id or 'user:userid'
    """
    start, end = parse_time_range(prompt)
    # if entity looks like department name, try to find id
    dept_id = None
    user_id = None
    if entity:
        if entity.startswith("user:"):
            user_id = ObjectId(entity.split("user:")[1])
        else:
            # try find department by name
            depts = await get_departments_list()
            for d in depts:
                name = d.get("displayName") or d.get("name","")
                if entity.lower() in name.lower():
                    dept_id = d["_id"]
                    break

    # fetch kpi entries in range (if no kpi specified, we take recent kpientries for dept/all)
    # We use get_kpi_trends_for_department if dept_id provided (but use entries directly if not)
    # Here we just aggregate values grouped by KPI name
    # We'll reuse get_kpi_entries_in_range for each KPI if required; for simplicity fetch many recent entries:
    entries = await db.kpientries.find({
        "createdAt": {"$gte": start, "$lte": end},
        **({"departmentId": dept_id} if dept_id else {})
    }).to_list(length=1000)

    if not entries:
        return {"type":"text", "content":"No KPI data found for the selected time range."}

    # group by KPI definition
    groups = {}
    for e in entries:
        kdef = str(e.get("kpiDefinitionId"))
        kname = None
        # attempt to get kpi name quickly (if embedded use fields or later join)
        if "kpiDefinitionId" in e:
            kdoc = await db.kpis.find_one({"_id": e["kpiDefinitionId"]})
            kname = (kdoc.get("displayName") or kdoc.get("name")) if kdoc else kdef
        else:
            kname = kdef

        val = extract_numeric_from_fields(e.get("fields", {}))
        if val is None:
            continue
        groups.setdefault(kname, []).append(val)

    # prepare table and small chart
    rows = []
    labels = []
    values = []
    for k, vals in groups.items():
        avg = statistics.mean(vals) if vals else 0
        labels.append(k)
        values.append(round(avg, 2))
        rows.append({"kpi_name": k, "value": round(avg,2)})

    # table html
    table_rows = ""
    for r in rows:
        table_rows += f"<tr><td>{r['kpi_name']}</td><td>{r['value']}</td></tr>"

    table = f"""
    <style>
      table.small {{ border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; margin-bottom:12px; }}
      table.small th, table.small td {{ border:1px solid #ddd; padding:6px; text-align:left; }}
      table.small th {{ background:#f4f6f8; }}
    </style>
    <table class="small"><thead><tr><th>KPI</th><th>Average ({start.date()} → {end.date()})</th></tr></thead>
    <tbody>{table_rows}</tbody></table>
    """

    chart_html = html_css_bar_chart(labels, values)
    return {"type":"html", "content": f"<h3>Performance summary</h3>{table}<div>{chart_html}</div>"}
