from __future__ import annotations
import hashlib, json, sqlite3, time, uuid
from pathlib import Path

STATES = ["ready","planning","awaiting_spec_approval","implementing","verifying",
          "awaiting_review","draft_pr","done","blocked","cancelled"]
TRANSITIONS = {
 "ready":{"planning","cancelled"}, "planning":{"awaiting_spec_approval","blocked","cancelled"},
 "awaiting_spec_approval":{"implementing","blocked","cancelled"},
 "implementing":{"verifying","blocked","cancelled"},
 "verifying":{"awaiting_review","implementing","blocked","cancelled"},
 "awaiting_review":{"draft_pr","implementing","blocked","cancelled"},
 "draft_pr":{"done","blocked"}, "done":set(), "blocked":{"ready","cancelled"}, "cancelled":set()}

def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

class Store:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(str(path)); self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,title TEXT,spec TEXT,repo TEXT,
          state TEXT,attempts INT DEFAULT 0,created REAL,updated REAL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,task_id TEXT,kind TEXT,payload TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY,task_id TEXT,gate TEXT,digest TEXT,
          decision TEXT,created REAL,used INT DEFAULT 0);
        CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY,v TEXT);
        """); self.db.commit()
    def event(self, tid, kind, payload):
        self.db.execute("INSERT INTO events(task_id,kind,payload,created) VALUES(?,?,?,?)",
                        (tid,kind,json.dumps(payload,ensure_ascii=False),time.time())); self.db.commit()
    def create_task(self, title, spec, repo):
        tid = uuid.uuid4().hex[:12]
        self.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,0,?,?)",(tid,title,spec,repo,"ready",time.time(),time.time()))
        self.db.commit(); self.event(tid,"created",{"title":title}); return tid
    def get(self, tid):
        r=self.db.execute("SELECT * FROM tasks WHERE id=?",(tid,)).fetchone()
        if not r: raise KeyError(tid)
        return dict(r)
    def transition(self, tid, new):
        cur=self.get(tid)["state"]
        if new not in TRANSITIONS[cur]: raise ValueError(f"Illegal transition {cur} -> {new}")
        self.db.execute("UPDATE tasks SET state=?,updated=? WHERE id=?",(new,time.time(),tid)); self.db.commit()
        self.event(tid,"transition",{"from":cur,"to":new}); return new
    def approve(self, tid, gate, payload, decision="approved"):
        aid=uuid.uuid4().hex[:12]; d=digest(payload)
        self.db.execute("INSERT INTO approvals VALUES(?,?,?,?,?,?,0)",(aid,tid,gate,d,decision,time.time()))
        self.db.commit(); self.event(tid,"approval",{"gate":gate,"digest":d,"decision":decision}); return aid
    def consume_approval(self, tid, gate, payload) -> bool:
        d=digest(payload)
        r=self.db.execute("SELECT id FROM approvals WHERE task_id=? AND gate=? AND digest=? AND decision='approved' AND used=0",
                          (tid,gate,d)).fetchone()
        if not r: return False
        self.db.execute("UPDATE approvals SET used=1 WHERE id=?",(r[0],)); self.db.commit(); return True
    def kill_switch(self, on: bool | None = None) -> bool:
        if on is not None:
            self.db.execute("INSERT OR REPLACE INTO kv VALUES('kill',?)",("1" if on else "0",)); self.db.commit()
        r=self.db.execute("SELECT v FROM kv WHERE k='kill'").fetchone()
        return bool(r and r[0]=="1")
