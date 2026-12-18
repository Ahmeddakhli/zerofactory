import argparse, json
from .factory import Factory
from .policy import Policy

def main(argv=None):
    p=argparse.ArgumentParser(prog="zerofactory",description="Zero-cost local software factory. Draft PR only.")
    p.add_argument("--db",default="factory.sqlite3"); p.add_argument("--policy")
    sub=p.add_subparsers(dest="cmd",required=True)
    c=sub.add_parser("create"); c.add_argument("title"); c.add_argument("spec"); c.add_argument("repo")
    for name in ["plan","approve-spec"]:
        s=sub.add_parser(name); s.add_argument("task"); s.add_argument("plan")
    e=sub.add_parser("execute"); e.add_argument("task"); e.add_argument("plan"); e.add_argument("--executor",default="manual")
    v=sub.add_parser("verify"); v.add_argument("task"); v.add_argument("worktree"); v.add_argument("--no-tests",action="store_true")
    a=sub.add_parser("approve-review"); a.add_argument("task"); a.add_argument("summary")
    d=sub.add_parser("draft-pr"); d.add_argument("task"); d.add_argument("worktree"); d.add_argument("branch")
    d.add_argument("title"); d.add_argument("summary"); d.add_argument("--execute",action="store_true")
    k=sub.add_parser("kill"); k.add_argument("state",choices=["on","off"])
    i=sub.add_parser("idea"); i.add_argument("idea"); i.add_argument("repo"); i.add_argument("--title")
    ap=sub.add_parser("approve-prd"); ap.add_argument("project")
    b=sub.add_parser("build"); b.add_argument("project"); b.add_argument("--executor",default="manual"); b.add_argument("--target")
    q=sub.add_parser("qa"); q.add_argument("repo"); q.add_argument("--no-tests",action="store_true")
    r=sub.add_parser("repair"); r.add_argument("task"); r.add_argument("worktree"); r.add_argument("--executor",default="manual")
    pv=sub.add_parser("preview"); pv.add_argument("project"); pv.add_argument("--out")
    rp=sub.add_parser("report"); rp.add_argument("project",nargs="?")
    s=sub.add_parser("status"); s.add_argument("task")
    dc=sub.add_parser("discover"); dc.add_argument("project"); dc.add_argument("--interactive",action="store_true")
    dc.add_argument("--answers",help="JSON object of answers")
    rs=sub.add_parser("research"); rs.add_argument("project"); rs.add_argument("--online",action="store_true")
    pp=sub.add_parser("propose"); pp.add_argument("project"); pp.add_argument("--select",help="comma-separated proposal keys")
    pf=sub.add_parser("plan-full"); pf.add_argument("project"); pf.add_argument("--select")
    apl=sub.add_parser("approve-plan"); apl.add_argument("project")
    bf=sub.add_parser("build-full"); bf.add_argument("project"); bf.add_argument("--executor",default="manual"); bf.add_argument("--target")
    sub.add_parser("skills")
    bp=sub.add_parser("business-plan"); bp.add_argument("project")
    cr=sub.add_parser("crew"); cr.add_argument("kind"); cr.add_argument("--risk",default="normal")
    mm=sub.add_parser("remember"); mm.add_argument("project"); mm.add_argument("text"); mm.add_argument("--kind",default="decision")
    rt=sub.add_parser("retrieve"); rt.add_argument("project"); rt.add_argument("query"); rt.add_argument("--k",type=int,default=5)
    cp=sub.add_parser("checkpoint"); cp.add_argument("thread"); cp.add_argument("node"); cp.add_argument("state",help="JSON object")
    rs2=sub.add_parser("resume"); rs2.add_argument("thread")
    gd=sub.add_parser("guard"); gd.add_argument("text")
    ap2=sub.add_parser("approval-payload"); ap2.add_argument("project"); ap2.add_argument("gate"); ap2.add_argument("summary")
    mt=sub.add_parser("metrics"); mt.add_argument("thread")
    args=p.parse_args(argv)
    f=Factory(args.db,Policy.load(args.policy))
    out=None
    if args.cmd=="create": out={"task":f.create(args.title,args.spec,args.repo)}
    elif args.cmd=="plan": out={"plan":f.plan(args.task,args.plan)}
    elif args.cmd=="approve-spec": out={"approval":f.approve_spec(args.task,args.plan)}
    elif args.cmd=="execute": out=f.execute(args.task,args.plan,args.executor)
    elif args.cmd=="verify": out=f.verify(args.task,args.worktree,not args.no_tests)
    elif args.cmd=="approve-review": out={"approval":f.approve_review(args.task,args.summary)}
    elif args.cmd=="draft-pr": out=f.publish_draft(args.task,args.worktree,args.branch,args.title,args.summary,args.execute)
    elif args.cmd=="kill": out={"kill_switch":f.store.kill_switch(args.state=="on")}
    elif args.cmd=="status": out=f.store.get(args.task)
    elif args.cmd=="idea": out=f.idea(args.idea,args.repo,title=args.title)
    elif args.cmd=="approve-prd": out=f.approve_prd(args.project)
    elif args.cmd=="build": out=f.build(args.project,args.executor,args.target)
    elif args.cmd=="qa": out=f.qa(args.repo,not args.no_tests)
    elif args.cmd=="repair": out=f.repair(args.task,args.worktree,args.executor)
    elif args.cmd=="preview": out=f.preview(args.project,args.out)
    elif args.cmd=="report": out=f.report(args.project)
    elif args.cmd=="discover": out=f.discover(args.project,json.loads(args.answers) if args.answers else None,args.interactive)
    elif args.cmd=="research": out=f.research_project(args.project,args.online)
    elif args.cmd=="propose": out=f.propose_project(args.project,args.select.split(",") if args.select else None)
    elif args.cmd=="plan-full": out=f.plan_full(args.project,args.select.split(",") if args.select else None)
    elif args.cmd=="approve-plan": out=f.approve_plan(args.project)
    elif args.cmd=="build-full": out=f.build_full(args.project,args.executor,args.target)
    elif args.cmd=="skills": out=f.skills()
    elif args.cmd=="business-plan": out=f.business_project(args.project)
    elif args.cmd=="crew":
        from .review import route_task; out=route_task(args.kind,args.risk)
    elif args.cmd=="remember": out={"memory":f.agentops().remember(args.project,args.text,args.kind)}
    elif args.cmd=="retrieve": out={"results":f.agentops().retrieve(args.project,args.query,args.k)}
    elif args.cmd=="checkpoint": out=f.agentops().checkpoint(args.thread,args.node,json.loads(args.state))
    elif args.cmd=="resume": out=f.agentops().resume(args.thread)
    elif args.cmd=="guard": out=f.agentops().guard(args.text)
    elif args.cmd=="approval-payload": out=f.agentops().approval_payload(args.project,args.gate,args.summary)
    elif args.cmd=="metrics": out=f.agentops().metrics(args.thread)
    print(json.dumps(out,ensure_ascii=False,indent=2,default=str))

if __name__=="__main__": main()
