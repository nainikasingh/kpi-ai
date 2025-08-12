# main.py
import uvicorn
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from logic.mongo_queries import connect_to_mongo
from logic.gemini_handler import get_kpi_insight
from config import DB_NAME
import asyncio

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
async def startup_event():
    await connect_to_mongo()
    # nothing else synchronous here

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.post("/ask", response_class=HTMLResponse)
async def ask(request: Request, prompt: str = Form(...)):
    # call handler
    from logic.mongo_queries import db
    resp = await get_kpi_insight(db, prompt)
    # ensure we return a dict with type and content
    if isinstance(resp, str):
        out = {"type":"text","content":resp}
    else:
        out = resp
    return templates.TemplateResponse("dashboard.html", {"request": request, "response": out, "prompt": prompt})

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
