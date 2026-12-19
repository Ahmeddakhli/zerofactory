"""Interactive Arabic RTL product preview generator.

The preview is a single self-contained HTML file: no network, fonts, images,
or build step. Clinic ideas get a working booking flow and dashboard; other
domains get an interactive operations dashboard using their PRD features.
Demo data is clearly labelled and state stays in memory only.
"""
from __future__ import annotations

import html
import json


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def preview_html(prd) -> str:
    title = html.escape(prd.title)
    idea = html.escape(prd.idea)
    features = list(prd.features or [])
    feature_items = "".join(f"<li>{html.escape(str(f))}</li>" for f in features)
    config = _json({
        "title": prd.title,
        "domain": prd.domain,
        "features": features,
    })
    clinic = prd.domain in {"clinic", "booking"}
    heading = "احجز موعدك في دقيقة" if clinic else "لوحة تشغيل المنتج"
    intro = (
        "اختر الخدمة والطبيب والموعد المناسب، ثم أكد الحجز وشاهده فورًا في لوحة الإدارة."
        if clinic else
        "جرّب إضافة عنصر، البحث، وتغيير الحالة من لوحة عربية تفاعلية."
    )
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — معاينة تفاعلية</title>
<style>
:root{{--ink:#102a43;--muted:#52606d;--brand:#087f8c;--brand2:#0b5563;--bg:#eef6f7;--card:#fff;--line:#d9e6e8;--ok:#137547;--warn:#9a6700;--danger:#b42318}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,'Segoe UI',Tahoma,Arial,sans-serif;background:var(--bg);color:var(--ink);font-size:17px;line-height:1.65}}
a{{color:var(--brand2)}}.skip{{position:absolute;right:-9999px}}.skip:focus{{right:12px;top:12px;background:#fff;padding:8px;z-index:5}}
header{{background:linear-gradient(135deg,#073b4c,#087f8c);color:#fff;padding:34px 20px}}
.wrap{{max-width:1180px;margin:auto}}header h1{{font-size:clamp(30px,5vw,52px);line-height:1.25;margin:6px 0}}
.eyebrow{{font-weight:800;letter-spacing:.02em}}.lead{{max-width:780px;font-size:20px}}
nav{{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px}}nav button,.btn{{border:0;border-radius:12px;padding:12px 20px;font:inherit;font-weight:800;cursor:pointer}}
nav button{{background:rgba(255,255,255,.16);color:#fff;border:1px solid rgba(255,255,255,.45)}}nav button[aria-selected=true]{{background:#fff;color:#073b4c}}
main{{max-width:1180px;margin:auto;padding:24px 16px 48px}}.grid{{display:grid;grid-template-columns:repeat(12,1fr);gap:18px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;box-shadow:0 8px 24px rgba(7,59,76,.07)}}
.span7{{grid-column:span 7}}.span5{{grid-column:span 5}}.span12{{grid-column:span 12}}
h2{{margin-top:0;font-size:28px}}h3{{margin-bottom:8px}}.muted{{color:var(--muted)}}.notice{{background:#fff8db;border:1px solid #f0d36b;border-radius:12px;padding:12px 16px}}
label{{display:block;font-weight:750;margin:14px 0 6px}}input,select,textarea{{width:100%;padding:12px;border:1px solid #aebfca;border-radius:12px;font:inherit;background:#fff;color:var(--ink)}}
input:focus,select:focus,textarea:focus,button:focus-visible{{outline:3px solid #ffd166;outline-offset:2px}}
.slots{{display:flex;flex-wrap:wrap;gap:9px}}.slot{{border:1px solid #8fb8be;background:#f4fbfb;color:var(--ink);border-radius:999px;padding:9px 16px;font:inherit;cursor:pointer}}
.slot[aria-pressed=true]{{background:var(--brand);color:#fff;border-color:var(--brand)}}.slot:disabled{{opacity:.45;cursor:not-allowed;text-decoration:line-through}}
.btn{{background:var(--brand);color:#fff;margin-top:18px}}.btn:hover{{background:var(--brand2)}}.btn.secondary{{background:#e6f2f3;color:var(--brand2)}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.stat{{background:#f4fbfb;border-radius:14px;padding:16px}}.stat b{{display:block;font-size:32px;color:var(--brand2)}}
.tablewrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;min-width:680px}}th,td{{padding:12px;border-bottom:1px solid var(--line);text-align:right;vertical-align:top}}th{{background:#f4fbfb}}
.badge{{display:inline-block;border-radius:999px;padding:2px 10px;font-weight:750;background:#e8f5ee;color:var(--ok)}}.badge.pending{{background:#fff3cd;color:var(--warn)}}.badge.cancelled{{background:#fdecea;color:var(--danger)}}
.rowactions button{{border:1px solid var(--line);background:#fff;border-radius:9px;padding:6px 10px;font:inherit;cursor:pointer;margin:2px}}
.success{{display:none;background:#e8f5ee;border:1px solid #9bd3ae;border-radius:14px;padding:16px;margin-top:16px}}.success.show{{display:block}}
.features{{columns:2;padding-right:22px}}.hidden{{display:none!important}}footer{{padding:24px;text-align:center;color:var(--muted)}}
@media(max-width:820px){{.span7,.span5{{grid-column:span 12}}.stats{{grid-template-columns:repeat(2,1fr)}}.features{{columns:1}}main{{padding:16px 10px 36px}}.card{{padding:17px}}}}
</style>
</head>
<body>
<a class="skip" href="#main">تخطي إلى المحتوى</a>
<header><div class="wrap">
<div class="eyebrow">معاينة تفاعلية من zerofactory</div>
<h1>{title}</h1><p class="lead">{intro}</p><p>{idea}</p>
<nav aria-label="أقسام المعاينة">
<button type="button" data-view="booking" aria-selected="true">الحجز</button>
<button type="button" data-view="dashboard" aria-selected="false">لوحة الإدارة</button>
<button type="button" data-view="features" aria-selected="false">المميزات</button>
</nav></div></header>
<main id="main">
<section id="view-booking" class="grid">
<div class="card span7">
<h2>{heading}</h2>
<p class="notice">بيانات تجريبية للمعاينة فقط، ولا يتم إرسال أو حفظ أي بيانات خارج هذه الصفحة.</p>
<form id="booking-form">
<label for="patient">اسم العميل</label>
<input id="patient" name="patient" required autocomplete="name" placeholder="مثال: سارة محمد">
<label for="phone">رقم الهاتف</label>
<input id="phone" name="phone" required inputmode="tel" autocomplete="tel" placeholder="01xxxxxxxxx">
<label for="service">الخدمة</label>
<select id="service" name="service">
<option>كشف أسنان</option><option>تنظيف وتلميع</option><option>تقويم الأسنان</option><option>زراعة الأسنان</option>
</select>
<label for="doctor">الطبيب</label>
<select id="doctor" name="doctor">
<option>د. أحمد سامي</option><option>د. مريم خالد</option><option>د. عمر حسن</option>
</select>
<label for="date">التاريخ</label>
<input id="date" name="date" type="date" required>
<label>المواعيد المتاحة</label>
<div class="slots" id="slots" role="group" aria-label="اختيار الموعد"></div>
<label for="notes">ملاحظات اختيارية</label>
<textarea id="notes" name="notes" rows="3" placeholder="اكتب أي تفاصيل مهمة"></textarea>
<button class="btn" type="submit">تأكيد الحجز التجريبي</button>
<div id="success" class="success" role="status" aria-live="polite"></div>
</form>
</div>
<aside class="card span5">
<h2>ملخص اليوم</h2>
<div class="stats">
<div class="stat"><b id="stat-total">0</b>كل المواعيد</div>
<div class="stat"><b id="stat-confirmed">0</b>مؤكد</div>
<div class="stat"><b id="stat-pending">0</b>قيد المراجعة</div>
<div class="stat"><b id="stat-available">0</b>مواعيد متاحة</div>
</div>
<h3>أقرب المواعيد</h3><div id="upcoming"></div>
</aside>
</section>

<section id="view-dashboard" class="grid hidden">
<div class="card span12">
<h2>لوحة إدارة المواعيد</h2>
<label for="search">بحث بالاسم أو الخدمة أو الطبيب</label>
<input id="search" type="search" placeholder="ابحث هنا...">
<div class="tablewrap"><table>
<thead><tr><th>العميل</th><th>الخدمة</th><th>الطبيب</th><th>الموعد</th><th>الحالة</th><th>إجراءات</th></tr></thead>
<tbody id="appointments"></tbody>
</table></div>
<p id="empty" class="muted hidden">لا توجد نتائج مطابقة.</p>
</div>
</section>

<section id="view-features" class="grid hidden">
<div class="card span12"><h2>مميزات النسخة الأولى</h2><ul class="features">{feature_items}</ul>
<p class="muted">هذه المعاينة توضح تجربة الاستخدام فقط؛ التنفيذ الإنتاجي يحتاج Laravel وقاعدة بيانات ومصادقة واختبارات.</p></div>
</section>
</main>
<footer>zerofactory — معاينة محلية بتكلفة صفرية، والدمج والنشر بقرار بشري دائمًا.</footer>
<script>
const config={config};
const slotTimes=["09:00","10:00","11:00","12:00","13:00","15:00","16:00","17:00"];
let selectedSlot="";
let appointments=[
 {{id:1,patient:"نور الدين علي",phone:"01000000001",service:"كشف أسنان",doctor:"د. أحمد سامي",date:"اليوم",time:"10:00",status:"confirmed"}},
 {{id:2,patient:"هبة محمود",phone:"01000000002",service:"تنظيف وتلميع",doctor:"د. مريم خالد",date:"اليوم",time:"12:00",status:"pending"}},
 {{id:3,patient:"كريم وليد",phone:"01000000003",service:"تقويم الأسنان",doctor:"د. عمر حسن",date:"غدًا",time:"15:00",status:"confirmed"}}
];
const $=id=>document.getElementById(id);
const statusText={{confirmed:"مؤكد",pending:"قيد المراجعة",cancelled:"ملغي"}};
function bookedTimes(){{
 const doctor=$("doctor").value,date=$("date").value;
 return new Set(appointments.filter(a=>a.doctor===doctor&&a.date===date&&a.status!=="cancelled").map(a=>a.time));
}}
function renderSlots(){{
 const booked=bookedTimes();selectedSlot="";
 $("slots").innerHTML=slotTimes.map(t=>`<button type="button" class="slot" data-time="${{t}}" aria-pressed="false" ${{booked.has(t)?"disabled":""}}>${{t}}</button>`).join("");
 document.querySelectorAll(".slot:not(:disabled)").forEach(btn=>btn.addEventListener("click",()=>{{
  selectedSlot=btn.dataset.time;
  document.querySelectorAll(".slot").forEach(x=>x.setAttribute("aria-pressed",x===btn?"true":"false"));
 }}));
 $("stat-available").textContent=slotTimes.length-booked.size;
}}
function render(){{
 $("stat-total").textContent=appointments.length;
 $("stat-confirmed").textContent=appointments.filter(a=>a.status==="confirmed").length;
 $("stat-pending").textContent=appointments.filter(a=>a.status==="pending").length;
 $("upcoming").innerHTML=appointments.filter(a=>a.status!=="cancelled").slice(0,4)
  .map(a=>`<p><strong>${{escapeHtml(a.patient)}}</strong><br><span class="muted">${{escapeHtml(a.service)}} — ${{escapeHtml(a.date)}} ${{escapeHtml(a.time)}}</span></p>`).join("");
 const q=$("search").value.trim().toLowerCase();
 const rows=appointments.filter(a=>!q||[a.patient,a.service,a.doctor].join(" ").toLowerCase().includes(q));
 $("appointments").innerHTML=rows.map(a=>`<tr><td><strong>${{escapeHtml(a.patient)}}</strong><br><span class="muted">${{escapeHtml(a.phone)}}</span></td>
 <td>${{escapeHtml(a.service)}}</td><td>${{escapeHtml(a.doctor)}}</td><td>${{escapeHtml(a.date)}}<br>${{escapeHtml(a.time)}}</td>
 <td><span class="badge ${{a.status}}">${{statusText[a.status]}}</span></td>
 <td class="rowactions"><button type="button" data-action="confirm" data-id="${{a.id}}">تأكيد</button>
 <button type="button" data-action="cancel" data-id="${{a.id}}">إلغاء</button></td></tr>`).join("");
 $("empty").classList.toggle("hidden",rows.length>0);
 document.querySelectorAll("[data-action]").forEach(btn=>btn.addEventListener("click",()=>{{
  const item=appointments.find(a=>a.id===Number(btn.dataset.id));
  if(item) item.status=btn.dataset.action==="confirm"?"confirmed":"cancelled";
  render();renderSlots();
 }}));
}}
function escapeHtml(value){{const div=document.createElement("div");div.textContent=String(value);return div.innerHTML;}}
document.querySelectorAll("nav button").forEach(btn=>btn.addEventListener("click",()=>{{
 document.querySelectorAll("nav button").forEach(x=>x.setAttribute("aria-selected",x===btn?"true":"false"));
 ["booking","dashboard","features"].forEach(name=>$("view-"+name).classList.toggle("hidden",name!==btn.dataset.view));
}}));
$("doctor").addEventListener("change",renderSlots);
$("date").addEventListener("change",renderSlots);
$("search").addEventListener("input",render);
$("booking-form").addEventListener("submit",event=>{{
 event.preventDefault();
 if(!selectedSlot){{$("success").textContent="اختر موعدًا متاحًا أولًا.";$("success").classList.add("show");return;}}
 const item={{id:Date.now(),patient:$("patient").value.trim(),phone:$("phone").value.trim(),
 service:$("service").value,doctor:$("doctor").value,date:$("date").value,time:selectedSlot,status:"pending"}};
 appointments.unshift(item);render();renderSlots();
 $("success").innerHTML=`<strong>تم استلام الحجز التجريبي.</strong><br>${{escapeHtml(item.patient)}} — ${{escapeHtml(item.service)}} مع ${{escapeHtml(item.doctor)}} في ${{escapeHtml(item.date)}} الساعة ${{escapeHtml(item.time)}}. الحالة: قيد المراجعة.`;
 $("success").classList.add("show");event.target.reset();setDefaultDate();renderSlots();
}});
function setDefaultDate(){{const d=new Date();d.setDate(d.getDate()+1);$("date").value=d.toISOString().slice(0,10);}}
setDefaultDate();render();renderSlots();
</script>
</body></html>
"""
