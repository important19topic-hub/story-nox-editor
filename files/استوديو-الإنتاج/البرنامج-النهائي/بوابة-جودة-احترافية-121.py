#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QUALITY121 — بوابة جودة احترافية بأسلوب المستخدم (Story Nox).

وُلدت من حكم المستخدم «سئ جدا» على نسخة مزخرفة اجتازت proof آليًا:
proof يقيس سلامة الملف، وهذه البوابة تقيس قرارات المونتاج نفسها قبل
الرندر/التسليم: لا شريط تقدم، لا وميض، لا بان مستمر، كابشن متفرق،
أحمر لكلمة صدمة واحدة، زوم/اهتزاز عند الكلمة المهمة فقط، لا صمت
داخلي طويل، لا موسيقى/هواء مستمر، ضربة في وقفة الراوي بعد تصعيد
وفاصل قصير، خلفية Blur مع عزل الراوي ككتلة واحدة.

تدقيق فقط: لا تطبيق آلي، لا قص، لا نشر. كل مخالفة ترجع لصاحبها
بالاسم والوظيفة وموضعها بالثانية، والحكم النهائي للمستخدم بصريًا.
"""
import hashlib, json, sys

CRITERIA = {
    "hook_max_words": 7,
    "short_first_surprise_max_s": 15.0,
    "caption_max_per_minute": 6.0,
    "caption_max_coverage_ratio": 0.40,
    "caption_max_words": 7,
    "red_max_words_per_caption": 1,
    "silence_max_s": 0.5,
    "freeze_max_s": 0.34,
    "zoom_max_speed_pct_s": 12.0,
    "shake_max_per_minute": 2.0,
    "hit_min_escalation_s": 0.4,
    "hit_gap_range_s": [0.08, 0.6],
    "pass_score": 8.5,
    "blur_sigma_max": 35.0,
    "blur_transition_max_s": 1.2,
}
BLUR_PURPOSES = {
    "subject-separation": "فصل الشخصية عن الخلفية وتركيز العين عليها",
    "hide-distraction": "إخفاء عنصر مشتت محدد في الخلفية",
    "depth": "عمق ميدان/مسافة بين الشخصية والخلفية",
    "focus-pull": "نقل تركيز مقصود بين مستويين",
    "transition": "انتقال قصير بين مشهدين",
    "privacy": "إخفاء معلومة/شعار محدد",
}
OWNERS = {
    "editor": "محرر نوكس — الإيجنت المحرر",
    "motion": "محرّك نوكس — الموشن",
    "audio": "صدى نوكس — الصوت",
    "caption": "خطّاط نوكس — الكابشن/الفونت",
    "color": "ملوّن نوكس — التلوين",
    "qc": "فاحص نوكس — QC/proof",
    "writer": "حكّاء نوكس — الكاتب",
}

def criteria_fingerprint():
    return hashlib.sha256(json.dumps(
        CRITERIA, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def _v(rule, owner, severity, position_s, detail, fix, deduction):
    return {"rule": rule, "owner": OWNERS[owner], "severity": severity,
            "position_s": position_s, "detail": detail, "fix": fix,
            "deduction": deduction, "applied": False,
            "status": "pending_human_approval"}

def audit(plan):
    if not isinstance(plan, dict):
        raise ValueError("خطة المونتاج يجب أن تكون كائن JSON")
    dur = float(plan.get("duration_s") or 0)
    if dur <= 0:
        raise ValueError("duration_s مطلوبة وأكبر من صفر")
    kind = plan.get("kind", "short")
    fx = plan.get("effects") or {}
    au = plan.get("audio") or {}
    bg = plan.get("background") or {}
    caps = plan.get("captions") or []
    shock = set(plan.get("shock_words") or [])
    out = []
    # 1) زخرفة مرفوضة بحكم المستخدم
    if fx.get("progress_bar"):
        out.append(_v("no-progress-bar", "motion", "reject", 0.0,
                      "شريط تقدم طوال الفيديو", "احذفه نهائيًا", 1.5))
    if int(fx.get("flash_count") or 0) > 0:
        out.append(_v("no-flash", "motion", "reject", None,
                      f"وميض سطوع ×{fx['flash_count']}", "احذف الوميض", 1.0))
    if fx.get("continuous_pan"):
        out.append(_v("no-continuous-pan", "motion", "reject", None,
                      "بان/انزلاق مستمر يزحم الإطار",
                      "إطار ثابت وزوم خفيف عند كلمة مهمة فقط", 1.0))
    if fx.get("vignette") or fx.get("blue_tint"):
        out.append(_v("no-heavy-grade", "color", "reject", None,
                      "فينييت/برودة زرقاء ثقيلة",
                      "تلوين خفيف ستايل واحد", 0.8))
    # 2) خطاف ومفاجأة
    hook = plan.get("hook") or {}
    words = len(str(hook.get("text", "")).split())
    if words == 0:
        out.append(_v("hook-required", "writer", "reject", 0.0,
                      "لا خطاف من قلب القصة", "خطاف ≤7 كلمات بلا حرق", 1.2))
    elif words > CRITERIA["hook_max_words"]:
        out.append(_v("hook-max-words", "writer", "reject", hook.get("at_s", 0.0),
                      f"الخطاف {words} كلمة > 7", "اختصره لسبع كلمات", 0.8))
    if kind == "short":
        fs = plan.get("first_surprise_s")
        if fs is None or float(fs) > CRITERIA["short_first_surprise_max_s"]:
            out.append(_v("first-surprise-15s", "editor", "reject", fs,
                          "أول مفاجأة بعد 15 ثانية أو غير معلنة",
                          "ابدأ من قلب الحدث", 1.0))
    # 3) كابشن متفرق
    per_min = len(caps) / (dur / 60.0)
    if per_min > CRITERIA["caption_max_per_minute"]:
        out.append(_v("caption-density", "caption", "reject", None,
                      f"{per_min:.1f} كابشن/دقيقة > 6 — أغلب الفيديو بلا كابشن",
                      "أبقِ نصوص الصدمة فقط", 1.0))
    coverage = sum(max(0.0, float(c.get("end", 0)) - float(c.get("start", 0)))
                   for c in caps) / dur
    if coverage > CRITERIA["caption_max_coverage_ratio"]:
        out.append(_v("caption-coverage", "caption", "reject", None,
                      f"الكابشن يغطي {coverage:.0%} من المدة > 40%",
                      "قصّر/احذف الكابشن العادي", 0.8))
    for c in caps:
        n = len(str(c.get("text", "")).split())
        if n > CRITERIA["caption_max_words"]:
            out.append(_v("caption-max-words", "caption", "warn",
                          c.get("start"), f"كابشن {n} كلمات",
                          "اختصره", 0.3))
        red = c.get("red_words") or []
        if len(red) > CRITERIA["red_max_words_per_caption"]:
            out.append(_v("red-one-word", "caption", "reject", c.get("start"),
                          f"أحمر على {len(red)} كلمات في كابشن واحد",
                          "الأحمر لكلمة صدمة واحدة فقط", 0.6))
    # 4) إيقاع: صمت/تجميد داخلي
    for s in plan.get("silences") or []:
        length = float(s.get("end", 0)) - float(s.get("start", 0))
        if length > CRITERIA["silence_max_s"] and not s.get("intentional_pause"):
            out.append(_v("silence-max", "editor", "reject", s.get("start"),
                          f"صمت داخلي {length:.2f}ث > 0.5ث",
                          "اقصص السكتة وأبقِ وقفة مقصودة قصيرة فقط", 0.7))
    for s in plan.get("freeze_gaps") or []:
        length = float(s.get("end", 0)) - float(s.get("start", 0))
        if length > CRITERIA["freeze_max_s"]:
            out.append(_v("freeze-max", "editor", "reject", s.get("start"),
                          f"فاصل تجميد {length:.2f}ث",
                          "نسخة متصلة بلا فواصل تجميد", 0.7))
    # 5) حركة عند كلمة مهمة فقط
    for z in fx.get("zoom") or []:
        if shock and z.get("word") not in shock:
            out.append(_v("zoom-shock-only", "motion", "reject", z.get("at"),
                          f"زوم عند «{z.get('word')}» ليست كلمة صدمة معلنة",
                          "زوم عند الكلمة المهمة فقط", 0.6))
        if float(z.get("speed_pct_s") or 0) > CRITERIA["zoom_max_speed_pct_s"]:
            out.append(_v("zoom-speed", "motion", "reject", z.get("at"),
                          f"سرعة زوم {z['speed_pct_s']}%/ث > 12",
                          "خفف الزوم", 0.6))
    shakes = fx.get("shake") or []
    if len(shakes) / (dur / 60.0) > CRITERIA["shake_max_per_minute"]:
        out.append(_v("shake-density", "motion", "reject", None,
                      "اهتزاز متكرر أكثر من مرتين/دقيقة",
                      "اهتزاز قصير عند الصدمة فقط", 0.8))
    for sh in shakes:
        if shock and sh.get("word") not in shock:
            out.append(_v("shake-shock-only", "motion", "reject", sh.get("at"),
                          f"اهتزاز عند «{sh.get('word')}» بلا صدمة",
                          "احذفه", 0.6))
    # 6) صوت حسب الحدث
    if au.get("music"):
        out.append(_v("no-music", "audio", "reject", None,
                      "موسيقى تحت السرد", "احذفها؛ صوت حسب الحدث فقط", 1.0))
    if au.get("continuous_air"):
        out.append(_v("no-continuous-air", "audio", "reject", None,
                      "طبقة هواء مستمرة", "احذفها", 0.8))
    speech = au.get("speech") or []
    for h in au.get("hits") or []:
        at = float(h.get("at", 0))
        over = any(float(s.get("start", 0)) <= at < float(s.get("end", 0))
                   for s in speech)
        if over or not h.get("in_pause"):
            out.append(_v("hit-in-pause", "audio", "reject", at,
                          "ضربة فوق كلام الراوي لا في وقفته",
                          "انقلها لوقفة الراوي", 0.9))
        esc = float(h.get("escalation_before_s") or 0)
        gap = float(h.get("gap_before_s") or 0)
        lo, hi = CRITERIA["hit_gap_range_s"]
        if esc < CRITERIA["hit_min_escalation_s"] or not (lo <= gap <= hi):
            out.append(_v("hit-pattern", "audio", "warn", at,
                          "ضربة بلا تصعيد ثم فاصل قصير قبلها",
                          "تصعيد ← فاصل 0.08–0.6ث ← ضربة", 0.4))
    # 7) عزل/Blur بوظيفة محددة — لا تغبيش بلا وظيفة أو شيء محدد
    blurs = bg.get("blurs") or plan.get("blurs") or []
    if bg.get("blur") and not blurs:
        out.append(_v("blur-purpose-required", "motion", "reject", None,
                      "Blur معلن بلا وظيفة مسماة وموضع وسبب",
                      "سمِّ الوظيفة والموضع والسبب والقوة لكل Blur", 1.0))
    for b in blurs:
        purpose = b.get("purpose")
        pos = b.get("start", b.get("at"))
        if purpose not in BLUR_PURPOSES:
            out.append(_v("blur-purpose-required", "motion", "reject", pos,
                          f"Blur بوظيفة غير مسماة/زخرفية: {purpose!r}",
                          "وظيفة من: " + "، ".join(BLUR_PURPOSES), 1.0))
        if pos is None and not b.get("region"):
            out.append(_v("blur-position-required", "motion", "reject", None,
                          "Blur بلا موضع زمني أو منطقة محددة",
                          "حدد start/end أو region", 0.7))
        if not str(b.get("reason") or "").strip():
            out.append(_v("blur-reason-required", "motion", "reject", pos,
                          "Blur بلا سبب يخدم القصة",
                          "اكتب العنصر المشتت/العمق/التركيز المقصود", 0.7))
        if b.get("target") in ("subject", "narrator", "person", "الشخصية"):
            out.append(_v("blur-subject-forbidden", "motion", "reject", pos,
                          "Blur على الشخصية نفسها",
                          "الشخصية حادة؛ التغبيش على الخلفية فقط", 1.0))
        if (b.get("vignette") or b.get("edge_blur") or b.get("frame_edges")
                or b.get("region") in ("edges", "frame-edges", "أطراف", "أطراف-الإطار")
                or b.get("target") in ("edges", "frame-edges", "أطراف")):
            out.append(_v("blur-edge-vignette-forbidden", "color", "reject", pos,
                          "فينييت/تغبيش أطراف يدخل للداخل",
                          "عمق ميدان كاميرا: شخصية حادة كاملة وخلفية فقط خارج التركيز بتدرج عمق، بلا تعتيم أو تغبيش أطراف", 1.0))
        sigma = float(b.get("sigma") or 0)
        if sigma <= 0 or sigma > CRITERIA["blur_sigma_max"]:
            out.append(_v("blur-sigma-range", "color", "reject", pos,
                          f"قوة Blur sigma={sigma} خارج 0–35",
                          "ابدأ 12–24 عند 1080p واضبط بالعمق لا بالمبالغة", 0.6))
        if purpose in ("transition", "focus-pull"):
            length = float(b.get("end", pos or 0)) - float(pos or 0)
            if length <= 0 or length > CRITERIA["blur_transition_max_s"]:
                out.append(_v("blur-transition-duration", "motion", "reject", pos,
                              f"Blur انتقال/تركيز مدته {length:.2f}ث",
                              "انتقال قصير ≤1.2ث ثم حدة", 0.6))
    if plan.get("narrator_isolation_required", True):
        if not bg.get("blur") and not blurs:
            out.append(_v("background-blur", "color", "reject", None,
                          "خلفية حادة بلا Blur بوظيفة",
                          "خلفية Blur بوظيفة فصل/إخفاء مشتت معلنة", 0.8))
        if not bg.get("isolation"):
            out.append(_v("narrator-isolation", "motion", "warn", None,
                          "لا عزل معلن للراوي ككتلة واحدة",
                          "Alpha Matte/قناع متتبع للراوي مع ما يستند عليه", 0.4))
    score = max(0.0, round(10.0 - sum(v["deduction"] for v in out), 2))
    rejects = [v for v in out if v["severity"] == "reject"]
    passed = not rejects and score >= CRITERIA["pass_score"]
    by_owner = {}
    for v in out:
        by_owner.setdefault(v["owner"], []).append(v["rule"])
    return {
        "gate": "QUALITY121-professional-style",
        "criteria_fingerprint_sha256": criteria_fingerprint(),
        "score": score, "pass_score": CRITERIA["pass_score"],
        "verdict": "accepted_pending_human_review" if passed
                   else "rejected_returned_to_owners",
        "reject_count": len(rejects), "warn_count": len(out) - len(rejects),
        "violations": out, "fixes_by_owner": by_owner,
        "applied": False, "auto_delete": False, "published": False,
        "human_approval_required": True,
        "note": "تدقيق قرارات فقط؛ الاحتراف يثبت بحكم المستخدم البصري "
                "على خام حقيقي وفحص هاتف، لا بهذه الدرجة",
    }

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("audit", "تدقيق") or len(argv) < 2:
        print(json.dumps({"ok": False, "usage":
              "برنامج.py جودة-احترافية audit <plan.json>"}, ensure_ascii=False))
        return 2
    with open(argv[1], encoding="utf-8") as f:
        plan = json.load(f)
    r = audit(plan)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["verdict"].startswith("accepted") else 1

if __name__ == "__main__":
    sys.exit(main())
