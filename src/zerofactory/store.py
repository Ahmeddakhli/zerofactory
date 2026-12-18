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

# --- v1 additions: projects, dispatch leases/fencing, evidence -------------
# Concepts re-implemented from Ahmed's software-factory (his explicit
# permission, 18 Dec 2026) at stdlib scale: deny-always-wins policy lives in
# policy.py; here: leases with fencing tokens so two executors never run the
# same task, and verification evidence rows for every gate result.
def _extend_store():
    orig_init = Store.__init__
    def __init__(self, path):
        orig_init(self, path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT,idea TEXT,
          prd TEXT,repo TEXT,state TEXT,created REAL,updated REAL);
        CREATE TABLE IF NOT EXISTS leases(task_id TEXT PRIMARY KEY,owner TEXT,
          fencing INT,expires REAL);
        CREATE TABLE IF NOT EXISTS project_meta(project_id TEXT,k TEXT,v TEXT,PRIMARY KEY(project_id,k));
        CREATE TABLE IF NOT EXISTS evidence(id INTEGER PRIMARY KEY,task_id TEXT,
          kind TEXT,payload TEXT,created REAL);
        """); self.db.commit()
    Store.__init__ = __init__

    def create_project(self, title, idea, prd_json, repo):
        pid = uuid.uuid4().hex[:12]
        self.db.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,?,?)",
                        (pid, title, idea, prd_json, repo, "idea", time.time(), time.time()))
        self.db.commit(); return pid
    def get_project(self, pid):
        r = self.db.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        if not r: raise KeyError(pid)
        return dict(r)
    def set_project_state(self, pid, state):
        self.db.execute("UPDATE projects SET state=?,updated=? WHERE id=?",
                        (state, time.time(), pid)); self.db.commit(); return state
    def list_projects(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM projects ORDER BY created")]
    def list_tasks(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM tasks ORDER BY created")]
    def events(self, tid):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM events WHERE task_id=? ORDER BY id", (tid,))]
    def bump_attempt(self, tid):
        self.db.execute("UPDATE tasks SET attempts=attempts+1,updated=? WHERE id=?",
                        (time.time(), tid)); self.db.commit()
        return self.get(tid)["attempts"]
    def acquire_lease(self, tid, owner, ttl=3600):
        now = time.time()
        row = self.db.execute("SELECT * FROM leases WHERE task_id=?", (tid,)).fetchone()
        if row and row["expires"] > now and row["owner"] != owner:
            raise RuntimeError(f"Task {tid} leased by {row['owner']}")
        fencing = (row["fencing"] + 1) if row else 1
        self.db.execute("INSERT OR REPLACE INTO leases VALUES(?,?,?,?)",
                        (tid, owner, fencing, now + ttl)); self.db.commit()
        return fencing
    def check_fencing(self, tid, owner, fencing):
        row = self.db.execute("SELECT * FROM leases WHERE task_id=?", (tid,)).fetchone()
        return bool(row and row["owner"] == owner and row["fencing"] == fencing
                    and row["expires"] > time.time())
    def release_lease(self, tid, owner):
        # keep tombstone so fencing tokens stay monotonic across owners
        self.db.execute("UPDATE leases SET owner='',expires=0 WHERE task_id=? AND owner=?", (tid, owner))
        self.db.commit()
    def set_meta(self,pid,k,v):
        self.db.execute("INSERT OR REPLACE INTO project_meta VALUES(?,?,?)",(pid,k,json.dumps(v,ensure_ascii=False,default=str)));self.db.commit()
    def get_meta(self,pid,k,default=None):
        r=self.db.execute("SELECT v FROM project_meta WHERE project_id=? AND k=?",(pid,k)).fetchone()
        return json.loads(r[0]) if r else default
    def add_evidence(self, tid, kind, payload):
        self.db.execute("INSERT INTO evidence(task_id,kind,payload,created) VALUES(?,?,?,?)",
                        (tid, kind, json.dumps(payload, ensure_ascii=False, default=str), time.time()))
        self.db.commit()
    def evidence(self, tid):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM evidence WHERE task_id=? ORDER BY id", (tid,))]
    for name, fn in list(locals().items()):
        if callable(fn) and not name.startswith("_"):
            setattr(Store, name, fn)
_extend_store()
