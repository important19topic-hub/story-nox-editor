#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قواعد-منزل-10.py — Prompt 10 مرجعية فعليًا لا مخزنة فقط (مسار ج).

الملف المُصدّر القائم هو المصدر الوحيد:
  استوديو-الإنتاج/تحسين-مكتبة/ج/قواعد-منزل.json  (حقل «نسخة» + قواعد R01..)
هذه الوحدة لا تنسخ القواعد ولا تعدّل الملف ولا تعيد إنشاءه عند غيابه:
غياب/فساد الملف = HouseRulesError صريح (فشل واضح لا صمت ولا fallback).
العتبات الرقمية تُستخرج من نص «فحص» كل قاعدة في الملف نفسه
(مثل transition_s<=0.6) فتغيير الملف يغيّر الإنفاذ فعلًا.

الاستشارة تلقائية من برنامج.py عند: فتح مشروع (load_project)،
إنشاء/تبديل مشروع، وقبل أي رندر (run_project_file — حجب)،
وقبل ادعاء التسليم بعد التصدير (export_project_file — حجب تسليم).
الحجب الصلب لثلاث قواعد مسماة في المهمة:
  R01 انتقالات قصيرة، R02 جرافيك/نص بعيد عن وجه الراوي،
  R05 فحص بصري وصوتي قبل التسليم (proof pass + بصري + صوتي).
بقية المخالفات المعلنة تحذيرات صريحة لا صامتة. حقائق غير معلنة
(لا انتقال معلن/لا إخلاء وجه معلن مع وجود جرافيك) = تحذير «غير معلن»
لا ادعاء سلامة. لا كشف وجه/بكسل هنا: الإخلاء من إعلان المشروع أو
صناديق معلنة (face_box/graphics_boxes) تُحسب هندسيًا.

خطاف ما بعد الرندر post_render_hook: يقترح أنماطًا ملاحظة في ملف
اقتراحات بجانب ملف القواعد (اقتراحات-قواعد-منزل-للمراجعة.jsonl)
بحالة pending_review فقط — لا اعتماد آلي ولا لمس لملف القواعد.
تجاوز المسار للاختبار المعزول: STORY_NOX_HOUSE_RULES_PATH.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
DEFAULT_RULES_PATH = os.path.join(
    STUDIO, "تحسين-مكتبة", "ج", "قواعد-منزل.json")
ENV_PATH = "STORY_NOX_HOUSE_RULES_PATH"
PROPOSALS_NAME = "اقتراحات-قواعد-منزل-للمراجعة.jsonl"
BLOCKING_IDS = ("R01", "R02", "R05")

# ── تصنيف مصدر الاقتراح وتغطية الأربعين (بلا تخمين) ─────────────────
# finished_reviewed: لا يُمنح إلا بإعلان صريح في بيانات المصدر
# (finished_reviewed/review_status) + مراجع بشري مسمى (reviewed_by
# ونظائره). اسم مجلد/ملف وحده لا يكفي، وادعاء بلا مراجع مسمى يُنزَّل
# إلى internal_sample. أي مؤشر اختبار صريح في المسار (tmp/اختبار/
# test/fixture) أو البيانات (test_fixture/synthetic) يُنزّل المصدر
# إلى test_fixture حتى لو ادّعى الإنجاز، ولا يُحتسب ضمن الأربعين
# أبدًا. ما عدا ذلك internal_sample: عينة داخلية لا فيديو منجزًا
# بالمراجعة. الهدف 40 مصدرًا finished_reviewed متميز المحتوى فقط.
SOURCE_CLASSES = ("finished_reviewed", "internal_sample", "test_fixture")
TARGET_FINISHED_REVIEWED = 40
_CLASS_RANK = {"test_fixture": 0, "internal_sample": 1,
               "finished_reviewed": 2}
_TEST_SEGMENTS = {"tmp", "temp", "test", "tests", "fixture", "fixtures",
                  "__pycache__", "pytest"}
_REVIEWER_KEYS = ("reviewed_by", "reviewer", "human_reviewer",
                  "approver", "approved_by", "المراجع", "معتمد_من")
_FINISHED_VALUES = {"finished_reviewed", "reviewed", "human_reviewed",
                    "منجز_بالمراجعة", "مراجع_بشريًا"}


def _path_is_test(path) -> bool:
    for seg in re.split(r"[/\\]", str(path or "")):
        s = seg.strip().lower()
        if not s:
            continue
        if (s in _TEST_SEGMENTS or s.startswith(("house10-", "pytest-",
                                                 "test-", "test_"))
                or s.endswith(("_test", "-test")) or "fixture" in s
                or "اختبار" in s):
            return True
    return False


