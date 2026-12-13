import os, json, re
from .db import create_request, update_request, add_message, add_event, get_request

CATEGORIES=["bug","feature","enhancement","configuration/operations","duplicate"]
def classify(text):
 t=text.lower()
 if any(x in t for x in ["duplicate","already reported","same issue"]): return "duplicate",.78,"Possible duplicate language detected."
 if any(x in t for x in ["after 7 pm","after 7pm","configuration","setting","not allowing","permission","policy"]): return "configuration/operations",.66,"Could be a policy, permission, or configuration restriction; verify before treating as defect."
 if any(x in t for x in ["incorrect","wrong","not working","failed","error","slow","broken","showing"]): return "bug",.75,"Reported behavior appears inconsistent with expected operation."
 if any(x in t for x in ["need"," we want","improve","add","option","feature"," ai to"]): return "feature",.72,"Request appears to introduce a capability or business outcome."
 return "enhancement",.52,"Insufficient signals; provisional classification should be revisited."

def missing_questions(text, context):
 t=text.lower(); qs=[]
 if not context.get("affected_users"): qs.append("Which users or teams are affected, and is this happening to everyone or a subset?")
 if any(k in t for k in ["dashboard","numbers","incorrect","wrong"]) and not context.get("metric"): qs.append("Which metric(s) are incorrect, and what value do you expect versus what is displayed?")
 if any(k in t for k in ["not working","failed","error","slow","broken"]) and not context.get("repro"): qs.append("Can you share the steps to reproduce it, when it started, and whether it happens consistently?")
 if any(k in t for k in ["improve","ai","productivity"]) and not context.get("outcome"): qs.append("What measurable outcome should improve (e.g. calls/hour, conversion, handling time), and what is the current baseline?")
 if not context.get("impact"): qs.append("How severe is the business impact, and is there a workaround?")
 return qs[:2]

def make_prd(text,ctx):
 return f"""# Product Requirement (Draft)
## Problem
{text}
## Users
{ctx.get('affected_users','To be confirmed with stakeholders')}
## Desired outcome
{ctx.get('outcome','Needs discovery; do not assume the solution')}
## Constraints and dependencies
{ctx.get('dependencies','Identify existing workflow, data permissions, compliance and integration dependencies')}
## Acceptance criteria
- The target user can complete the validated workflow end-to-end.
- Access is enforced by role and all material actions are auditable.
- Failure states provide actionable feedback and preserve prior decisions.
- Stakeholders approve measurable success criteria before implementation.
## Success metrics
{ctx.get('metric','Define baseline and target with product owner')}
## Open questions
- What is the baseline and target?
- Which users, edge cases and rollout constraints apply?
"""

