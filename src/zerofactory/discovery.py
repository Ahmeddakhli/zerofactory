"""Interactive discovery: ask every material detail before planning.

Original deterministic implementation inspired by grill-me/BMAD/Spec Kit
questioning patterns. No model or network required; answers are structured,
follow-ups are triggered by content, and completeness is measurable.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Question:
    key: str; category: str; prompt: str; required: bool = True; hint: str = ""
    def to_dict(self): return asdict(self)

QUESTIONS = [
 Question("problem","product","ما المشكلة الأساسية التي يحلها المنتج؟ ولمن؟"),
 Question("audience","product","من المستخدمون الأساسيون؟ اذكر الشرائح والأعداد التقريبية إن عرفتها."),
 Question("roles","product","ما الأدوار والصلاحيات لكل دور؟"),
 Question("core_transaction","product","ما العملية الأساسية التي يجب ألا تضيع أبدًا (حجز/طلب/دفع/تسجيل...)؟"),
 Question("workflow","product","صف رحلة المستخدم خطوة بخطوة من الدخول حتى إتمام العملية."),
 Question("features_must","scope","ما المميزات الإلزامية في النسخة الأولى؟"),
 Question("features_later","scope","ما المميزات المؤجلة أو خارج النطاق؟"),
 Question("data_entities","data","ما الكيانات والبيانات الأساسية والعلاقات بينها؟"),
 Question("data_import","data","هل توجد بيانات حالية للاستيراد؟ من أين وبأي صيغة؟",False),
 Question("payments","business","هل توجد مدفوعات؟ ما الطرق والعملة وسياسة الإلغاء/الاسترداد؟"),
 Question("pricing","business","كيف سيكسب المنتج؟ اشتراك/عمولة/بيع مباشر/مجاني؟"),
 Question("notifications","operations","ما الإشعارات المطلوبة (واتساب/بريد/SMS) وعلى أي أحداث؟"),
 Question("integrations","operations","ما التكاملات الخارجية المطلوبة؟"),
 Question("admin_reports","operations","ما تقارير ولوحات الإدارة المطلوبة؟"),
 Question("languages","experience","العربية RTL فقط أم الإنجليزية أم ثنائي اللغة؟"),
 Question("design_brand","experience","ما الهوية والألوان والأسلوب البصري المفضل؟ اذكر أمثلة تعجبك."),
 Question("competitors","market","من المنافسون أو البدائل الحالية؟ ما الذي يعجبك/يضايقك فيها؟"),
 Question("differentiator","market","ما الميزة التي ستجعل المستخدم يختارك بدل المنافس؟"),
 Question("platforms","technical","ويب متجاوب فقط أم تطبيق موبايل أيضًا؟"),
 Question("security_privacy","technical","ما متطلبات الخصوصية والأمان والبيانات الحساسة؟"),
 Question("scale","technical","حجم الاستخدام المتوقع: مستخدمون وعمليات يوميًا؟"),
 Question("constraints","delivery","ما القيود: ميزانية، استضافة، تقنيات مفروضة، موعد إطلاق؟"),
 Question("success_metric","delivery","ما رقم النجاح القابل للقياس بعد 30 يومًا؟"),
 Question("risks","delivery","ما أكبر المخاطر أو الأمور غير المؤكدة؟"),
 Question("economic_signal","validation","ما الدليل الاقتصادي الحالي؟ مقابلات/استبيان/حجوزات/عميل دفع أو مستعد يدفع؟ اكتب الأرقام.",False),
 Question("distribution_channel","validation","أين يوجد العميل فعلًا؟ قناة واحدة للوصول والمحتوى والبيع.",False),
]

FOLLOWUPS = [
 ("payments", ("paymob","tabby","tamara","stripe","فيزا","بطاقة"), Question("payment_gateway_details","business","اذكر بوابة الدفع وحساب التاجر ومتطلبات الاختبار/الويبهوك.")),
 ("notifications", ("واتساب","whatsapp"), Question("whatsapp_details","operations","واتساب: رقم رسمي؟ قوالب معتمدة؟ تأكيد فقط أم محادثة كاملة؟")),
 ("platforms", ("موبايل","android","ios","تطبيق"), Question("mobile_details","technical","الموبايل: Android/iOS؟ نشر متاجر؟ إشعارات Push؟")),
 ("data_import", ("excel","csv","إكسل"), Question("import_details","data","ارفع/صف أعمدة ملف الاستيراد وقواعد تنظيف التكرار.")),
]

def next_questions(answers: dict) -> list[Question]:
    out=[q for q in QUESTIONS if q.key not in answers or not str(answers[q.key]).strip()]
    for key, needles, q in FOLLOWUPS:
        val=str(answers.get(key,"")).lower()
        if any(n in val for n in needles) and q.key not in answers: out.append(q)
    return out

def completeness(answers: dict) -> dict:
    required=[q for q in QUESTIONS if q.required]
    done=[q.key for q in required if str(answers.get(q.key,"")).strip()]
    return {"answered":len(done),"required":len(required),
            "percent":round(100*len(done)/len(required)) if required else 100,
            "missing":[q.key for q in required if q.key not in done],
            "ready_for_research":len(done)>=8,"ready_for_full_plan":len(done)==len(required)}

def run_interactive(answers=None, input_fn=input, output_fn=print):
    answers=dict(answers or {})
    while True:
        pending=next_questions(answers)
        if not pending: break
        q=pending[0]
        output_fn(f"[{q.category}] {q.prompt}" + (" (اختياري، Enter للتخطي)" if not q.required else ""))
        value=input_fn("> ").strip()
        if value: answers[q.key]=value
        elif not q.required: answers[q.key]="(skipped)"
        else: output_fn("الإجابة مطلوبة للخطة الكاملة؛ اكتب افتراضًا مؤقتًا إن لم تعرف.")
    return {"answers":answers,"completeness":completeness(answers)}