def _declared(data, text=None) -> dict:
    """إعلانات المصدر الصريحة فقط (أعلى مستوى + كتلة مراجعة)، لا استنتاج."""
    flat = {}
    if isinstance(data, dict):
        flat.update(data)
        for key in ("review", "human_review", "مراجعة", "مراجعة_بشرية"):
            if isinstance(data.get(key), dict):
                flat.update(data[key])
    reviewer = next((str(flat[k]).strip() for k in _REVIEWER_KEYS
                     if isinstance(flat.get(k), str)
                     and str(flat[k]).strip()), None)
    finished = (flat.get("finished_reviewed") is True
                or flat.get("منجز_بالمراجعة") is True
                or str(flat.get("review_status", "")).strip().lower()
                in _FINISHED_VALUES
                or str(flat.get("source_class", "")).strip().lower()
                == "finished_reviewed")
    test = (flat.get("test_fixture") is True
            or flat.get("fixture") is True
            or flat.get("synthetic") is True
            or str(flat.get("source_class", "")).strip().lower()
            == "test_fixture"
            or str(flat.get("provenance", "")).strip().lower()
            == "test_fixture")
    if text:  # نص صريح الأسطر فقط: finished_reviewed: true + reviewed_by: اسم
        if re.search(r"finished_reviewed\s*[:=]\s*true", text, re.I):
            finished = True
        m = re.search(r"reviewed_by\s*[:=]\s*(\S.*)", text)
        if m and not reviewer:
            reviewer = m.group(1).strip()
        if re.search(r"test_fixture\s*[:=]\s*true", text, re.I):
            test = True
    return {"finished_declared": finished, "reviewer": reviewer,
            "test_declared": test}


def classify_source(path=None, data=None, text=None) -> dict:
    """تصنيف مصدر واحد من مساره/بياناته الصريحة، محافظًا عند الشك."""
    d = _declared(data, text)
    if _path_is_test(path) or d["test_declared"]:
        return {"source_class": "test_fixture",
                "basis": "مؤشر اختبار صريح في المسار/البيانات؛ "
                         "لا يُحتسب ضمن الأربعين مهما ادّعى",
                "reviewer": d["reviewer"]}
    if d["finished_declared"] and d["reviewer"]:
        return {"source_class": "finished_reviewed",
                "basis": "إعلان إنجاز بالمراجعة صريح + مراجع بشري "
                         f"مسمى: {d['reviewer']}",
                "reviewer": d["reviewer"]}
    if d["finished_declared"]:
        return {"source_class": "internal_sample",
                "basis": "ادعاء إنجاز بالمراجعة بلا مراجع بشري مسمى "
                         "— يُنزَّل لعينة داخلية، لا يُحتسب ضمن الأربعين",
                "reviewer": None}
    return {"source_class": "internal_sample",
            "basis": "لا إعلان مراجعة بشرية منجزة صريح في المصدر "
                     "— عينة داخلية لا فيديو منجزًا بالمراجعة",
            "reviewer": d["reviewer"]}


def _weakest_source_class(classes) -> str:
    """تصنيف الاقتراح = أضعف مصدر داعم (لا ادعاء أعلى من أدلته)."""
    return min(classes, key=lambda c: _CLASS_RANK[c],
               default="internal_sample")


def source_coverage(classes) -> dict:
    """عدّاد تغطية الأربعين من مصادر متميزة المحتوى مصنفة.

    يُحتسب finished_reviewed فقط؛ internal_sample وtest_fixture
    معلنان منفصلين ولا يقربان العدد من 40."""
    counts = {c: 0 for c in SOURCE_CLASSES}
    for c in classes:
        cls = c.get("source_class") if isinstance(c, dict) else c
        if cls in counts:
            counts[cls] += 1
    done = counts["finished_reviewed"]
    return {"target_finished_reviewed": TARGET_FINISHED_REVIEWED,
            "finished_reviewed": done,
            "internal_sample": counts["internal_sample"],
            "test_fixture": counts["test_fixture"],
            "distinct_sources": sum(counts.values()),
            "remaining_to_target": max(
                0, TARGET_FINISHED_REVIEWED - done),
            "target_met": done >= TARGET_FINISHED_REVIEWED,
            "counts_toward_target": "finished_reviewed فقط؛ "
            "internal_sample وtest_fixture لا يُحتسبان ضمن الأربعين"}


class HouseRulesError(RuntimeError):
    """ملف قواعد المنزل غائب/فاسد/ناقص — فشل واضح، لا بديل صامت."""


class HouseViolationError(RuntimeError):
    """مخالفة قاعدة حاجبة قبل الرندر/التسليم، برسائل صريحة."""


def rules_path(explicit=None) -> str:
    return os.path.abspath(explicit or os.environ.get(ENV_PATH)
                           or DEFAULT_RULES_PATH)


def load_rules(explicit=None) -> dict:
    """يقرأ الملف المُصدّر صارمًا. لا إنشاء ولا افتراض عند الغياب."""
    path = rules_path(explicit)
    if not os.path.isfile(path):
        raise HouseRulesError(
            f"قواعد المنزل (Prompt 10) مفقودة: {path} — "
            "لا مشروع يُفتح/يُرندر بلا استشارتها؛ أعد الملف المُصدّر "
            f"أو عيّن {ENV_PATH} لمسار صحيح")
    try:
        with open(path, "rb") as f:
            raw = f.read()
        data = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise HouseRulesError(
            f"قواعد المنزل غير مقروءة/فاسدة: {path}: {e}") from e
    if not isinstance(data, dict) or not isinstance(
            data.get("نسخة"), int) or not isinstance(
            data.get("قواعد"), list) or not data["قواعد"]:
        raise HouseRulesError(
            f"قواعد المنزل ناقصة البنية (نسخة/قواعد): {path}")
    ids = [r.get("id") for r in data["قواعد"] if isinstance(r, dict)]
    missing = [i for i in BLOCKING_IDS if i not in ids]
    if missing:
        raise HouseRulesError(
            f"قواعد المنزل بلا قواعد حاجبة لازمة {missing}: {path}")
    return {"path": path, "version": data["نسخة"], "rules": data["قواعد"],
            "sha256": hashlib.sha256(raw).hexdigest(),
            "raw": data}