class AgentService:
    def _llm(self, text, history):
      key=os.getenv("OPENAI_API_KEY")
      if not key:return None
      try:
        from openai import OpenAI
        client=OpenAI(api_key=key)
        prompt=("You are a cautious product+engineering agent. Return JSON with category among "
          "bug, feature, enhancement, configuration/operations, duplicate; confidence 0..1; "
          "summary; context_updates object; next_question string or null; rationale; "
          "never claim external tools were run. Preserve unknowns. Existing context: "+json.dumps(history))
        r=client.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),
          response_format={"type":"json_object"},messages=[{"role":"system","content":prompt},{"role":"user","content":text}],temperature=.2)
        return json.loads(r.choices[0].message.content)
      except Exception: return None
    def process(self,text,rid=None,actor="requester"):
      if rid:
        r=get_request(rid)
        if not r: return {"error":"Request not found"}
        ctx=r["context"]; original=r["original"]; category=r["category"]
        add_message(rid,"user",text)
        # Extract conversational details conservatively; retain raw answer in transcript.
        ctx.setdefault("answers",[]).append(text)
        model=self._llm(text,ctx)
        if model:
          ctx.update(model.get("context_updates",{}))
          if model.get("category") in CATEGORIES: category=model["category"]
        else:
          if re.search(r"\b(all agents|everyone|managers only|manager)\b",text.lower()): ctx["stakeholder_input"]=text
          if re.search(r"\b(expected|should be|baseline|target|calls/hour|conversion)\b",text.lower()):ctx["outcome"]=text
          if re.search(r"\b(reproduce|steps|when|started|every time)\b",text.lower()):ctx["repro"]=text
        update_request(rid,context=ctx,category=category)
      else:
        ctx={}
        cat,conf,why=classify(text); model=self._llm(text,ctx)
        if model:
          cat=model.get("category",cat); conf=model.get("confidence",conf); why=model.get("rationale",why)
        rid=create_request(text[:90],text,cat,"discovery",conf,ctx,"")
        add_event(rid,actor,"created",f"Initial classification: {cat} ({conf:.2f}). {why}")
        add_message(rid,"user",text)
      r=get_request(rid); ctx=r["context"]; category=r["category"]
      q=missing_questions(r["original"]+" "+text,ctx)
      model=self._llm(text,ctx)
      if model and model.get("next_question"): q=[model["next_question"]]
      if q:
        response="I’m still clarifying the request before choosing an action.\n\n"+q[0]
        status="discovery"
      else:
        response=self._next_action(r,ctx,category); status="ready_for_review"
      update_request(rid,status=status,context=ctx,category=category)
      add_message(rid,"assistant",response)
      add_event(rid,actor,"analysis",f"Status={status}; classification={category}")
      return {"request_id":rid,"category":category,"confidence":r["confidence"],"status":status,
       "response":response,"context":ctx,"request":get_request(rid)}
    def _next_action(self,r,ctx,category):
      text=r["original"].lower()
      if "conflicting" in text or ("stakeholder" in ctx and any(x in ctx["stakeholder_input"].lower() for x in ["all agents","managers only"])):
        return "I detected conflicting stakeholder access requirements. I have preserved both positions; no overwrite was made. Please designate the decision owner and confirm the policy before proceeding."
      if "failed" in text and "test" in text:
        return "The sandbox validation is marked failed. I will not claim a fix. Preserve the failing evidence, revisit assumptions, and escalate with reproduction steps and test output."
      if category=="bug":
        return "Discovery is sufficient for a sandbox investigation. I’ll compare expected/actual behavior, inspect simulated evidence, and propose a candidate cause. No production change will be made."
      if category in ["feature","enhancement"]:
        prd=make_prd(r["original"],ctx); update_request(r["id"],prd=prd)
        return "I drafted a structured PRD with unresolved assumptions clearly marked. Review it and approve before engineering tickets are created."
      if category=="configuration/operations":
        return "This may be a configuration or compliance restriction rather than a defect. Verify policy, role permissions, effective configuration and audit events before changing behavior."
      return "This may be a duplicate. I need a linked existing request or matching evidence before merging; nothing has been silently discarded."
    def approve(self,rid):
      r=get_request(rid)
      if not r: return {"error":"Request not found"}
      update_request(rid,status="approved")
      add_event(rid,"human","approval","Human approved the reviewed plan.")
      return {"ok":True,"status":"approved","message":"Approval recorded. External execution remains sandbox-only."}
    def resolve(self,rid):
      r=get_request(rid)
      if not r:return {"error":"Request not found"}
      if r["category"]!="bug":return {"error":"Sandbox resolve is only available for bug-classified requests"}
      add_event(rid,"agent","investigation","Sandbox checks: expected/actual captured; logs/API/DB/repository are simulated, not connected.")
      update_request(rid,status="investigated")
      return {"ok":True,"status":"investigated","finding":"Candidate cause: aggregation/filter mismatch (illustrative sandbox hypothesis, not verified against real systems).","validation":"Not run against production. Attach a real test fixture/CI adapter to validate.","safe_next_step":"Create a reviewable patch in a disposable branch; require human approval before merge/deploy."}
