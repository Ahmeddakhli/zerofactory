"""Feature proposals scored by impact/effort/risk/confidence (RICE-inspired)."""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass
class Proposal:
    key:str; title:str; why:str; impact:int; effort:int; risk:int; confidence:int; phase:str="v1"
    @property
    def score(self): return round((self.impact*self.confidence)/max(1,self.effort+self.risk),2)
    def to_dict(self): d=asdict(self); d["score"]=self.score; return d

BASE=[
 ("whatsapp-confirmation","تأكيد وتذكير واتساب","يقلل الغياب ويرفع الثقة",5,2,2,4),
 ("admin-analytics","تحليلات إدارة فورية","قرارات مبنية على أرقام",4,2,1,5),
 ("advanced-search","بحث وفلترة متقدمة","وصول أسرع للهدف",4,2,1,5),
 ("online-payment","دفع إلكتروني","تحصيل فوري وتقليل إلغاء",5,3,3,4),
 ("reviews","تقييمات ومراجعات","ثقة اجتماعية وتحويل أعلى",4,2,2,4),
 ("loyalty","نقاط ولاء/كوبونات","عودة العميل",3,3,2,3),
 ("multi-branch","دعم فروع متعددة","قابلية توسع",4,4,3,3),
 ("api","API للتكاملات","ربط أنظمة خارجية",3,3,2,4),
 ("audit-log","سجل تدقيق","أمان ومساءلة",3,1,1,5),
 ("export","تصدير Excel/PDF","تقارير تشغيلية",3,1,1,5),
]
DOMAIN_EXTRA={
 "clinic":[("medical-history","سجل طبي مختصر","استمرارية رعاية",4,3,3,4),("queue","إدارة انتظار","تنظيم اليوم",4,2,2,4)],
 "real_estate":[("map-search","بحث بالخريطة","اكتشاف أسرع",5,3,2,4),("virtual-tour","جولة افتراضية","تأهيل قبل المعاينة",3,4,2,3)],
 "ecommerce":[("abandoned-cart","استرداد سلة متروكة","مبيعات إضافية",5,2,2,4),("wishlist","قائمة أمنيات","عودة للشراء",3,1,1,5)],
 "crm":[("auto-followup","متابعة تلقائية","لا عميل يضيع",5,2,2,4),("lead-scoring","تقييم العملاء المحتملين","أولوية مبيعات",4,3,2,3)],
 "education":[("quizzes","اختبارات قصيرة","قياس تعلم",4,2,1,5),("certificates","شهادات","تحفيز إكمال",3,2,1,4)],
 "restaurant":[("live-tracking","تتبع طلب لحظي","طمأنينة العميل",5,3,2,4),("table-qr","طلب QR للطاولة","سرعة خدمة",4,2,2,4)],
 "booking":[("waitlist","قائمة انتظار","ملء الإلغاءات",4,2,1,4),("dynamic-pricing","تسعير موسمي","تعظيم إيراد",4,3,3,3)],
}

def propose(domain, research=None, answers=None):
    items=[Proposal(*x) for x in BASE+DOMAIN_EXTRA.get(domain,[])]
    text=str((answers or {}).get("features_must","")).lower()
    for p in items:
        if any(w in text for w in p.title.split()[:1]): p.confidence=min(5,p.confidence+1)
    ranked=sorted(items,key=lambda p:p.score,reverse=True)
    for p in ranked: p.phase="v1" if p.score>=4 else ("v1.1" if p.score>=2.5 else "later")
    return [p.to_dict() for p in ranked]

def select(proposals, keys=None, min_score=4.0):
    if keys: chosen=[p for p in proposals if p["key"] in set(keys)]
    else: chosen=[p for p in proposals if p["score"]>=min_score]
    return chosen
