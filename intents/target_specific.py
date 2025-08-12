# intents/target_specific.py
from utils.helpers import parse_time_range, extract_numeric_from_fields, safe_float
from logic.mongo_queries import get_kpi_by_name
from logic.formatter import html_table_unachieved
from typing import Dict, Any

async def handle_target_specific(db, prompt: str, kpi_name_guess: str = None) -> Dict[str,Any]:
    """
    Handles queries like: 'Did Marketing hit their 2024 target?' or 'What is the target for Q1 sales?'
    kpi_name_guess: optional short name if already extracted by classifier
    """
    # try to detect KPI name via provided guess or simple keyword scan
    kpi_name = kpi_name_guess
    if not kpi_name:
        # simple heuristics: look for words like 'sales', 'revenue', 'csat', etc.
        kws = ["sales","revenue","profit","csat","customer satisfaction","productivity","bugs_resolved"]
        for kw in kws:
            if kw in prompt.lower():
                kpi_name = kw
                break

    if not kpi_name:
        return {"type":"text", "content":"Couldn't determine the KPI you meant. Try naming it (e.g., 'sales') in your question."}

    kpi_doc = await get_kpi_by_name(kpi_name)
    if not kpi_doc:
        return {"type":"text", "content":f"No KPI definition found for '{kpi_name}'."}

    # Fetch latest entry for that KPI (across departments)
    latest = await db.kpientries.find_one({"kpiDefinitionId": kpi_doc["_id"]}, sort=[("createdAt",-1)])
    if not latest:
        return {"type":"text", "content":f"No entries recorded yet for KPI '{kpi_doc.get('displayName') or kpi_doc.get('name')}'."}

    actual = extract_numeric_from_fields(latest.get("fields",{}))
    target = kpi_doc.get("targetValue") or kpi_doc.get("target") or None

    status = "✅ Target Met" if actual is not None and target is not None and float(actual) >= float(target) else "❌ Target Missed"
    html_table = f"""
    <table border="1" cellpadding="6" style="border-collapse:collapse;font-family:Arial, sans-serif;">
        <tr><th>KPI</th><th>Department</th><th>Target</th><th>Actual</th><th>Status</th></tr>
        <tr>
          <td>{kpi_doc.get('displayName') or kpi_doc.get('name')}</td>
          <td>{(await db.departments.find_one({'_id': latest.get('departmentId')})).get('displayName') if latest.get('departmentId') else '-'}</td>
          <td>{target}</td>
          <td>{actual}</td>
          <td>{status}</td>
        </tr>
    </table>
    """
    return {"type":"html", "content": html_table, "meta": {"kpi": kpi_doc}}