def _threshold(rules, rule_id, default):
    """عتبة من نص فحص القاعدة في الملف (<=N) لا رقم مكرر في الكود."""
    for r in rules:
        if r.get("id") == rule_id:
            m = re.search(r"<=\s*([0-9]*\.?[0-9]+)", str(r.get("فحص", "")))
            if m:
                return float(m.group(1))
    return default


def _rule_text(rules, rule_id):
    for r in rules:
        if r.get("id") == rule_id:
            return str(r.get("قاعدة", rule_id))
    return rule_id


def _facts(project) -> dict:
    """حقائق من كائن مشروع موحّد أو dict: house_spec + تايملاين فعلي."""
    if isinstance(project, dict):
        spec = project.get("house_spec") or {}
        tracks = ((project.get("timeline") or {}).get("tracks") or [])
        clips = [(t.get("kind"), c) for t in tracks
                 for c in (t.get("clips") or [])]
        shock = max([str(c.get("text", "")).count("**") // 2
                     for _, c in clips] or [0])
        approvals = project.get("approvals") or {}
        name = project.get("name")
    else:
        spec = getattr(project, "house_spec", None) or {}
        clips = []
        for tr in project.timeline.sorted_tracks():
            clips += [(tr.kind, c) for c in tr.clips]
        shock = max([c.text.count("**") // 2
                     for c in project.caption_clips()] or [0])
        approvals = getattr(project, "approvals", None) or {}
        name = getattr(project, "name", None)
    if not isinstance(spec, dict):
        spec = {}
    kinds = [getattr(c, "kind", None) or (c.get("kind") if isinstance(c, dict)
                                         else None) for _, c in clips]
    track_kinds = [k for k, _ in clips]
    has_graphics = any(k in ("image", "graphics", "text") or
                       t in ("graphics", "broll", "caption")
                       for k, t in zip(kinds, track_kinds))
    return {"spec": spec, "name": name, "shock_words": shock,
            "has_graphics": has_graphics,
            "publish_permission": bool(approvals.get("publish_permission"))}


def _overlap(a, b) -> bool:
    """صناديق معلنة [x0,y0,x1,y1] نسبية؛ تداخل مساحي فعلي فقط."""
    try:
        ax0, ay0, ax1, ay1 = (float(v) for v in a)
        bx0, by0, bx1, by1 = (float(v) for v in b)
    except Exception:
        return False
    return min(ax1, bx1) > max(ax0, bx0) and min(ay1, by1) > max(ay0, by0)


