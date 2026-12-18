"""Zero-cost agent operations learned from public Coursera syllabi.

Concepts only, original stdlib implementation: state checkpoints/interrupts,
project memory retrieval, least-privilege tool calls, guardrails, evaluation,
traces, and n8n-style human-approval payloads. No course text/code copied.
"""
from __future__ import annotations
import hashlib, hmac, json, math, re, time, uuid
from collections import Counter

TOKEN=re.compile(r"[\w\u0600-\u06ff]+",re.UNICODE)
INJECTION=[r"ignore (all )?(previous|prior) instructions",r"reveal (the )?(system prompt|secret|api key)",
 r"تجاهل.*(التعليمات|الأوامر)",r"اكشف.*(السر|المفتاح)"]
SECRET=re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*[:=]\s*\S+")

def tokens(text): return [t.lower() for t in TOKEN.findall(text or "")]
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()

class AgentOps:
    def __init__(self,store):
        self.store=store
        store.db.executescript("""
        CREATE TABLE IF NOT EXISTS checkpoints(id TEXT PRIMARY KEY,thread_id TEXT,node TEXT,state TEXT,digest TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY,project_id TEXT,kind TEXT,text TEXT,metadata TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS traces(id TEXT PRIMARY KEY,thread_id TEXT,event TEXT,payload TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS tool_calls(id TEXT PRIMARY KEY,tool TEXT,args TEXT,status TEXT,created REAL);
        """);store.db.commit()
    def trace(self,thread,event,payload=None):
        tid=uuid.uuid4().hex[:12]
        self.store.db.execute("INSERT INTO traces VALUES(?,?,?,?,?)",(tid,thread,event,json.dumps(payload or {},ensure_ascii=False,default=str),time.time()));self.store.db.commit();return tid
    def checkpoint(self,thread,node,state):
        cid=uuid.uuid4().hex[:12];d=digest(state)
        self.store.db.execute("INSERT INTO checkpoints VALUES(?,?,?,?,?,?)",(cid,thread,node,json.dumps(state,ensure_ascii=False,default=str),d,time.time()));self.store.db.commit()
        self.trace(thread,"checkpoint",{"node":node,"digest":d});return {"id":cid,"thread_id":thread,"node":node,"digest":d}
    def resume(self,thread):
        r=self.store.db.execute("SELECT * FROM checkpoints WHERE thread_id=? ORDER BY created DESC LIMIT 1",(thread,)).fetchone()
        if not r: raise KeyError(thread)
        state=json.loads(r["state"])
        if digest(state)!=r["digest"]: raise ValueError("checkpoint digest mismatch")
        return {"id":r["id"],"thread_id":thread,"node":r["node"],"state":state,"digest":r["digest"]}
    def interrupt(self,thread,node,state,question):
        state=dict(state);state["interrupt"]={"question":question,"awaiting":"human"}
        cp=self.checkpoint(thread,node,state);cp["interrupt"]=state["interrupt"];return cp
    def remember(self,project,text,kind="decision",metadata=None):
        if SECRET.search(text): raise ValueError("refusing to store secret-like memory")
        mid=uuid.uuid4().hex[:12]
        self.store.db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?)",(mid,project,kind,text,json.dumps(metadata or {},ensure_ascii=False),time.time()));self.store.db.commit();return mid
    def retrieve(self,project,query,k=5):
        """Local lexical RAG baseline (BM25-like), metadata preserved for citations."""
        rows=[dict(r) for r in self.store.db.execute("SELECT * FROM memories WHERE project_id=?",(project,))]
        q=Counter(tokens(query));docs=[Counter(tokens(r["text"])) for r in rows]
        avg=sum(sum(d.values()) for d in docs)/max(len(docs),1) or 1
        scored=[]
        for r,d in zip(rows,docs):
            score=0
            for term,qf in q.items():
                df=sum(term in x for x in docs);idf=math.log(1+(len(rows)-df+.5)/(df+.5))
                tf=d.get(term,0);score+=qf*idf*(tf*2.2)/(tf+1.2*(.25+.75*sum(d.values())/avg)) if tf else 0
            if score:scored.append({**r,"metadata":json.loads(r["metadata"]),"score":round(score,4),"citation":f"memory:{r['id']}"})
        return sorted(scored,key=lambda x:-x["score"])[:k]
    def guard(self,text):
        hits=[p for p in INJECTION if re.search(p,text or "",re.I)]
        return {"allowed":not hits and not SECRET.search(text or ""),"injection_patterns":hits,"secret_like":bool(SECRET.search(text or ""))}
    def validate_tool(self,registry,name,args,approved=False):
        spec=registry.get(name)
        if not spec:return {"allowed":False,"reason":"tool not allowlisted"}
        missing=[k for k in spec.get("required",[]) if k not in args]
        extra=[k for k in args if k not in spec.get("properties",{})]
        if missing or extra:return {"allowed":False,"reason":"schema mismatch","missing":missing,"extra":extra}
        if spec.get("side_effect") and not approved:return {"allowed":False,"reason":"human approval required","interrupt":True}
        return {"allowed":True,"tool":name,"args_digest":digest(args)}
    def evaluate_retrieval(self,retrieved,relevant,k=5):
        got=[x.get("id",x) if isinstance(x,dict) else x for x in retrieved[:k]];rel=set(relevant)
        hits=len(set(got)&rel)
        return {"precision_at_k":hits/max(len(got),1),"recall_at_k":hits/max(len(rel),1),"hits":hits,"k":k}
    def evaluate_grounding(self,answer,contexts):
        """Deterministic faithfulness proxy: answer-token support in cited context."""
        a=set(tokens(answer));c=set().union(*[set(tokens(x)) for x in contexts]) if contexts else set()
        return {"support_ratio":len(a&c)/max(len(a),1),"unsupported_tokens":sorted(a-c)[:20]}
    def approval_payload(self,project,gate,summary,secret=""):
        payload={"project":project,"gate":gate,"summary":summary,"nonce":uuid.uuid4().hex,"created":time.time(),"decision_options":["approve","reject"]}
        payload["digest"]=digest(payload)
        if secret:payload["hmac"]=hmac.new(secret.encode(),payload["digest"].encode(),hashlib.sha256).hexdigest()
        self.trace(project,"approval_requested",{"gate":gate,"digest":payload["digest"]});return payload
    def verify_approval(self,payload,secret=""):
        expected=payload.get("digest");base={k:v for k,v in payload.items() if k not in ("digest","hmac")}
        if digest(base)!=expected:return False
        return not secret or hmac.compare_digest(payload.get("hmac",""),hmac.new(secret.encode(),expected.encode(),hashlib.sha256).hexdigest())
    def metrics(self,thread):
        rows=[dict(r) for r in self.store.db.execute("SELECT event,payload,created FROM traces WHERE thread_id=? ORDER BY created",(thread,))]
        return {"thread_id":thread,"events":len(rows),"event_counts":dict(Counter(r["event"] for r in rows)),"cost_usd":0}
