from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from .service import AgentService
from .db import init_db, list_requests, get_request, events_for

app=FastAPI(title="Autonomous AI Product & Engineering Agent", version="0.1.0")
init_db()
service=AgentService()
app.mount("/static", StaticFiles(directory="app/static"), name="static")

class Intake(BaseModel):
    message:str
    request_id:Optional[int]=None
    actor:str="requester"

@app.get("/", response_class=HTMLResponse)
def home():
    with open("app/static/index.html",encoding="utf8") as f: return f.read()

@app.post("/api/intake")
def intake(body:Intake):
    if not body.message.strip(): raise HTTPException(400,"Message is required")
    return service.process(body.message, body.request_id, body.actor)

@app.get("/api/requests")
def requests(): return list_requests()

@app.get("/api/requests/{rid}")
def request_detail(rid:int):
    item=get_request(rid)
    if not item: raise HTTPException(404,"Request not found")
    item["events"]=events_for(rid)
    return item

@app.post("/api/requests/{rid}/approve")
def approve(rid:int):
    return service.approve(rid)

@app.post("/api/requests/{rid}/resolve")
def resolve(rid:int):
    return service.resolve(rid)

@app.get("/api/scenarios")
def scenarios():
    return [
      {"name":"Ambiguous bug","text":"The collection dashboard is showing incorrect numbers."},
      {"name":"Ambiguous requirement","text":"We need AI to improve agent productivity."},
      {"name":"After-hours calling","text":"The system is not allowing agents to call customers after 7 PM. Please fix this."},
      {"name":"Conflicting requirement","text":"Stakeholder A wants CSV exports available to all agents; Stakeholder B says exports must be managers-only."},
      {"name":"Failed autonomous resolution","text":"The proposed dashboard aggregation fix failed its tests. Investigate and escalate."}
    ]