def consult_project(project, phase="open", explicit_path=None,
                    delivery=None) -> dict:
    """استشارة فعلية: يقرأ الملف الآن ويقارن حقائق المشروع به.

    phase: open/create/switch (تحذير) | pre_render/pre_delivery (حجب).
    delivery: حقائق تسليم مقاسة {proof_verdict, visual_check,
    audio_check} تتقدم على إعلان house_spec.delivery_checks.
    """
    loaded = load_rules(explicit_path)      # غياب الملف يفشل هنا دائمًا
    rules, spec_f = loaded["rules"], _facts(project)
    spec = spec_f["spec"]
    violations, warnings = [], []

    def add(bucket, rid, detail):
        bucket.append({"id": rid, "قاعدة": _rule_text(rules, rid),
                       "تفصيل": detail,
                       "حاجبة": rid in BLOCKING_IDS})

    # R01 انتقالات قصيرة — عتبة من ملف القواعد نفسه
    limit = _threshold(rules, "R01", 0.6)
    durations = []
    if isinstance(spec.get("transition_s"), (int, float)):
        durations.append(float(spec["transition_s"]))
    for t in spec.get("transitions") or []:
        if isinstance(t, dict) and isinstance(
                t.get("duration_s", t.get("transition_s")), (int, float)):
            durations.append(float(t.get("duration_s",
                                         t.get("transition_s"))))
        elif isinstance(t, (int, float)):
            durations.append(float(t))
    long_t = [d for d in durations if d > limit]
    if long_t:
        add(violations, "R01",
            f"انتقال {max(long_t):.3f}ث يتجاوز حد قواعد المنزل "
            f"{limit:g}ث (نسخة {loaded['version']})")
    elif not durations:
        add(warnings, "R01",
            "مدة الانتقال غير معلنة في house_spec — لا ادعاء التزام")

    # R02 جرافيك/نص بعيد عن وجه الراوي
    face, boxes = spec.get("face_box"), spec.get("graphics_boxes") or []
    if spec.get("graphics_over_face") is True:
        add(violations, "R02", "house_spec يعلن جرافيك فوق وجه الراوي")
    elif face and any(_overlap(face, b) for b in boxes):
        add(violations, "R02",
            "صندوق جرافيك معلن يتداخل هندسيًا مع صندوق وجه الراوي")
    elif spec_f["has_graphics"] and spec.get(
            "graphics_clear_of_face") is not True and not boxes:
        add(warnings, "R02",
            "يوجد جرافيك/نص وإخلاء وجه الراوي غير معلن "
            "(graphics_clear_of_face/صناديق) — لا ادعاء سلامة")

    # R05 فحص بصري وصوتي قبل التسليم — يحجب عند pre_delivery فقط،
    # وقبلها تحذير صريح بما ينقص حتى لا يُفاجأ التسليم.
    checks = dict(spec.get("delivery_checks") or {})
    if delivery:
        checks.update({k: v for k, v in delivery.items() if v is not None})
    missing_checks = [label for key, label in (
        ("visual_check", "فحص بصري"), ("audio_check", "فحص صوتي"))
        if checks.get(key) is not True]
    if checks.get("proof_verdict") not in (None, "pass"):
        missing_checks.append(f"proof={checks.get('proof_verdict')}")
    elif phase == "pre_delivery" and checks.get("proof_verdict") != "pass":
        missing_checks.append("proof غير ناجح/غير مقاس")
    if missing_checks:
        detail = ("تسليم محجوب بقواعد المنزل: ينقص " +
                  "، ".join(missing_checks))
        if phase == "pre_delivery":
            add(violations, "R05", detail)
        else:
            add(warnings, "R05", detail + " (يُحسم قبل التسليم)")

    # بقية القواعد المعلنة: تحذيرات صريحة (لا حجب موسّع بلا مهمة)
    shock_limit = _threshold(rules, "R06", 1)
    if spec_f["shock_words"] > shock_limit:
        add(warnings, "R06",
            f"كلمات صدمة {spec_f['shock_words']} > {shock_limit:g}")
    if isinstance(spec.get("styles"), int) and spec["styles"] != 1:
        add(warnings, "R07", f"ستايلات معلنة {spec['styles']} != 1")
    if spec.get("hit_over_speech") is True:
        add(warnings, "R03", "ضربة صوتية فوق الكلام معلنة")
    if isinstance(spec.get("static_graphics"), int) \
            and spec["static_graphics"] > 0:
        add(warnings, "R04",
            f"جرافيك ثابت معلن: {spec['static_graphics']}")

    blocking = [v for v in violations if v["حاجبة"]]
    return {
        "consulted": True, "phase": phase,
        "rules_path": loaded["path"], "rules_version": loaded["version"],
        "rules_sha256": loaded["sha256"],
        "rules_count": len(rules),
        "project": spec_f["name"],
        "violations": violations, "warnings": warnings,
        "blocked": bool(blocking) and phase in ("pre_render",
                                                "pre_delivery"),
        "blocking_ids": [v["id"] for v in blocking],
    }


def enforce(project, phase, explicit_path=None, delivery=None) -> dict:
    """consult + رفع HouseViolationError برسائل عند الحجب."""
    report = consult_project(project, phase=phase,
                             explicit_path=explicit_path,
                             delivery=delivery)
    if report["blocked"]:
        msgs = [f"{v['id']} {v['قاعدة']}: {v['تفصيل']}"
                for v in report["violations"] if v["حاجبة"]]
        raise HouseViolationError(
            "حجب قواعد المنزل (Prompt 10، نسخة "
            f"{report['rules_version']}، {phase}):\n- " + "\n- ".join(msgs))
    return report


