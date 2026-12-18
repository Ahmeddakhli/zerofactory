"""Competitor/design research adapters: optional online, honest offline fallback.

Online uses only public zero-cost endpoints (GitHub REST search, DuckDuckGo
HTML) with no keys. Every finding carries a source URL; failures degrade to
curated design patterns explicitly labelled offline/unverified — the factory
never invents competitor facts.
"""
from __future__ import annotations
import html, json, re, urllib.parse, urllib.request

DESIGN_PATTERNS = {
 "clinic":["حجز في 3 خطوات مع تقويم واضح وحالات مواعيد ملونة","بطاقات أطباء بصورة وتخصص وأقرب موعد","تأكيد فوري + تذكير قبل الموعد"],
 "real_estate":["بحث بفلاتر جانبية وخريطة/قائمة","بطاقة عقار بصور وسعر ومواصفات مختصرة","حجز معاينة وطلب تواصل في خطوة واحدة"],
 "ecommerce":["شبكة منتجات بفلاتر وسلة ثابتة","صفحة منتج بصور ومواصفات وCTA واضح","Checkout قصير بخطوات مرقمة"],
 "booking":["تقويم توافر لحظي ومنع تعارض","ملخص حجز ثابت أثناء الإدخال","تأكيد وإلغاء ذاتي"],
 "crm":["Pipeline بصري بمراحل قابلة للسحب","Timeline لكل عميل وتذكيرات متابعة","تقارير تحويل فورية"],
 "education":["مسار تعلم وتقدم بصري","مشغل دروس وقائمة محتوى جانبية","شهادات/اختبارات قصيرة"],
 "restaurant":["قائمة بتصنيفات وصور وأسعار واضحة","سلة وطلب بخطوات قليلة","تتبع حالة الطلب لحظيًا"],
 "generic":["لوحة تحكم ببطاقات مؤشرات","جداول بحث/فلترة/ترقيم","حالات فارغة وأخطاء واضحة"],
}
COMPETITOR_QUERIES = {
 "clinic":"clinic appointment booking software features","real_estate":"real estate CRM listings platform features",
 "ecommerce":"ecommerce platform features checkout","booking":"online booking reservation system features",
 "crm":"CRM pipeline software features","education":"online course platform features",
 "restaurant":"restaurant ordering system features","generic":"business management software features"}

def _fetch(url, timeout=8):
    req=urllib.request.Request(url,headers={"User-Agent":"zerofactory-research/1.0"})
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read().decode("utf-8","replace")

def github_repos(query, fetcher=_fetch, limit=5):
    url="https://api.github.com/search/repositories?"+urllib.parse.urlencode(
        {"q":query+" laravel","sort":"stars","order":"desc","per_page":limit})
    data=json.loads(fetcher(url))
    return [{"name":x["full_name"],"url":x["html_url"],"stars":x.get("stargazers_count",0),
             "description":x.get("description") or "","license":(x.get("license") or {}).get("spdx_id")}
            for x in data.get("items",[])]

def web_results(query, fetcher=_fetch, limit=5):
    url="https://lite.duckduckgo.com/lite/?"+urllib.parse.urlencode({"q":query})
    page=fetcher(url); out=[]
    for href,title in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',page):
        clean=html.unescape(re.sub("<[^>]+>","",title)).strip()
        m=re.search(r'uddg=([^&]+)',html.unescape(href))
        link=urllib.parse.unquote(m.group(1)) if m else html.unescape(href)
        if clean and link.startswith("http") and "duckduckgo.com" not in link and "bing.com/aclick" not in link:
            out.append({"title":clean,"url":link})
        if len(out)>=limit: break
    return out

def research(domain, idea, answers=None, online=False, fetcher=_fetch):
    answers=answers or {}; query=COMPETITOR_QUERIES.get(domain,COMPETITOR_QUERIES["generic"])
    known=[s.strip() for s in re.split(r"[,،\n]",str(answers.get("competitors",""))) if s.strip()]
    result={"domain":domain,"mode":"offline","queries":[query,query+" UI design",idea],
      "known_competitors_from_owner":known,
      "design_patterns":[{"pattern":p,"source":"curated-offline-pattern","verified":False}
                         for p in DESIGN_PATTERNS.get(domain,DESIGN_PATTERNS["generic"])],
      "competitor_sources":[],"github_references":[],"errors":[],
      "note":"Offline patterns are design guidance, not competitor facts. Run --online for sourced research."}
    if online:
        result["mode"]="online"
        ghq={"clinic":"clinic appointment","real_estate":"real estate crm","ecommerce":"ecommerce",
             "booking":"booking reservation","crm":"crm","education":"course platform",
             "restaurant":"restaurant ordering"}.get(domain,"business management")
        for fn,key,q in [(web_results,"competitor_sources",query),(web_results,"design_sources",query+" UI UX design"),
                         (github_repos,"github_references",ghq)]:
            try: result[key]=fn(q,fetcher=fetcher)
            except Exception as e: result["errors"].append(f"{key}: {type(e).__name__}: {e}")
        if result["errors"] and not result["competitor_sources"]:
            result["mode"]="online-failed-offline-fallback"
    return result
