import sqlite3, json
from pathlib import Path
DB=Path("agent.db")
def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
    with conn() as c:
      c.executescript("""
      CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, original TEXT,
       category TEXT, status TEXT, confidence REAL, context TEXT, prd TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
       updated TEXT DEFAULT CURRENT_TIMESTAMP);
      CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER,
       role TEXT, content TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
      CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER,
       actor TEXT, action TEXT, detail TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
      """)
def create_request(title, original, category, status, confidence, context, prd):
    with conn() as c:
      cur=c.execute("INSERT INTO requests(title,original,category,status,confidence,context,prd) VALUES(?,?,?,?,?,?,?)",
       (title,original,category,status,confidence,json.dumps(context),prd))
      return cur.lastrowid
def update_request(rid, **kw):
    allowed={"title","category","status","confidence","context","prd"}
    vals={k:(json.dumps(v) if k=="context" else v) for k,v in kw.items() if k in allowed}
    if not vals:return
    vals["updated"]="CURRENT_TIMESTAMP"
    sets=[f"{k}=?" for k in vals if k!="updated"]+["updated=CURRENT_TIMESTAMP"]
    args=[v for k,v in vals.items() if k!="updated"]+[rid]
    with conn() as c:c.execute(f"UPDATE requests SET {','.join(sets)} WHERE id=?",args)
def add_message(rid,role,content):
    with conn() as c:c.execute("INSERT INTO messages(request_id,role,content) VALUES(?,?,?)",(rid,role,content))
def add_event(rid,actor,action,detail):
    with conn() as c:c.execute("INSERT INTO events(request_id,actor,action,detail) VALUES(?,?,?,?)",(rid,actor,action,detail))
def get_request(rid):
    with conn() as c:
      r=c.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
      if not r:return None
      d=dict(r); d["context"]=json.loads(d["context"] or "{}")
      d["messages"]=[dict(x) for x in c.execute("SELECT role,content,created FROM messages WHERE request_id=? ORDER BY id",(rid,))]
      return d
def list_requests():
    with conn() as c:return [dict(r) for r in c.execute("SELECT id,title,category,status,confidence,created FROM requests ORDER BY id DESC")]
def events_for(rid):
    with conn() as c:return [dict(r) for r in c.execute("SELECT actor,action,detail,created FROM events WHERE request_id=? ORDER BY id",(rid,))]