def post_render_hook(project, render_facts: dict,
                     explicit_path=None) -> dict:
    """بعد كل رندر/تصدير: اقتراحات أنماط للمراجعة فقط.

    لا يعدّل ملف القواعد ولا يعتمد نمطًا آليًا؛ يكتب pending_review
    في اقتراحات-قواعد-منزل-للمراجعة.jsonl بجانب ملف القواعد
    (مكرر بنفس النمط والقيمة المعلّق لا يُكرر)."""
    loaded = load_rules(explicit_path)
    spec = _facts(project)["spec"]
    observed = {}
    if isinstance(spec.get("transition_s"), (int, float)):
        observed["transition_s"] = float(spec["transition_s"])
    if isinstance(spec.get("caption_y_ratio"), (int, float)):
        observed["caption_y_ratio"] = float(spec["caption_y_ratio"])
    for k in ("proof_verdict", "duration_s", "mean_luma"):
        if render_facts.get(k) is not None:
            observed[k] = render_facts[k]
    proposals_path = os.path.join(os.path.dirname(loaded["path"]),
                                  PROPOSALS_NAME)
    pending_keys = set()
    if os.path.isfile(proposals_path):
        with open(proposals_path, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("status") == "pending_review":
                    pending_keys.add((e.get("pattern"),
                                      json.dumps(e.get("value"),
                                                 ensure_ascii=False)))
    now = datetime.now(ZoneInfo("Asia/Riyadh")).isoformat(
        timespec="seconds")
    # مصدر واحد: مسار التصدير/اسم المشروع + إعلانات render_facts
    # الصريحة؛ finished_reviewed بمراجع مسمى فقط، واختبار يُنزَّل.
    cls = classify_source(
        render_facts.get("export") or _facts(project)["name"],
        data=render_facts)
    if _path_is_test(_facts(project)["name"]):
        cls = classify_source(_facts(project)["name"], data=render_facts)
    new = []
    for pattern, value in sorted(observed.items()):
        if (pattern, json.dumps(value, ensure_ascii=False)) in pending_keys:
            continue
        new.append({
            "pattern": pattern, "value": value,
            "source_class": cls["source_class"],
            "source_class_basis": cls["basis"],
            "project": _facts(project)["name"],
            "export": render_facts.get("export"),
            "rules_version_at_render": loaded["version"],
            "observed_at_riyadh": now,
            "status": "pending_review", "auto_adopted": False,
            "note": "اقتراح نمط من رندر فعلي؛ اعتماد بشري صريح فقط، "
                    "ملف القواعد لم يُمس"})
    if new:
        with open(proposals_path, "a", encoding="utf-8") as f:
            for e in new:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return {"proposals_path": proposals_path, "proposed": new,
            "source_class": cls["source_class"],
            "source_class_basis": cls["basis"],
            # تغطية هذا المصدر وحده، لا مجموع تراكمي مدّعى
            "coverage_this_source_only": source_coverage([cls]),
            "auto_adopted": False, "rules_version": loaded["version"],
            "rules_sha256": loaded["sha256"]}


# ── Prompt10: تحديث قواعد المنزل من صادرات فعلية (mining) ─────────────
# مسح تقارير/سجلات تصدير قائمة فعلًا في المشروع (proof/Q3 علو/Q5
# انتقالات/Q6 زوم/تكامل Q1-Q6/الخط الموحد/تدقيق Q2 النصي) واستخراج
# أنماط متكررة مقاسة كاقتراحات pending_review فقط: لا اعتماد آلي،
# لا لمس لملف القواعد، لا اختراع قيمة، ولا ادعاء «40 فيديو» — العدد
# المعلن هو عدد المصادر الممسوحة فعلًا والمتميزة بالبصمة.
# كل مصدر/اقتراح مصنف صراحة finished_reviewed/internal_sample/
# test_fixture (classify_source أعلاه) وعدّاد coverage يعلن المنجز
# بالمراجعة من 40 والداخلي منفصلين، وعينات الاختبار مرفوضة من
# الاحتساب ضمن الأربعين. التكرار يُعدّ بالمصادر متميزة المحتوى
# (sha256): نسختان متطابقتان
# من التقرير نفسه مصدر واحد لا صوتان. عتبة التكرار معلنة (الافتراضي
# MIN_REPEAT=3 مصادر متميزة) وما دونها يبقى below_threshold معلنًا
# لا اقتراحًا. مصدر فاسد/ناقص/غير معروف الشكل يُرفض صراحة في
# rejected بسبب، لا يُتخطى صامتًا ولا تُخترع منه قيمة.
MIN_REPEAT = 3
_EXPORT_GLOBS = ("-proof.json", "تقرير-علو-Q3.json", "سجل-انتقالات-Q5.json",
                 "سجل-زوم-Q6.json", "تقرير-زوم-بكسل-Q6.json",
                 "تقرير-تكامل-Q1-Q6.json", "تقرير-الخط-الموحد.json",
                 "تدقيق-آخر-5-تصديرات-Q2.txt", "تقرير-فحص-زوم-بكسل-Q6.txt")


def discover_export_reports(root=None) -> list:
    """تقارير تصدير فعلية معروفة الشكل تحت root (افتراضي: مجلد الوحدة).

    بحث بالاسم المعروف فقط، بلا __pycache__/كاش؛ لا يفتح ولا يحكم —
    الحكم والرفض الصريح في mine_export_reports."""
    root = os.path.abspath(root or HERE)
    found = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("__pycache__",)
                   and not d.startswith("كاش")]
        for name in files:
            if name.endswith(_EXPORT_GLOBS):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def _obs(out, pattern, value):
    """ملاحظة مقاسة واحدة؛ None/bool-كنص لا تُخترع ولا تُعدّ قيمة."""
    if value is None or isinstance(value, (dict, list)):
        return
    out.append((pattern, value))


