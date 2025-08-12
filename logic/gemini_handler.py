# logic/gemini_handler.py
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from typing import Dict, Any
from utils.helpers import parse_time_range
from logic.mongo_queries import connect_to_mongo
from intents.performance import handle_performance_intent
from intents.target_specific import handle_target_specific
from intents.time_based import handle_time_based
import os

# configure gemini if key provided
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL)
else:
    model = None

async def classify_intent(prompt: str) -> Dict[str,Any]:
    """
    Use Gemini if available to return a small structured classification:
    { intent: "<intent_name>", kpi: "<kpi guess>", department: "<dept guess>" }
    Fallback: simple keyword classifier.
    """
    if model:
        # lightweight instruction asking for a short JSON reply
        chat = model.start_chat()
        instr = f"""
You are a concise classifier for KPI queries. Given the user prompt, reply with a single-line JSON object:
{{"intent":"<one of: performance, target_specific, time_based, top_performing, underperforming, unachieved>", "kpi":"optional_kpi_name", "department":"optional_department_name"}}
If unsure, use intent 'performance'.
Prompt: \"{prompt}\"
"""
        resp = chat.send_message(instr)
        text = resp.text.strip()
        # try to parse JSON-like text, fallback to keyword
        import json
        try:
            j = json.loads(text)
            return j
        except Exception:
            pass

    # fallback rules
    lower = prompt.lower()
    if any(w in lower for w in ("underperform", "lag", "lagging", "behind")):
        return {"intent":"underperforming"}
    if any(w in lower for w in ("top perform", "top performing", "best performing", "top departments")):
        return {"intent":"top_performing"}
    if any(w in lower for w in ("target", "hit their target", "exceed", "exceeded", "target met", "target missed")):
        return {"intent":"target_specific"}
    if any(w in lower for w in ("compare", "vs", "last month", "this month", "last week", "quarter", "3 months", "time")):
        return {"intent":"time_based"}
    # default
    return {"intent":"performance"}

async def get_kpi_insight(db, prompt: str) -> Dict[str,Any]:
    """
    Main router: classify prompt -> call intent handler -> return formatted output dict
    """
    cls = await classify_intent(prompt)
    intent = cls.get("intent","performance")
    kpi_guess = cls.get("kpi")
    dept_guess = cls.get("department")

    if intent == "performance":
        return await handle_performance_intent(db, prompt, entity=dept_guess or kpi_guess)
    elif intent == "target_specific":
        return await handle_target_specific(db, prompt, kpi_guess)
    elif intent == "time_based":
        return await handle_time_based(db, prompt, kpi_guess)
    elif intent == "top_performing":
        from logic.mongo_queries import get_top_performing_departments
        data = await get_top_performing_departments()
        from logic.formatter import text_list_from_dept_groups
        return {"type":"text","content": text_list_from_dept_groups(data)}
    elif intent == "underperforming":
        from logic.mongo_queries import get_underperforming_departments
        data = await get_underperforming_departments()
        from logic.formatter import text_list_from_dept_groups
        return {"type":"text","content": text_list_from_dept_groups(data)}
    elif intent == "unachieved":
        from logic.mongo_queries import get_unachieved_kpis
        data = await get_unachieved_kpis()
        from logic.formatter import html_table_unachieved
        return {"type":"html","content": html_table_unachieved(data)}
    else:
        return {"type":"text","content":"Sorry, I couldn't map your request to an intent."}