def _extract_json(d) -> tuple:
    """(kind, [(pattern, value)...]) أو (None, سبب الرفض).

    التعرف بالشكل (schema/gate/version/مفاتيح) لا بالاسم وحده؛
    حقل لازم غائب = رفض صريح لا قيمة مخترعة."""
    if not isinstance(d, dict):
        return None, "ليس كائن JSON (dict)"
    schema, gate = str(d.get("schema", "")), str(d.get("gate", ""))
    obs = []
    if "verdict" in d and isinstance(d.get("علو"), dict) \
            and isinstance(d.get("فيديو"), dict):          # proof
        if not isinstance(d["علو"].get("LUFS"), (int, float)):
            return None, "proof بلا علو.LUFS رقمي"
        _obs(obs, "proof_verdict", d["verdict"])
        _obs(obs, "export_lufs", float(d["علو"]["LUFS"]))
        _obs(obs, "export_true_peak_dbtp",
             d["علو"].get("ذروة_dBTP"))
        _obs(obs, "export_dimensions", d["فيديو"].get("مقاس"))
        _obs(obs, "export_fps", d["فيديو"].get("fps"))
        _obs(obs, "export_codec", d["فيديو"].get("codec"))
        return "proof", obs
    if schema.startswith("story-nox-q3-") or gate == "Q3-loudness":
        final = (d.get("measured") or {}).get("final") or {}
        if "verdict" not in d or not isinstance(
                final.get("integrated_lufs"), (int, float)):
            return None, "Q3 بلا verdict أو measured.final.integrated_lufs"
        _obs(obs, "q3_verdict", d["verdict"])
        _obs(obs, "export_lufs", float(final["integrated_lufs"]))
        _obs(obs, "q3_fully_verified", d.get("fully_verified"))
        for na in d.get("not_applicable") or []:
            if isinstance(na, dict):
                _obs(obs, "q3_not_applicable_check", na.get("check"))
        return "q3_loudness", obs
    if gate.startswith("Q5-transitions"):
        if "verdict" not in d or not isinstance(d.get("decisions"), list):
            return None, "Q5 بلا verdict أو decisions"
        _obs(obs, "q5_verdict", d["verdict"])
        for dec in d["decisions"]:
            if isinstance(dec, dict):
                _obs(obs, "q5_transition", dec.get("transition"))
                if isinstance(dec.get("duration_s"), (int, float)):
                    _obs(obs, "q5_transition_duration_s",
                         float(dec["duration_s"]))
        fps = (d.get("fps_conform") or {}).get("timeline_fps")
        _obs(obs, "export_fps", fps)
        return "q5_transitions", obs
    if str(d.get("version", "")).startswith("zoom-camera-q6"):
        if "ok" not in d or not isinstance(d.get("moves"), list):
            return None, "سجل زوم Q6 بلا ok أو moves"
        _obs(obs, "q6_zoom_log_ok", d["ok"])
        _obs(obs, "q6_max_scale_rate_pct_per_sec",
             (d.get("config") or {}).get("max_scale_rate_pct_per_sec"))
        for mv in d["moves"]:
            if isinstance(mv, dict):
                _obs(obs, "q6_move_kind", mv.get("kind"))
        return "q6_zoom_log", obs
    if schema.startswith("story-nox-q6-pixel"):
        if "verdict" not in d:
            return None, "Q6 بكسل بلا verdict"
        _obs(obs, "q6_pixel_verdict", d["verdict"])
        _obs(obs, "q6_pixel_peak_rate_pct_s", d.get("peak_rate_pct_s"))
        return "q6_pixel", obs
    if schema.startswith("story-nox-q-integration"):
        dims = d.get("dimensions")
        if not isinstance(dims, dict) or not dims:
            return None, "تكامل Q بلا dimensions"
        for name, dim in sorted(dims.items()):
            if isinstance(dim, dict):
                _obs(obs, f"q_integration_{name}_verdict",
                     dim.get("verdict", dim.get("ok")))
        _obs(obs, "q_integration_sign_off_blocked",
             d.get("sign_off_blocked"))
        return "q_integration", obs
    if schema.startswith("story-nox-unified"):
        gates = d.get("gates") or {}
        proof = gates.get("proof") or {}
        if "pipeline_ok" not in d:
            return None, "تقرير خط موحد بلا pipeline_ok"
        _obs(obs, "unified_pipeline_ok", d["pipeline_ok"])
        _obs(obs, "caption_y_ratio",
             (d.get("caption_y") or {}).get("caption_y_ratio"))
        _obs(obs, "caption_font_family",
             (d.get("captions") or {}).get("font_family"))
        _obs(obs, "caption_style",
             (d.get("captions") or {}).get("caption_style"))
        if isinstance(proof.get("lufs"), (int, float)):
            _obs(obs, "export_lufs", float(proof["lufs"]))
        _obs(obs, "mean_luma", gates.get("mean_luma"))
        return "unified_report", obs
    return None, ("شكل غير معروف (لا schema/gate/مفاتيح تصدير معروفة: "
                  f"schema={schema!r} gate={gate!r})")


def _extract_text(text) -> tuple:
    """تدقيق Q2/تقرير Q6 النصيان: أنماط من أسطر صريحة فقط.

    لا استنتاج حر: أبعاد مذكورة، وأسطر FAIL المسماة في تدقيق Q2،
    وحكم pass/blocked المعلن في تقرير زوم Q6. نص بلا أي سطر معروف
    = رفض صريح."""
    obs = []
    for m in re.finditer(r"\b(720x1280|1280x720|1920x1080|1080x1920)\b",
                         text):
        _obs(obs, "export_dimensions", m.group(1))
        break
    for key in ("Fontname", "Fontsize", "MarginV", "BackColour"):
        if re.search(rf"FAIL {key}\b", text):
            _obs(obs, "q2_audit_fail", key)
    if "caption_shock" in text and "صفر بكسل" in text:
        _obs(obs, "q2_audit_fail", "caption_shock_zero_px")
    if "صندوق الكابشن" in text and "غائب" in text:
        _obs(obs, "q2_audit_fail", "caption_box_absent")
    if "غير مركّب في التصدير" in text:
        _obs(obs, "q2_audit_fail", "graphics_not_composited")
    m = re.search(r"اختبارات-فحص-زوم-بكسل-Q6\.py\D{0,3}(\d+)/(\d+)", text)
    if m:
        _obs(obs, "q6_pixel_tests", f"{m.group(1)}/{m.group(2)}")
    if not obs:
        return None, "نص بلا أي سطر تصدير معروف (Q2/Q6)"
    kind = "q2_audit" if "تدقيق Q2" in text else "q6_pixel_text"
    return kind, obs


def mine_export_reports(paths=None, root=None, min_repeat=MIN_REPEAT,
                        proposals_path=None, explicit_path=None) -> dict:
    """يستخرج أنماطًا متكررة من صادرات فعلية كاقتراحات معلّقة فقط.

    paths صريحة أو اكتشاف تحت root. min_repeat عتبة معلنة بعدد
    المصادر متميزة المحتوى. proposals_path: إن أُعطي تُلحق الاقتراحات
    الجديدة (pending_review، بلا تكرار معلّق) فيه؛ بدونه استخراج
    للقراءة فقط. ملف القواعد يُقرأ للتحقق من وجوده/نسخته ولا يُمس
    أبدًا، ولا نمط يُعتمد آليًا مهما تكرر."""
    if not isinstance(min_repeat, int) or min_repeat < 2:
        raise HouseRulesError(
            f"عتبة تكرار غير صالحة {min_repeat!r}: عدد صحيح >=2 معلن")
    loaded = load_rules(explicit_path)   # غياب/فساد القواعد يفشل صراحة
    if paths is None:
        paths = discover_export_reports(root)
    paths = [os.path.abspath(p) for p in paths]
    rejected, by_hash = [], {}
    for path in paths:
        if not os.path.isfile(path):
            rejected.append({"source": path, "reason": "ملف غير موجود"})
            continue
        with open(path, "rb") as f:
            raw = f.read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest in by_hash:            # نسخة مطابقة: مصدر واحد
            src = by_hash[digest]
            src["paths"].append(path)
            # نسخة في مسار اختبار تُنزّل المصدر كله محافظًا
            dup = classify_source(path, data=src.get("_data"),
                                  text=src.get("_text"))
            if _CLASS_RANK[dup["source_class"]] < _CLASS_RANK[
                    src["source_class"]]:
                src["source_class"] = dup["source_class"]
                src["source_class_basis"] = (
                    dup["basis"] + " (نسخة مطابقة في هذا المسار "
                    "نزّلت تصنيف المصدر المتميز)")
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            rejected.append({"source": path,
                             "reason": f"غير قابل للفك UTF-8: {e}"})
            continue
        data = None
        if path.endswith(".json"):
            try:
                data = json.loads(text)
            except ValueError as e:
                rejected.append({"source": path,
                                 "reason": f"JSON فاسد: {e}"})
                continue
            kind, obs = _extract_json(data)
        else:
            kind, obs = _extract_text(text)
        if kind is None:
            rejected.append({"source": path, "reason": obs})
            continue
        cls = classify_source(path, data=data,
                              text=None if data is not None else text)
        by_hash[digest] = {"kind": kind, "paths": [path],
                           "sha256": digest, "observations": obs,
                           "source_class": cls["source_class"],
                           "source_class_basis": cls["basis"],
                           "reviewer": cls["reviewer"],
                           "_data": data,
                           "_text": None if data is not None else text}
    # عدّ (نمط، قيمة) بعدد المصادر المتميزة الداعمة، مرة لكل مصدر
    tally = {}
    for src in by_hash.values():
        for pattern, value in set(
                (p, json.dumps(v, ensure_ascii=False))
                for p, v in src["observations"]):
            slot = tally.setdefault((pattern, value),
                                    {"pattern": pattern,
                                     "value": json.loads(value),
                                     "sources": [], "kinds": set(),
                                     "distinct_sources": []})
            slot["sources"].extend(src["paths"])
            slot["kinds"].add(src["kind"])
            slot["distinct_sources"].append(src)
            slot["distinct"] = slot.get("distinct", 0) + 1
    now = datetime.now(ZoneInfo("Asia/Riyadh")).isoformat(
        timespec="seconds")
    coverage = source_coverage(
        [s["source_class"] for s in by_hash.values()])
    proposals, below = [], []
    for slot in sorted(tally.values(),
                       key=lambda s: (-s["distinct"], s["pattern"],
                                      json.dumps(s["value"],
                                                 ensure_ascii=False))):
        sup = slot["distinct_sources"]
        by_class = {c: sum(1 for s in sup if s["source_class"] == c)
                    for c in SOURCE_CLASSES}
        entry = {"pattern": slot["pattern"], "value": slot["value"],
                 "count": slot["distinct"], "min_repeat": min_repeat,
                 "sources": sorted(slot["sources"]),
                 "source_kinds": sorted(slot["kinds"]),
                 # تصنيف الاقتراح = أضعف مصدر داعم، مع تفصيل العدّ
                 "source_class": _weakest_source_class(
                     [s["source_class"] for s in sup]),
                 "source_classes": by_class,
                 "sources_classified": [
                     {"paths": sorted(s["paths"]), "kind": s["kind"],
                      "sha256": s["sha256"],
                      "source_class": s["source_class"],
                      "basis": s["source_class_basis"]}
                     for s in sup],
                 "coverage": coverage}
        if slot["distinct"] >= min_repeat:
            proposals.append({**entry, "status": "pending_review",
                              "auto_adopted": False,
                              "mined_at_riyadh": now,
                              "rules_version_at_mining":
                                  loaded["version"],
                              "note": "نمط متكرر مقاس من صادرات فعلية؛ "
                                      "اعتماد بشري صريح فقط، ملف "
                                      "القواعد لم يُمس"})
        else:
            below.append(entry)
    written = []
    if proposals_path and proposals:
        pending = set()
        if os.path.isfile(proposals_path):
            with open(proposals_path, encoding="utf-8") as f:
                for line in f:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if e.get("status") == "pending_review":
                        pending.add((e.get("pattern"), json.dumps(
                            e.get("value"), ensure_ascii=False)))
        written = [p for p in proposals
                   if (p["pattern"], json.dumps(
                       p["value"], ensure_ascii=False)) not in pending]
        if written:
            with open(proposals_path, "a", encoding="utf-8") as f:
                for p in written:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")
    return {
        "min_repeat": min_repeat,
        "sources_scanned": len(paths),
        "sources_distinct": len(by_hash),
        "sources_by_kind": {k: sum(1 for s in by_hash.values()
                                   if s["kind"] == k)
                            for k in sorted({s["kind"]
                                             for s in by_hash.values()})},
        "rejected": rejected,
        "coverage": coverage,
        "sources_classified": [
            {"paths": sorted(s["paths"]), "kind": s["kind"],
             "sha256": s["sha256"], "source_class": s["source_class"],
             "basis": s["source_class_basis"], "reviewer": s["reviewer"]}
            for s in by_hash.values()],
        "proposals": proposals, "below_threshold": below,
        "written": written, "proposals_path": proposals_path,
        "auto_adopted": False,
        "rules_path": loaded["path"], "rules_version": loaded["version"],
        "rules_sha256": loaded["sha256"],
        "note": "العدد هو مصادر التصدير الممسوحة فعلًا هنا فقط؛ "
                f"المنجز بالمراجعة {coverage['finished_reviewed']} من "
                f"{TARGET_FINISHED_REVIEWED}، والداخلي "
                f"{coverage['internal_sample']}، وعينات الاختبار "
                f"{coverage['test_fixture']} لا تُحتسب ضمن الأربعين؛ "
                "لا ادعاء استخراج من 40 فيديو ولا اعتماد آلي",
    }


def approve_proposal(pattern, approver, explicit_path=None) -> dict:
    """اعتماد بشري صريح لاقتراح pending: يصير قاعدة في الملف نفسه.

    06-18: القاعدة المعتمدة تظهر في فحص المشروع التالي بلا تعديل كود
    (load_rules يقرأ الملف كل مرة)، والاقتراح يبقى pending حتى هذا
    الاعتماد المسمى — لا اعتماد آلي أبدًا. كتابة ذرية tmp+replace.
    """
    if not str(approver or "").strip():
        raise HouseRulesError("اعتماد قاعدة منزل بلا معتمِد مسمى مرفوض")
    loaded = load_rules(explicit_path)
    proposals_path = os.path.join(os.path.dirname(loaded["path"]),
                                  PROPOSALS_NAME)
    if not os.path.isfile(proposals_path):
        raise HouseRulesError(f"لا ملف اقتراحات: {proposals_path}")
    entries = []
    with open(proposals_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))
    hit = next((e for e in entries
                if e.get("pattern") == pattern
                and e.get("status") == "pending_review"), None)
    if hit is None:
        raise HouseRulesError(f"لا اقتراح pending بالنمط: {pattern}")
    data = loaded["raw"]
    new_id = f"A{len(data['قواعد']) + 1:02d}"
    data["قواعد"].append({
        "id": new_id, "قاعدة": f"نمط معتمد بشريًا: {pattern} = {hit.get('value')}",
        "فحص": f"{pattern} معتمد من {approver}",
        "مصدر": "approve_proposal", "pattern": pattern,
        "value": hit.get("value"), "approved_by": approver,
        # تصنيف مصدر الاقتراح كما سُجل؛ قديم بلا تصنيف لا يُرقّى
        "source_class": hit.get("source_class") or "internal_sample",
        "source_classes": hit.get("source_classes"),
        "coverage_at_proposal": hit.get("coverage"),
        "approved_at_riyadh": datetime.now(
            ZoneInfo("Asia/Riyadh")).isoformat(timespec="seconds")})
    data["نسخة"] = int(data["نسخة"]) + 1
    tmp = loaded["path"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, loaded["path"])
    hit["status"] = "approved"; hit["approved_by"] = approver
    hit["rule_id"] = new_id
    tmp = proposals_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, proposals_path)
    return {"approved": new_id, "pattern": pattern,
            "rules_version": data["نسخة"], "auto_adopted": False}
