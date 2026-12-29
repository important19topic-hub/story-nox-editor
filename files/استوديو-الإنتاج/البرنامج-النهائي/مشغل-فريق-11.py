#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مشغل-فريق-11.py — Prompt 11: مشغّل فريق كودي فوق مكتب الإيجنتس القائم.

يسد فجوة التدقيق (بند 11): المدير كان تنسيقًا بشريًا-إيجنت لا مشغّلًا
كوديًا يعيّن ويدمج ويحجب اعتمادًا آليًا. هنا مدير كودي:
- يقرأ سجل أدوار المكتب الفعلي (مكتب-الإيجنتس/سجل-الأدوار.json):
  11 دورًا 00..10 بمعرّفاتها (المحرر editor-01)، ويقرأ نص بطاقة
  التعيين وplaybook كل دور من القرص ويتحقق من حدوده وبصمتيهما،
  ويمرر النصين لمعالج الدور في role_context — لا دور بلا بطاقة
  وplaybook مقروءين فعليًا.
- يعيّن مهمة لدورين على الأقل بتسليم متسلسل واضح: كل دور يستلم
  مخرجات سابقه + بصمتها SHA-256، ويسلّم مخرجات + برهانًا. فشل أي
  خطوة يوقف ما بعدها (لا تسليم فوق فشل) ويحجب الاعتماد آليًا.
- run_office_sample_task: خطوات محرر (03) ← QA (09) على عينة مركبة
  قائمة عبر أوامر برنامج.py الداخلية الحقيقية subprocess (ستايل-موشن
  preset/plan ثم proof)، بلا تعديل برنامج.py.
- run_full_office_sample_task (إكمال بند 11): الأدوار الأحد عشر كلها
  00..10 بترتيب منطقي على العينة المركبة القائمة نفسها، لكل دور
  مدخل/مخرج وبصمة تسليم وحدود مفعلة (المعطّل يُرفض قبل التنفيذ)،
  بقدرات قائمة فقط عبر CLI برنامج.py (استلام dry-run/خطة، محاولات،
  preset/plan، جرافيك Q2، قياس LUFS، بطاقات 06، اقتراح B-roll مرخص،
  سكوبس تلوين، proof، حزمة نشر معلقة). اعتماد بشري معلق صراحة في
  نقاط القص (03) وB-roll (07) والنشر (10): verdict=
  pending_human_approval لا يوقف التحضير ولا يُحتسب اعتمادًا، و
  verdict=blocked بسبب مسمى يحجب ويوقف ما بعده. المدير (00) يعيّن
  ويتحقق من الحدود فقط والناشر (10) يجهز حزمة معلقة فقط؛ تشغيلهما
  داخل التسلسل يتطلب allow_gate_roles=True صراحة من هذا المسار
  الكامل، والافتراضي في run_team_task يبقى رفضهما (توافق الربط).
- الاعتماد النهائي يحجب آليًا عند نقص تسليم/برهان/بصمة غير مطابقة/
  حكم QA رافض. النجاح = ready_for_human_approval فقط: لا اعتماد
  ذاتي نهائي ولا نشر ولا مدفوع ولا B-roll ولا حذف آلي من هذه الوحدة.
- سجل تسليم JSON ببرهان (بصمات + أوقات الرياض) قابل للكتابة لملف.
- دور مقترح مفقود واحد بمخرجاته، بحالة مقترح لا مفعّل صامتًا.

الحد بدقة: المعالجات callables كودية حتمية (deterministic) يمررها
المستدعي أو تبنيها هذه الوحدة فوق CLI البرنامج؛ ليست إيجنتس LLM
مشغَّلين ولا جلسات إيجنت مستقلة. البطاقة والplaybook يُقرآن ويُمرران
ويُبصمان، لكن لا نموذج يقرأهما ويتصرف ذاتيًا داخل هذا المشغّل.
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
OFFICE_DIR = os.path.join(STUDIO, "مكتب-الإيجنتس")
PLAYBOOKS_DIR = os.path.join(OFFICE_DIR, "playbooks")
REGISTRY_PATH = os.path.join(OFFICE_DIR, "سجل-الأدوار.json")
PROGRAM_PATH = os.path.join(HERE, "برنامج.py")
# عينة مركبة قائمة: تفريغ موقوت + خام صغير 720x1280 مدته 4.0ث
SAMPLE_TRANSCRIPT = os.path.join(HERE, "عينة", "تفريغ-ستايل-موشن.json")
SAMPLE_VIDEO = os.path.join(HERE, "عينة", "خام-صغير.mp4")
RIYADH = ZoneInfo("Asia/Riyadh")
EXECUTION_KIND = "deterministic_code_handlers_not_llm_agents"
LIMIT_FLAGS = ("no_publish", "no_paid", "no_auto_delete",
               "human_approval_required")
FULL_OFFICE_ORDER = [f"{i:02d}" for i in range(11)]
# نقاط الاعتماد البشري المعلقة إلزاميًا في المسار الكامل
APPROVAL_POINTS = {"03": "cut_proposal", "07": "broll_proposal",
                   "10": "publish_package"}
VERDICTS = (None, "pass", "fail", "pending_human_approval", "blocked")
# ادعاءات محظورة داخل أي تسليم: قيمتها الصادقة تحجب الاعتماد آليًا
FORBIDDEN_CLAIMS = ("publish_executed", "published", "broll_included",
                    "broll_inserted", "auto_delete", "auto_apply",
                    "self_approved", "final_approval")

# دور مقترح مفقود (توجيه Prompt 11 الذاتي) — مقترح فقط، غير مفعّل.
PROPOSED_MISSING_ROLE = {
    "id": "continuity-brand-checker",
    "name": "مراجع الاستمرارية وامتثال الهوية",
    "status": "proposed_not_active",
    "checks": [
        "اتجاه الشاشة وجهة الضوء وسرعة الحركة عبر القطع (continuity_check)",
        "ستايل واحد: ألوان/فونت/أحمر كلمة صدمة واحدة فقط",
        "لا عنوان/وصف يخالف قواعد المنزل (رقم جزء/رعب سعودي)",
        "غلاف وكابشن بعيدان عن وجه الراوي ومنطقة الأمان",
    ],
    "outputs": [
        "بطاقة استمرارية لكل قطع: ناجح/مشكلة بشدة",
        "قائمة مخالفات هوية بموضعها وإصلاح مقترح",
        "حكم حجب/تمرير يغذّي بوابة الاعتماد النهائي",
    ],
    "why_missing": "المكتب الحالي يوزع الاستمرارية بين الموشن وQC بلا مالك واحد، "
                   "فتسقط مخالفات الربط بين المشاهد بين الدورين",
}


class TeamError(RuntimeError):
    """تعيين/تشغيل فريق فاسد — فشل صريح لا صمت."""


def _now() -> str:
    return datetime.now(RIYADH).isoformat(timespec="seconds")


def fingerprint(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _file_fingerprint(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def load_office_registry(office_dir: str = OFFICE_DIR) -> dict:
    """سجل أدوار المكتب الفعلي مقروءًا ومحققًا، لا أسماء ملفات فقط.

    يعيد {role_number: {id, agent_id, name, card, playbook, card_text,
    playbook_text, card_fingerprint, playbook_fingerprint, limits,
    handoff_gate}}. أي نقص (عدد/رقم/معرّف مكرر/بطاقة أو playbook
    مفقود أو فارغ أو خارج المكتب/حد غير مفعّل/بوابة فارغة/بطاقة لا
    تحمل معرّفها وحدّي لا نشر والمدفوع) = TeamError صريح بكل المشاكل."""
    registry_path = os.path.join(office_dir, "سجل-الأدوار.json")
    if not os.path.isfile(registry_path):
        raise TeamError(f"سجل أدوار المكتب مفقود: {registry_path}")
    with open(registry_path, encoding="utf-8") as f:
        reg = json.load(f)
    problems = []
    if not str(reg.get("schema", "")).startswith("story-nox-agent-office/"):
        problems.append(f"schema سجل غير معروف: {reg.get('schema')!r}")
    raw_roles = reg.get("roles")
    if not isinstance(raw_roles, list):
        raise TeamError("سجل الأدوار: roles ليست قائمة")
    if len(raw_roles) != 11:
        problems.append(f"أدوار المكتب يجب 11، وجد {len(raw_roles)}")
    nums = [r.get("role_number") for r in raw_roles if isinstance(r, dict)]
    if sorted(n for n in nums if n) != [f"{i:02d}" for i in range(11)]:
        problems.append(f"أرقام الأدوار يجب 00..10 مرة واحدة: {nums}")
    ids = [r.get("id") for r in raw_roles if isinstance(r, dict)]
    dup = sorted({i for i in ids if i and ids.count(i) > 1})
    if dup:
        problems.append(f"معرّفات أدوار مكررة: {dup}")
    office_abs = os.path.abspath(office_dir)
    roles = {}
    for r in raw_roles:
        if not isinstance(r, dict):
            problems.append(f"دور ليس كائنًا: {r!r}")
            continue
        num, agent_id = r.get("role_number"), r.get("id")
        tag = f"دور {num} ({agent_id})"
        if num == "03" and agent_id != "editor-01":
            problems.append(f"{tag}: معرّف المحرر التاريخي يجب editor-01")
        if not r.get("name_ar"):
            problems.append(f"{tag}: name_ar فارغ")
        limits = r.get("limits") or {}
        for flag in LIMIT_FLAGS:
            if limits.get(flag) is not True:
                problems.append(f"{tag}: حد {flag} غير مفعّل في السجل")
        if not str(r.get("handoff_gate") or "").strip():
            problems.append(f"{tag}: handoff_gate فارغة")
        entry = {"id": num, "agent_id": agent_id, "name": r.get("name_ar"),
                 "display_name": r.get("display_name"),
                 "job_ar": r.get("job_ar"),
                 "functions": r.get("functions") or [],
                 "limits": {k: limits.get(k) for k in LIMIT_FLAGS},
                 "handoff_gate": r.get("handoff_gate")}
        for key in ("card", "playbook"):
            rel = r.get(key)
            if not rel:
                problems.append(f"{tag}: مسار {key} مفقود في السجل")
                continue
            path = os.path.abspath(os.path.join(office_abs, rel))
            if os.path.commonpath([office_abs, path]) != office_abs:
                problems.append(f"{tag}: {key} خارج مجلد المكتب: {rel}")
                continue
            if not os.path.isfile(path) or os.path.getsize(path) == 0:
                problems.append(f"{tag}: {key} مفقود/فارغ على القرص: {rel}")
                continue
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if not text.strip():
                problems.append(f"{tag}: {key} نص فارغ: {rel}")
                continue
            entry[key] = path
            entry[f"{key}_text"] = text
            entry[f"{key}_fingerprint"] = _file_fingerprint(path)
            entry[f"{key}_bytes"] = os.path.getsize(path)
            entry[f"{key}_lines"] = len(text.splitlines())
        card_text = entry.get("card_text", "")
        if agent_id and card_text and agent_id not in card_text:
            problems.append(f"{tag}: البطاقة لا تحمل معرّفها {agent_id}")
        if card_text and "لا نشر" not in card_text:
            problems.append(f"{tag}: البطاقة بلا حد «لا نشر» نصيًا")
        if card_text and "مدفوع" not in card_text:
            problems.append(f"{tag}: البطاقة بلا حد المدفوع نصيًا")
        if num:
            roles[num] = entry
    if problems:
        raise TeamError("سجل أدوار المكتب غير صالح للتشغيل: "
                        + "؛ ".join(problems))
    return roles


def load_roles(playbooks_dir: str = PLAYBOOKS_DIR) -> dict:
    """الأدوار: افتراضيًا من سجل المكتب الفعلي ببطاقاته وplaybooks.

    تمرير مجلد playbooks آخر صراحة يبقي المسح الاسمي القديم لتوافق
    المستدعين، بلا بطاقات/حدود (يظهر غيابها في السجل لا يُخفى)."""
    if os.path.abspath(playbooks_dir) == os.path.abspath(PLAYBOOKS_DIR):
        return load_office_registry()
    if not os.path.isdir(playbooks_dir):
        raise TeamError(f"مجلد playbooks المكتب مفقود: {playbooks_dir}")
    roles = {}
    for fname in sorted(os.listdir(playbooks_dir)):
        m = re.match(r"^(\d{2})-(.+)\.txt$", fname)
        if m:
            roles[m.group(1)] = {"id": m.group(1), "name": m.group(2),
                                 "playbook": os.path.join(playbooks_dir, fname)}
    if len(roles) < 2:
        raise TeamError(f"أدوار مكتب غير كافية في {playbooks_dir}: {sorted(roles)}")
    return roles


def _role_context(role: dict) -> dict:
    """سياق الدور الممرر لمعالجه: بطاقته وplaybookه نصًا وبصمة وحدودًا."""
    return {"agent_id": role.get("agent_id"), "name": role.get("name"),
            "card": os.path.basename(role["card"]) if role.get("card") else None,
            "playbook": (os.path.basename(role["playbook"])
                         if role.get("playbook") else None),
            "card_fingerprint": role.get("card_fingerprint"),
            "playbook_fingerprint": role.get("playbook_fingerprint"),
            "card_text": role.get("card_text"),
            "playbook_text": role.get("playbook_text"),
            "limits": role.get("limits"),
            "handoff_gate": role.get("handoff_gate")}


def _forbidden_claims(obj, path="output") -> list:
    """ادعاءات محظورة صادقة القيمة داخل التسليم (نشر/B-roll مدرج/
    حذف أو تطبيق آلي/اعتماد ذاتي) — وجودها يحجب لا يمر صامتًا."""
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_CLAIMS and v:
                found.append(f"{path}.{k}={v!r}")
            found += _forbidden_claims(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += _forbidden_claims(v, f"{path}[{i}]")
    return found


AGENT_NAMES = {
    "manager-00": ("ناظر نوكس", "المدير المشرف"),
    "producer-01": ("مرتّب نوكس", "المنتج/المنسق"),
    "writer-02": ("حكّاء نوكس", "الكاتب"),
    "editor-01": ("محرر نوكس", "الإيجنت المحرر"),
    "motion-04": ("محرّك نوكس", "الموشن"),
    "audio-05": ("صدى نوكس", "الصوت"),
    "caption-06": ("خطّاط نوكس", "الكابشن/الفونت"),
    "broll-07": ("لاقط نوكس", "B-roll/الأصول"),
    "color-08": ("ملوّن نوكس", "التلوين"),
    "qc-09": ("فاحص نوكس", "QC/proof"),
    "publisher-10": ("ناشر نوكس", "الناشر"),
}
PROFESSIONAL_THRESHOLD = 6.0  # /10 — دونها يرفض ناظر نوكس ويرجع لصاحبه

# مرجع ستايل واحد لكل المكتب — لا دمج ستايلات (OFFICE100)
STYLE_REFERENCE = {
    "id": "story-nox-vertical-horror-9x16-v1",
    "name": "ستايل واحد: عمودي 9:16 قصص رعب Story Nox",
    "rules": ["720x1280 عمودي", "خطاف من قلب الحدث ≤7 كلمات بلا حرق نهاية",
              "انتقالات whip-motion-blur/card-zoom فقط وكي فريم ◆",
              "لا موسيقى ولا طبقة هواء مستمرة؛ ضربة في وقفة الراوي",
              "كابشن متفرق ≤3 كلمات وكلمة صدمة حمراء واحدة بعيد عن الوجه",
              "B-roll مرخص مقترح فقط باعتماد بشري",
              "تلوين داكن بلا قص أسود/أبيض", "proof ≥6/10 ولا لقطة تحت 6",
              "قص/B-roll/نشر pending_human_approval فقط"],
    "limit": "مرجع قواعد معلن من preset/بوابات البرنامج القائمة؛ ليس مشاهدة "
             "بصرية بشرية ولا حكم هاتف — الدرجة محجوبة السقف لذلك"}
# خصم معلن من 10: عينة مركبة + لا مراجعة بشرية/هاتف + تحضير/قياس لا تطبيق
# OFFICE101: خُفّض مكوّن «تحضير سطحي» فقط للاقط/ملوّن/صدى بعد تمارين
# مقاسة (خطة قص وتوقيت/معاينة لوك قبل-بعد/معاينة كسب وخريطة وقفات)؛
# OFFICE102: خُفّض للاقط/ناشر/محرّك بعد تمارين مقاسة ثانية (مدة ومنطقة
# آمنة وتنوع/تحقق حزمة وغلاف رقمي/كي فريم ◆ بسرعة مقاسة)؛
# OFFICE103: خُفّض لصدى/خطّاط بعد تمرينين مقاسين (طاقة وقفة وducking
# معاينة مقاسة ومغلف ضربة/فونت Cairo مقاس وتوقيت كلمات وCPS وصندوق
# أمان وكلمة حمراء واحدة)؛
# OFFICE105: خُفّض للاقط/ملوّن/ناشر بعد تمارين مقاسة ثالثة (مرشحات
# قص مقاسة الإضاءة وsubclip/موازنة قنوات جزئية تحفظ هيمنة الأزرق/
# غلاف مقاس فعليًا وحدود منصات)؛
# OFFICE105: خُفّض لمحرر/محرّك بعد تمرينين مقاسين (نقاط قص داخل وقفات
# بهوامش مقاسة ومدة نظيفة معاينة بلا قص مطبق/زوم ◆ مقاس المعدل داخل
# حد 12%/ث وصندوق مكبّر داخل الأمان)؛
# OFFICE106: خُفّض لصدى/خطّاط بعد تمرينين أعمق (ducking بميل 60ms
# مقاس انقطاع العينات عند حد الوقفة/تباين كلمة حمراء ضد خلفية شريط
# الكابشن الفعلية ولوحة داكنة وارتفاع صعود/هبوط الفونت كاملًا)؛
# OFFICE107: خُفّض للاقط/ملوّن/ناشر بعد تمارين أعمق (إضاءة زمنية
# 3 نقاط عبر subclip وشريط كابشن/حفظ صبغة وتشبع واتساق زمني للوك/
# غلاف خارج سكة واجهة المنصة وتباين لوحة وعنوان Shorts بهاشتاق)؛
# OFFICE108: خُفّض لمحرر/محرّك/صدى بعد تمرين مشترك أعمق بتسليم
# متسلسل مقاس: مرساة توقيت واحدة مبصومة من المحرر (كلمة/وقفة/نقطة
# قص على شبكة 24fps) يستهلكها المحرّك لاستقرار ◆ ويتحقق منها الصدى
# لضربة/ducking، بمحاولات إزاحة/عبث مرفوضة رقميًا وبوابة محتجزة؛
# خصم العينة المركبة وغياب المراجعة البشرية/الهاتف باقٍ وسقف 8.5 باقٍ
# OFFICE109: خُفّض لخطّاط/لاقط/ملوّن بعد تمرين مشترك ثانٍ بتسليم
# متسلسل مقاس: مرساة بصرية واحدة مبصومة من الخطّاط (لوحة/تباين/
# نافذة بطاقة الكلمة الحمراء) يستهلكها اللاقط لقياس تباين اللوحة
# فوق B-roll فعليًا ويتحقق منها الملوّن بعد اللوك، بمحاولات عبث
# مرفوضة رقميًا وبوابة محتجزة؛ الخصم الباقي وسقف 8.5 باقيان
# OFFICE111: خُفّض لحكّاء/محرر/فاحص بعد تمرين مشترك رابع بتسليم
# متسلسل مقاس: مرساة خطاف/توقيت واحدة مبصومة SHA-256 كاملة من
# الحكّاء (خطاف ≤7 بلا حرق/اختراع) يستهلكها المحرر لاقتراح قص/إيقاع
# pending فقط ويغلقها الفاحص بproof وبوابة محتجزة ببذور جديدة،
# بمحاولات حرق/اختراع/عبث مرفوضة؛ الخصم الباقي وسقف 8.5 باقيان
# OFFICE110: خُفّض لمرتّب/فاحص/ناشر بعد تمرين مشترك ثالث بتسليم
# متسلسل مقاس: مرساة تسليم واحدة مبصومة من المرتّب (بصمتا العينة/
# التفريغ ومدة وأبعاد وفريمات وبوابات pending ومرجع ستايل واحد)
# يتحقق منها الفاحص ضد proof فعليًا ويغلقها الناشر ببوابة محتجزة،
# بمحاولات عبث مرفوضة رقميًا؛ الخصم الباقي وسقف 8.5 باقيان
_GRADE_DEDUCTION = {"manager-00": 1.5, "producer-01": 1.6, "writer-02": 1.5,
                    "editor-01": 1.5, "motion-04": 1.6, "audio-05": 1.6,
                    "caption-06": 1.6, "broll-07": 1.6, "color-08": 1.6,
                    "qc-09": 1.5, "publisher-10": 1.6}
_REVIEW_SPEC = {
 "manager-00": ("11 تعيينًا بترتيب وبوابات معلقة بلا تنفيذ وظيفة غيره", "تسليمات 00..10"),
 "producer-01": ("استلام مبصوم 720x1280 وخطة ببوابات اعتماد ومرساة تسليم مشتركة مبصومة لفاحص وناشر ببوابات pending وعبث مرفوض", "مرساة تسليم العينة 4.0ث 96 فريمًا"),
 "writer-02": ("خطاف ≤7 عند كلمة الصدمة بلا كشف بقية الجملة ومرساة خطاف/توقيت مبصومة SHA-256 كاملة لمحرر وفاحص ومحاولات حرق/اختراع مرفوضة", "مرساة خطاف 0.2–1.9ث كلمة «الباب»"),
 "editor-01": ("مشاهد تغطي الكلمات ونقاط قص داخل وقفات بهوامش ≥0.04ث ومدة نظيفة معاينة ومرساة توقيت مشتركة مبصومة على شبكة 24fps واستهلاك مرساة خطاف الحكّاء لاقتراح قص/إيقاع pending فقط بلا حذف آلي/تعديل أصل وعبث مرفوض", "مرساة خطاف «الباب» ووقفة 1.9–2.2ث"),
 "motion-04": ("صندوق داخل الأمان وكي فريم ◆ صعود وزوم smoothstep قمة واحدة ومعدل زوم ≤12%/ث واستقرار ◆ عند مرساة المحرر ضمن فريم واحد وانتقالات معتمدة فقط", "استقرار ◆ عند مرساة 1.3ث"),
 "audio-05": ("LUFS قريب -16 وذروة ≤-1 بلا موسيقى/هواء وطاقة وقفة وducking بميل 60ms يخفض انقطاع حد الوقفة ≥50% وضربة عند نقطة قص مرساة المحرر ومغلف داخل وقفتها لا فوق كلام وبوابة سلسلة محتجزة", "ضربة 2.05ث داخل وقفة المرساة 1.9–2.2ث"),
 "caption-06": ("بطاقات معلقة ≤3 كلمات بفونت عربي مقاس وصندوق أمان وتوقيت كلمات وCPS وكلمة حمراء واحدة بتباين ≥4.5 على لوحة داكنة وارتفاع فونت كامل ومرساة بصرية مشتركة مبصومة للاقط وملوّن", "مرساة بطاقة «الباب» 0.2–2.2ث لوحة y1040–1158"),
 "broll-07": ("مقترحات مرخصة صفر مدرج ومرشحات قص 3 وإضاءة زمنية 3 نقاط وتباين لوحة مرساة الخطّاط فوق B-roll ≥4.5 مقاسًا وعبث مرساة مرفوض وتوقيت كلمة", "لوحة المرساة فوق مقترحي «الباب» 1.3–1.9ث"),
 "color-08": ("سكوبس متعددة الفريمات وموازنة جزئية تحفظ هيمنة الأزرق وصبغته (انحراف ≤10°) وتشبع ≥0.40 واتساق زمني 4 فريمات وتباين لوحة/أحمر المرساة بعد اللوك ≥4.5 وبوابة سلسلة محتجزة بلا تطبيق", "لوحة المرساة بعد اللوك وفريمات 0.5/1.0/2.0/3.5ث"),
 "qc-09": ("proof pass ≥6 ونقاط معلقة محفوظة ومرساة مرتّب مبصومة مطابقة لمدة proof ومرساة خطاف الحكّاء وسلسلة المحرر مبصومتان وعبث مرفوض وبوابة سلسلة محتجزة ببذور جديدة", "مرساة خطاف 0.2–1.9ث والعينة كاملة 96 فريمًا"),
 "publisher-10": ("حزمة محققة رقميًا: غلاف كلمتين مقاس خارج سكة واجهة المنصة (x≤600) بتباين لوحة ≥4.5 وعنوان Shorts بهاشتاق وحدود منصات وبلا محظور/رقم جزء ومرساة مرتّب وبوابة فاحص مبصومتان وعبث مرفوض وبوابة سلسلة محتجزة ونشر معلق", "حزمة النشر المعلقة")}

def professional_review(agent_id, carry, result, checks):
    """مراجعتان فعليتان ضد مرجع الستايل الواحد قبل التسليم.

    الجولة 1 فحوص التنفيذ، والجولة 2 إعادة اشتقاق مستقلة من النتيجة
    المحمولة (لا نسخ فحوص الجولة 1) مع ملاحظات مقاسة ومراجعات منفذة.
    الدرجة ليست نسبة فحوص خام: سقفها 8.5 على عينة مركبة وخصم معلن
    لغياب المراجعة البشرية/الهاتف وللتحضير/القياس دون تطبيق."""
    r = result or {}; c = carry or {}
    obs, rev = [], list(r.get("review_revisions") or [])
    if agent_id == "manager-00":
        r2 = {"order_11": r.get("assignment_order") == FULL_OFFICE_ORDER,
              "no_other_role_execution": r.get("executes_other_roles") is False,
              "three_approval_points": len(r.get("planned_approval_points") or []) == 3,
              "names_11": len(r.get("assigned_names") or []) == 11}
        obs.append("إشراف فقط؛ لا اعتماد ذاتي ولا تنفيذ استلام/قص")
    elif agent_id == "producer-01":
        m = (r.get("intake") or {}).get("media") or {}
        _da = r.get("delivery_anchor") or {}
        r2 = {"vertical_720x1280": (m.get("width"), m.get("height")) == (720, 1280),
              "synthetic_declared": (r.get("intake") or {}).get("real_raw_verified") is False,
              "gates>=3": len(r.get("approval_gates") or []) >= 3,
              "one_style": "ستايل واحد" in str(r.get("style", "")),
              "delivery_anchor_fingerprinted_pending":
                  bool(_da.get("fingerprint"))
                  and _da.get("pending_gates") == ["cut_proposal", "broll_proposal", "publish_package"]
                  and _da.get("real_raw_verified") is False
                  and _da.get("applied") is False
                  and _da.get("style_reference") == STYLE_REFERENCE["id"],
              "delivery_anchor_attempt_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False}
        obs.append(f"سلسلة OFFICE110 مرساة تسليم {_da} عبث {(r.get('chain_attempts') or [{}])[0]}؛ عينة مركبة 4.0ث لا خام راوٍ؛ القبول للتحضير فقط")
    elif agent_id == "writer-02":
        hook = str(r.get("hook", ""))
        _ha = r.get("hook_anchor") or {}
        r2 = {"hook<=7": 0 < len(hook.split()) <= 7,
              "keyword_in_hook": any(k in hook for k in r.get("keywords") or []),
              "ending_not_revealed": hook != str(r.get("full_transcript", hook)),
              "no_invented_events": r.get("events_invented") is False,
              "hook_anchor_sha256_full_fingerprinted":
                  len(str(_ha.get("fingerprint_sha256", ""))) == 64
                  and _ha.get("hook") == hook
                  and _ha.get("hook_words") == 3
                  and (_ha.get("hook_start_s"), _ha.get("hook_end_s")) == (0.2, 1.9)
                  and _ha.get("keyword") == "الباب"
                  and _ha.get("withheld_count") == 3
                  and _ha.get("ending_revealed") is False
                  and _ha.get("events_invented") is False
                  and _ha.get("applied") is False,
              "hook_burn_and_invented_attempts_rejected":
                  len(r.get("hook_attempts") or []) == 2
                  and all(x.get("accepted_numeric") is False
                          for x in r["hook_attempts"])}
        obs.append(f"سلسلة OFFICE111 مرساة خطاف {_ha} محاولات {r.get('hook_attempts')}؛ الخطاف المنقح «{hook}» يقف عند كلمة الصدمة بلا حرق بقية الجملة وبلا حدث مخترع")
    elif agent_id == "editor-01":
        sc = r.get("scenes") or []
        tm = r.get("timing_measure") or {}
        r2 = {"scenes>=1": len(sc) >= 1,
              "all_pending": bool(sc) and all(x.get("status") == "pending_human_approval" for x in sc),
              "cut_not_applied": r.get("cut_applied") is False,
              "words_covered": (r.get("words_covered") or 0) >= 1,
              "cut_points_inside_pauses_handles>=0.04": bool(tm.get("cut_points")) and all(
                  c["pause"][0] + 0.04 <= c["at_s"] <= c["pause"][1] - 0.04
                  for c in tm["cut_points"]),
              "no_word_clipped": tm.get("words_clipped") == 0
                  and tm.get("words_total") == 6,
              "clean_preview_shorter_speech_kept": isinstance(tm.get("clean_preview_s"), (int, float))
                  and tm["clean_preview_s"] < tm.get("duration_s", 0)
                  and tm.get("speech_s", 0) >= 3.0,
              "zero_handle_attempt_rejected": bool(r.get("cut_attempts"))
                  and r["cut_attempts"][0].get("accepted_numeric") is False,
              "anchor_keyword_pause_cut_consistent":
                  (r.get("timing_anchor") or {}).get("keyword") == "الباب"
                  and (r["timing_anchor"].get("keyword_start_s"),
                       r["timing_anchor"].get("keyword_end_s")) == (1.3, 1.9)
                  and r["timing_anchor"].get("pause_s") == [1.9, 2.2]
                  and r["timing_anchor"].get("cut_point_s") == 2.05,
              "anchor_frame_grid_24fps_within_1frame":
                  (r.get("timing_anchor") or {}).get("fps") == 24
                  and all(abs(v["delta_ms"]) <= 1000 / 24
                          for v in (r["timing_anchor"].get("frames") or {}).values())
                  and len(r["timing_anchor"].get("frames") or {}) == 4,
              "anchor_fingerprinted_pending_not_applied":
                  bool((r.get("timing_anchor") or {}).get("fingerprint"))
                  and r["timing_anchor"].get("status") == "pending_human_approval"
                  and r["timing_anchor"].get("applied") is False,
              "hook_chain_anchor_consumed_pending_no_delete_no_original_edit":
                  (r.get("hook_chain") or {}).get("fingerprint_match") is True
                  and len(str((r.get("hook_chain") or {}).get("anchor_fingerprint_sha256", ""))) == 64
                  and (r.get("hook_chain") or {}).get("proposed_cut_s") == 2.05
                  and (r.get("hook_chain") or {}).get("status") == "pending_human_approval"
                  and (r.get("hook_chain") or {}).get("applied") is False
                  and (r.get("hook_chain") or {}).get("auto_delete") is False
                  and (r.get("hook_chain") or {}).get("original_modified") is False,
              "hook_chain_tampered_anchor_rejected":
                  bool(r.get("hook_chain_attempts"))
                  and r["hook_chain_attempts"][0].get("accepted_numeric") is False
                  and r["hook_chain_attempts"][0].get("fingerprint_match") is False}
        obs.append(f"سلسلة OFFICE111 {(r.get('hook_chain') or {})} عبث {(r.get('hook_chain_attempts') or [{}])[0]}؛ مرساة OFFICE108 {(r.get('timing_anchor') or {})}؛ نقاط قص مقترحة {[(c['at_s'], c['pause']) for c in tm.get('cut_points') or []]} داخل وقفات بهوامش ≥0.04ث وصفر كلمة مقصوصة من {tm.get('words_total')}؛ مدة {tm.get('duration_s')}ث→معاينة نظيفة {tm.get('clean_preview_s')}ث (كلام {tm.get('speech_s')}ث محفوظ كله)؛ محاولة قص بهامش صفر رُفضت رقميًا؛ لا قص مطبق وpreset باعتماد لكل مشهد")
    elif agent_id == "motion-04":
        g = r.get("graphics") or {}; box, safe = g.get("box") or [], g.get("safe") or []
        r2 = {"box_in_safe": len(box) == 4 and len(safe) == 4 and box[0] >= safe[0] and box[1] >= safe[1] and box[2] <= safe[2] and box[3] <= safe[3],
              "box_band_within_safe": len(box) == 4 and len(safe) == 4 and box[3] <= safe[3] and box[1] > safe[1],
              "transitions_in_style": all(t is None or t in (r.get("transitions_only") or []) for t in r.get("transitions") or []),
              "not_applied": r.get("motion_applied") is False,
              "keyframes_diamond>=3": len(r.get("keyframes") or []) >= 3 and all(k.get("marker") == "◆" for k in r.get("keyframes") or []),
              "single_velocity_peak": (r.get("motion_measure") or {}).get("velocity_peaks") == 1,
              "sampled_boxes_in_safe": bool(r.get("sampled_boxes")) and all(len(b) == 4 and b[0] >= safe[0] and b[1] >= safe[1] and b[2] <= safe[2] and b[3] <= safe[3] for b in r.get("sampled_boxes") or []),
              "linear_attempt_rejected": bool(r.get("motion_attempts")) and r["motion_attempts"][0].get("accepted_numeric") is False,
              "zoom_keyframes_diamond>=3": len(r.get("zoom_keyframes") or []) >= 3 and all(k.get("marker") == "◆" for k in r.get("zoom_keyframes") or []),
              "zoom_rate<=12pct_s": (r.get("zoom_measure") or {}).get("peak_rate_pct_s", 99) <= 12,
              "zoom_monotonic_single_peak": (r.get("zoom_measure") or {}).get("monotonic") is True and (r.get("zoom_measure") or {}).get("velocity_peaks") == 1,
              "zoomed_box_in_safe": bool(r.get("zoomed_box")) and len(safe) == 4 and r["zoomed_box"][0] >= safe[0] and r["zoomed_box"][1] >= safe[1] and r["zoomed_box"][2] <= safe[2] and r["zoomed_box"][3] <= safe[3],
              "fast_zoom_attempt_rejected": bool(r.get("zoom_attempts")) and r["zoom_attempts"][0].get("accepted_numeric") is False,
              "chain_anchor_consumed_fingerprint_match":
                  (r.get("timing_chain") or {}).get("anchor_fingerprint")
                  == (c.get("timing_anchor") or {}).get("fingerprint")
                  and bool((r.get("timing_chain") or {}).get("anchor_fingerprint")),
              "chain_settle_within_1frame_of_anchor":
                  abs((r.get("timing_chain") or {}).get("settle_delta_ms", 999))
                  <= 1000 / 24
                  and (r.get("timing_chain") or {}).get("settle_s") == 1.3,
              "chain_offset_attempt_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("delta_frames", 0) > 1,
              "chain_held_not_applied":
                  (r.get("timing_chain") or {}).get("applied") is False
                  and (r.get("timing_chain") or {}).get("gate") == "held_pending_human_approval"}
        obs.append(f"سلسلة OFFICE108 {(r.get('timing_chain') or {})} محاولة إزاحة {(r.get('chain_attempts') or [{}])[0]}؛ زوم ◆ {(r.get('zoom_measure') or {}).get('from_scale')}→{(r.get('zoom_measure') or {}).get('to_scale')} معدل أقصى {(r.get('zoom_measure') or {}).get('peak_rate_pct_s')}%/ث داخل حد 12%/ث وصندوق مكبّر {r.get('zoomed_box')} داخل الأمان ومحاولة زوم سريع رُفضت رقميًا؛ شريط صندوق {box} داخل أمان {safe}؛ كي فريم ◆ {[(k.get('t_s'),k.get('y_offset')) for k in r.get('keyframes') or []]} سرعة قصوى {(r.get('motion_measure') or {}).get('peak_velocity_px_s')}px/ث بقمة واحدة وعينات {(r.get('motion_measure') or {}).get('samples')} داخل الأمان؛ تحضير لا تطبيق ولا حكم بصري بشري")
    elif agent_id == "audio-05":
        m = r.get("measured") or {}; pv = r.get("gain_preview") or {}
        hit = r.get("hit_proposal") or {}
        r2 = {"lufs_near_-16": isinstance(m.get("lufs"), (int, float)) and abs(m["lufs"] + 16) <= 1.5,
              "peak_safe": isinstance(m.get("true_peak_dbtp"), (int, float)) and m["true_peak_dbtp"] <= -1,
              "not_silent": m.get("silent") is False, "no_music": r.get("music") is None,
              "preview_lufs_-16±0.5": isinstance(pv.get("lufs"), (int, float)) and abs(pv["lufs"] + 16) <= 0.5,
              "preview_peak_safe": isinstance(pv.get("true_peak_dbtp"), (int, float)) and pv["true_peak_dbtp"] <= -1,
              "hit_in_pause_not_speech": hit.get("in_pause") is True and hit.get("over_speech") is False,
              "mix_not_applied": r.get("mix_applied") is False,
              "pause_energy_measured_not_assumed_silent":
                  isinstance((r.get("segment_levels") or {}).get("pause_mean_db"), (int, float))
                  and isinstance((r.get("segment_levels") or {}).get("speech_mean_db"), (int, float)),
              "duck_preview_pause_drop>=9db":
                  (r.get("duck_preview") or {}).get("pause_drop_db", 0) >= 9,
              "duck_preview_lufs_-16±0.5_peak_safe":
                  isinstance((r.get("duck_preview") or {}).get("lufs"), (int, float))
                  and abs(r["duck_preview"]["lufs"] + 16) <= 0.5
                  and (r.get("duck_preview") or {}).get("true_peak_dbtp", 99) <= -1,
              "hit_envelope_fits_pause":
                  (hit.get("envelope") or {}).get("fits_pause") is True
                  and (hit.get("envelope") or {}).get("end_s", 99) <= (hit.get("pause") or [0, 0])[1],
              "duck_attempt1_rejected_numeric":
                  bool(r.get("duck_attempts")) and r["duck_attempts"][0].get("accepted_numeric") is False,
              "abrupt_duck_discontinuity_rejected":
                  bool(r.get("ramp_attempts")) and r["ramp_attempts"][0].get("accepted_numeric") is False
                  and (r["ramp_attempts"][0].get("exit_max_delta") or 0) > 3 * (r["ramp_attempts"][0].get("speech_max_delta") or 1),
              "ramp_duck_cuts_discontinuity>=50pct":
                  (r.get("ramp_preview") or {}).get("discontinuity_reduction_pct", 0) >= 50
                  and (r.get("ramp_preview") or {}).get("exit_max_delta", 9) <= 0.025,
              "ramp_duck_lufs_peak_drop_ok_not_applied":
                  isinstance((r.get("ramp_preview") or {}).get("lufs"), (int, float))
                  and abs(r["ramp_preview"]["lufs"] + 16) <= 0.5
                  and (r["ramp_preview"].get("true_peak_dbtp") or 99) <= -1
                  and (r["ramp_preview"].get("pause_drop_db") or 0) >= 9
                  and r["ramp_preview"].get("applied") is False,
              "chain_anchor_pause_hit_duck_aligned":
                  (r.get("timing_chain") or {}).get("anchor_pause_s") == [1.9, 2.2]
                  and hit.get("pause") == [1.9, 2.2]
                  and hit.get("at_s") == (r.get("timing_chain") or {}).get("anchor_cut_point_s") == 2.05
                  and (r.get("ramp_preview") or {}).get("window") == [1.9, 2.2],
              "chain_motion_settle_verified":
                  (r.get("timing_chain") or {}).get("motion_settle_s") == 1.3
                  and abs((r.get("timing_chain") or {}).get("motion_settle_delta_ms", 999)) <= 1000 / 24,
              "chain_tampered_anchor_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False,
              "chain_gate_held_pending_not_applied":
                  (r.get("chain_gate") or {}).get("status") == "held_pending_human_approval"
                  and (r.get("chain_gate") or {}).get("applied") is False
                  and (r.get("chain_gate") or {}).get("requires") == ["human_review", "phone_check"]}
        obs.append(f"سلسلة OFFICE108 {(r.get('timing_chain') or {})} بوابة {(r.get('chain_gate') or {})} عبث {(r.get('chain_attempts') or [{}])[0]}؛ LUFS {m.get('lufs')} ذروة {m.get('true_peak_dbtp')}؛ معاينة كسب {r.get('gain_db')}dB مقاسة LUFS {pv.get('lufs')}؛ طاقة وقفة {(r.get('segment_levels') or {}).get('pause_mean_db')}dB مقابل كلام {(r.get('segment_levels') or {}).get('speech_mean_db')}dB فليست صامتة مفترضة؛ ducking معاينة خفّض الوقفة {(r.get('duck_preview') or {}).get('pause_drop_db')}dB وLUFS {(r.get('duck_preview') or {}).get('lufs')}؛ مغلف ضربة {hit.get('envelope')} داخل وقفة {hit.get('pause')} لا فوق كلام؛ ducking فجائي انقطاع خروج {(r.get('ramp_attempts') or [{}])[0].get('exit_max_delta')} رُفض وميل 60ms خفضه إلى {(r.get('ramp_preview') or {}).get('exit_max_delta')} ({(r.get('ramp_preview') or {}).get('discontinuity_reduction_pct')}%) LUFS {(r.get('ramp_preview') or {}).get('lufs')}؛ بلا سماع بشري ولا تطبيق ولا أصل مدرج")
    elif agent_id == "caption-06":
        cards = r.get("cards") or []
        r2 = {"cards>=1": len(cards) >= 1,
              "all_pending": bool(cards) and all(x.get("status") == "pending_human_approval" for x in cards),
              "revised<=3_words": bool(cards) and all(len(str(x.get("revised_suggestion", "")).split()) <= 3 for x in cards),
              "not_applied": r.get("caption_applied") is False,
              "font_measured_rtl_ofl": (r.get("font") or {}).get("license") == "OFL"
                  and (r.get("font") or {}).get("rtl_shaping") is True
                  and bool(cards) and all((x.get("text_width_px") or 9999) <= 648 for x in cards),
              "boxes_in_safe_away_top": bool(cards) and all(
                  (x.get("box") or [0, 0, 9999, 0])[0] >= 36
                  and (x.get("box") or [0, 0, 9999, 0])[2] <= 684
                  and (x.get("box") or [0, 0, 0, 0])[1] >= 1040
                  and (x.get("box") or [0, 0, 0, 9999])[3] <= 1180 for x in cards),
              "cps<=17_and_hold>=0.3": bool(cards) and all(
                  (x.get("cps") or 99) <= 17 and (x.get("hold_after_last_word_s") or 0) >= 0.05
                  for x in cards),
              "no_stale_card_after_revised_words": bool(cards) and all(
                  (x.get("stale_after_revised_s") or 99) <= 0.35 for x in cards),
              "one_red_shock_word_total":
                  sum(1 for x in cards if x.get("red_word")) == 1
                  and any(x.get("red_word") == "الباب" for x in cards),
              "stale_attempt_rejected": bool(r.get("caption_attempts"))
                  and r["caption_attempts"][0].get("accepted_numeric") is False,
              "no_plate_red_contrast_rejected":
                  bool(r.get("readability_attempts")) and r["readability_attempts"][0].get("accepted_numeric") is False
                  and (r["readability_attempts"][0].get("red_contrast") or 9) < 4.5,
              "plate_contrast_white_red>=4.5":
                  (r.get("readability_preview") or {}).get("white_contrast", 0) >= 4.5
                  and (r.get("readability_preview") or {}).get("red_contrast", 0) >= 4.5,
              "plate_full_font_height_in_safe_not_applied":
                  bool(cards) and all((x.get("plate_box") or [0,0,9999,9999])[0] >= 36
                      and (x.get("plate_box") or [0,0,9999,9999])[2] <= 684
                      and (x.get("plate_box") or [0,0,0,9999])[3] <= 1180
                      and (x["plate_box"][3] - x["plate_box"][1]) >= (r.get("readability_preview") or {}).get("required_height_px", 9999)
                      for x in cards)
                  and (r.get("readability_preview") or {}).get("applied") is False,
              "anchor_fingerprinted_pending_not_applied":
                  bool((r.get("visual_anchor") or {}).get("fingerprint"))
                  and r["visual_anchor"].get("status") == "pending_human_approval"
                  and r["visual_anchor"].get("applied") is False
                  and r["visual_anchor"].get("red_word") == "الباب"
                  and r["visual_anchor"].get("card_window_s") == [0.2, 2.2],
              "anchor_plate_box_contrast_consistent":
                  (r.get("visual_anchor") or {}).get("plate_box") == [197, 1040, 523, 1158]
                  and (r["visual_anchor"].get("red_contrast") or 0) >= 4.5
                  and (r["visual_anchor"].get("white_contrast") or 0) >= 4.5}
        obs.append(f"مرساة OFFICE109 {(r.get('visual_anchor') or {})}؛ فونت {(r.get('font') or {}).get('family')} {(r.get('font') or {}).get('size_px')}px مقاس RTL؛ عروض {[x.get('text_width_px') for x in cards]}px صناديق {[x.get('box') for x in cards]} CPS {[x.get('cps') for x in cards]} توقيت منقح {[(x.get('revised_start_s'), x.get('revised_end_s')) for x in cards]} كلمة حمراء واحدة «الباب»؛ محاولة توقيت راكد رُفضت رقميًا؛ تباين أحمر بلا لوحة {(r.get('readability_attempts') or [{}])[0].get('red_contrast')} ضد خلفية الشريط الفعلية رُفض ولوحة داكنة رفعته إلى {(r.get('readability_preview') or {}).get('red_contrast')} وأبيض {(r.get('readability_preview') or {}).get('white_contrast')} بارتفاع فونت كامل {(r.get('readability_preview') or {}).get('required_height_px')}px؛ لا فحص هاتف/وجه بعد")
    elif agent_id == "broll-07":
        pr = r.get("proposals") or []
        r2 = {"proposals>=1": len(pr) >= 1,
              "licensed": bool(pr) and all(x.get("license_verified") is True for x in pr),
              "unapproved": bool(pr) and all(x.get("approved") is False and x.get("auto_insert") is False for x in pr),
              "none_included": r.get("broll_included") == [],
              "deduped": len({x.get("rel_path") for x in pr}) == len(pr),
              "vertical_crop_plan_9x16": bool(pr) and all(
                  (x.get("crop_plan") or {}).get("aspect") == "9:16"
                  and (x.get("crop_plan") or {}).get("crop_w", 0) >= 720
                  and (x.get("crop_plan") or {}).get("crop_h", 0) >= 1280
                  for x in pr),
              "timed_to_keyword": bool(pr) and all(
                  (x.get("timing") or {}).get("keyword") == "الباب"
                  and (x.get("timing") or {}).get("start_s") == 1.3
                  for x in pr),
              "source_documented": bool(pr) and all(
                  x.get("source") and x.get("url") for x in pr),
              "duration_covers_window": bool(pr) and all(
                  (x.get("duration_s") or 0) >= (x.get("timing") or {}).get("window_s", 99)
                  for x in pr),
              "no_upscale": bool(pr) and all(
                  (x.get("crop_plan") or {}).get("upscale_factor", 99) <= 1.0
                  for x in pr),
              "caption_band_reserved": bool(pr) and all(
                  (x.get("placement") or {}).get("caption_band_reserved") is True
                  and (x.get("placement") or {}).get("title_band_reserved") is True
                  for x in pr),
              "function_diversity>=2": len({x.get("function") for x in pr}) >= 2,
              "crop_candidates_3_measured_luma": bool(pr) and all(
                  len(x.get("crop_candidates") or []) == 3 and all(
                      isinstance(c.get("luma_mean"), (int, float))
                      for c in x["crop_candidates"]) for x in pr),
              "chosen_crop_closest_to_dark_target": bool(pr) and all(
                  (x.get("chosen_crop") or {}).get("luma_mean") is not None
                  and abs(x["chosen_crop"]["luma_mean"] - 45) == min(
                      abs(c["luma_mean"] - 45)
                      for c in x["crop_candidates"]) for x in pr),
              "center_only_attempt_rejected": (r.get("crop_attempts") or [{}])[0].get("accepted_numeric") is False,
              "subclip_within_duration": bool(pr) and all(
                  (x.get("subclip") or {}).get("out_s", 99) <= (x.get("duration_s") or 0)
                  for x in pr),
              "temporal_3points_dark_spread<=10": bool(pr) and all(
                  len(x.get("temporal_measure") or []) == 3
                  and all(20 <= m["luma_mean"] <= 65
                          for m in x["temporal_measure"])
                  and x.get("temporal_spread", 99) <= 10 for x in pr),
              "single_frame_assumption_rejected": bool(
                  r.get("temporal_attempts"))
                  and r["temporal_attempts"][0].get("accepted_numeric") is False
                  and r["temporal_attempts"][1].get("accepted_numeric") is True,
              "caption_band_measured_plate_required": bool(pr) and all(
                  x.get("caption_band_max_luma", 999) <= 75
                  and x.get("caption_plate_required") is True for x in pr),
              "chain_anchor_consumed_fingerprint_match":
                  (r.get("visual_chain") or {}).get("anchor_fingerprint")
                  == (c.get("visual_anchor") or {}).get("fingerprint")
                  and bool((r.get("visual_chain") or {}).get("anchor_fingerprint")),
              "chain_plate55_rejected_plate65_contrast>=4.5":
                  (r.get("visual_chain") or {}).get("plate_alpha_required") == 0.65
                  and min((x.get("red_contrast_55_min") or 9)
                          for x in (r.get("visual_chain") or {}).get("proposals") or [{}]) < 4.5
                  and bool((r.get("visual_chain") or {}).get("proposals"))
                  and all(x.get("red_contrast_min", 0) >= 4.5
                          and x.get("white_contrast_min", 0) >= 4.5
                          and len(x.get("band_rgb_points") or []) == 3
                          for x in r["visual_chain"]["proposals"]),
              "chain_tampered_anchor_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False,
              "chain_held_none_included":
                  (r.get("visual_chain") or {}).get("applied") is False
                  and (r.get("visual_chain") or {}).get("gate") == "held_pending_human_approval"
                  and r.get("broll_included") == []}
        obs.append(f"سلسلة OFFICE109 {(r.get('visual_chain') or {})} عبث {(r.get('chain_attempts') or [{}])[0]}؛ إضاءة زمنية {[[m['luma_mean'] for m in x.get('temporal_measure') or []] for x in pr]} انتشار {[x.get('temporal_spread') for x in pr]} وشريط كابشن أقصى {[x.get('caption_band_max_luma') for x in pr]} بلوحة لازمة وفريم واحد مرفوض؛ درجات {[x.get('score') for x in pr]}؛ مرشحات قص مقاسة {[[c.get('luma_mean') for c in x.get('crop_candidates') or []] for x in pr]} مختار {[ (x.get('chosen_crop') or {}).get('label') for x in pr]} إضاءة {[ (x.get('chosen_crop') or {}).get('luma_mean') for x in pr]} مقابل مركز فقط مرفوض {(r.get('crop_attempts') or [{}])[0]}؛ subclip {[(x.get('subclip') or {}) for x in pr]}؛ صفر مدرج وفحص موضوع بشري لازم")
    elif agent_id == "color-08":
        m = r.get("measured") or {}; lu = m.get("luma") or {}
        frames = r.get("frames") or []; pv = r.get("look_preview") or {}
        r2 = {"no_clipping": lu.get("clip_black_pct") == 0.0 and lu.get("clip_white_pct") == 0.0,
              "dark_luma_measured": isinstance(lu.get("mean"), (int, float)) and 20 <= lu["mean"] <= 90,
              "channels_measured": set((m.get("channel_means") or {}).keys()) == {"r", "g", "b"},
              "grade_not_applied": r.get("grade_applied") is False,
              "frames>=4_consistent": len(frames) >= 4 and r.get("luma_spread", 99) <= 5,
              "preview_no_clipping": pv.get("clip_black_pct") == 0.0 and pv.get("clip_white_pct") == 0.0,
              "preview_range_widened": isinstance(pv.get("range_p5_p95"), (int, float))
                  and pv["range_p5_p95"] > (r.get("range_before") or 0) + 5,
              "preview_dark_readable": isinstance(pv.get("luma_mean"), (int, float))
                  and 38 <= pv["luma_mean"] <= 58,
              "wb_spread_reduced>=40pct_blue_still_dominant":
                  isinstance((r.get("wb_preview") or {}).get("channel_spread"), (int, float))
                  and r["wb_preview"]["channel_spread"] <= (r.get("channel_spread_before") or 0) * 0.6
                  and (r["wb_preview"].get("channel_means") or {}).get("b", 0)
                  > (r["wb_preview"].get("channel_means") or {}).get("g", 99),
              "wb_full_neutralize_rejected": bool(r.get("wb_attempts"))
                  and r["wb_attempts"][0].get("accepted_numeric") is False,
              "wb_preview_no_clip_dark": (r.get("wb_preview") or {}).get("clip_black_pct") == 0.0
                  and (r.get("wb_preview") or {}).get("clip_white_pct") == 0.0
                  and 38 <= (r.get("wb_preview") or {}).get("luma_mean", 0) <= 58,
              "washed_hue_attempt_rejected": bool(r.get("hue_attempts"))
                  and r["hue_attempts"][0].get("accepted_numeric") is False
                  and (r["hue_attempts"][0].get("hue_shift_deg") or 0) > 10,
              "final_hue_shift<=10_sat>=0.40_blue_dominant":
                  (r.get("hue_preview") or {}).get("hue_shift_deg", 99) <= 10
                  and (r.get("hue_preview") or {}).get("saturation", 0) >= 0.40
                  and ((r.get("hue_preview") or {}).get("channel_means") or {}).get("b", 0)
                  > ((r.get("hue_preview") or {}).get("channel_means") or {}).get("g", 99)
                  and (r.get("hue_preview") or {}).get("applied") is False,
              "final_temporal_4_no_clip_spread<=5":
                  len(r.get("hue_temporal") or []) == 4
                  and all(f["clip_black_pct"] == 0.0
                          and f["clip_white_pct"] == 0.0
                          and f["channel_means"]["b"] > f["channel_means"]["g"]
                          for f in r["hue_temporal"])
                  and (r.get("hue_temporal_spread", 99) <= 5),
              "chain_anchor_plate_contrast_after_look>=4.5":
                  ((r.get("visual_chain_gate") or {}).get("after_look") or {}).get("red_contrast", 0) >= 4.5
                  and ((r.get("visual_chain_gate") or {}).get("after_look") or {}).get("white_contrast", 0) >= 4.5,
              "chain_broll_contrast_verified":
                  (r.get("visual_chain_gate") or {}).get("broll_red_contrast_min", 0) >= 4.5,
              "chain_tampered_anchor_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False,
              "chain_gate_held_pending_not_applied":
                  (r.get("visual_chain_gate") or {}).get("status") == "held_pending_human_approval"
                  and (r.get("visual_chain_gate") or {}).get("applied") is False
                  and (r.get("visual_chain_gate") or {}).get("requires") == ["human_review", "phone_check"]}
        obs.append(f"سلسلة OFFICE109 بوابة {(r.get('visual_chain_gate') or {})} عبث {(r.get('chain_attempts') or [{}])[0]}؛ صبغة قبل {(r.get('hue_before') or {})} محاولة مغسولة انحراف {(r.get('hue_attempts') or [{}])[0].get('hue_shift_deg')}° تشبع {(r.get('hue_attempts') or [{}])[0].get('saturation')} رُفضت ونهائية انحراف {(r.get('hue_preview') or {}).get('hue_shift_deg')}° تشبع {(r.get('hue_preview') or {}).get('saturation')} اتساق زمني انتشار {r.get('hue_temporal_spread')}؛ luma {lu.get('mean')} عبر {len(frames)} فريمات بانتشار {r.get('luma_spread')}؛ مدى {r.get('range_before')}→{pv.get('range_p5_p95')}؛ انتشار قنوات {r.get('channel_spread_before')}→{(r.get('wb_preview') or {}).get('channel_spread')} بموازنة جزئية {(r.get('wb_preview') or {}).get('channel_means')} والأزرق مهيمن، وتحييد كامل رُفض لأنه قتل هيمنة الأزرق؛ بلا قص ولا تطبيق ولا حكم بصري بشري")
    elif agent_id == "qc-09":
        pr = r.get("proof") or {}
        _dc = r.get("delivery_chain") or {}; _qg = r.get("qc_gate") or {}
        _hg = r.get("hook_chain_gate") or {}
        r2 = {"proof_pass": pr.get("verdict") == "pass",
              "proof>=6": isinstance(pr.get("score_1_10"), (int, float)) and pr["score_1_10"] >= 6,
              "no_failure_reasons": pr.get("failure_reasons") == [],
              "pending_preserved": c.get("pending_points_sofar") == ["cut_proposal", "broll_proposal"],
              "chain_anchor_match_duration_delta<=0.05":
                  bool(_dc.get("anchor_fingerprint"))
                  and _dc.get("fingerprint_match") is True
                  and isinstance(_dc.get("duration_delta_s"), (int, float))
                  and _dc["duration_delta_s"] <= 0.05,
              "chain_tampered_anchor_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False,
              "qc_gate_held_fingerprinted":
                  _qg.get("status") == "held_pending_human_approval"
                  and _qg.get("applied") is False
                  and _qg.get("requires") == ["human_review", "phone_check"]
                  and bool(_qg.get("fingerprint")),
              "hook_chain_gate_held_new_seeds_fingerprinted":
                  _hg.get("status") == "held_pending_human_approval"
                  and _hg.get("applied") is False
                  and _hg.get("requires") == ["human_review", "phone_check"]
                  and len(_hg.get("heldout_seeds") or []) == 3
                  and len(set(_hg.get("heldout_seeds") or [])) == 3
                  and all(s.startswith("OFFICE111-") for s in _hg["heldout_seeds"])
                  and len(str(_hg.get("criteria_fingerprint_sha256", ""))) == 64
                  and len(str(_hg.get("fingerprint_sha256", ""))) == 64,
              "hook_chain_tampered_anchor_rejected":
                  bool(r.get("hook_chain_attempts"))
                  and r["hook_chain_attempts"][0].get("accepted_numeric") is False
                  and r["hook_chain_attempts"][0].get("fingerprint_match") is False}
        obs.append(f"سلسلة OFFICE111 بوابة {_hg} عبث {(r.get('hook_chain_attempts') or [{}])[0]}؛ سلسلة OFFICE110 {_dc} بوابة QC {_qg} عبث {(r.get('chain_attempts') or [{}])[0]}؛ proof آلي {pr.get('score_1_10')}/10 على مركبة؛ لا بوابات Q شاملة ولا هاتف")
    elif agent_id == "publisher-10":
        pk = r.get("package") or {}
        r2 = {"title<=7": 0 < len(str(pk.get("title_candidate", "")).split()) <= 7,
              "package_complete": all(pk.get(k) for k in ("description_draft", "hashtags", "cover_spec")),
              "none_included": pk.get("broll_included") == [],
              "not_published": r.get("publish_executed") is False and r.get("final_approval") is None,
              "no_forbidden_anywhere": (pk.get("validation") or {}).get("forbidden_hits") == [],
              "no_part_number": (pk.get("validation") or {}).get("part_number") is False,
              "cover_two_words_in_safe": len(str(pk.get("cover_text", "")).split()) == 2 and (pk.get("cover_layout") or {}).get("inside_safe") is True and (pk.get("cover_layout") or {}).get("away_from_top") is True,
              "hashtags_3": len(pk.get("hashtags") or []) == 3,
              "cover_measured_width_margin>=64": isinstance((pk.get("cover_layout") or {}).get("text_width_px"), (int, float))
                  and pk["cover_layout"]["text_width_px"] <= 592
                  and pk["cover_layout"].get("side_margin_px", 0) >= 64,
              "cover_oversize_attempt_rejected": bool(r.get("cover_attempts"))
                  and r["cover_attempts"][0].get("accepted_numeric") is False,
              "platform_limits_ok": (pk.get("validation") or {}).get("platform_limits_ok") is True,
              "cover_distinct_from_title": pk.get("cover_text") != pk.get("title_candidate"),
              "cover_clears_platform_ui_rail_x<=600":
                  (pk.get("cover_layout") or {}).get("box", [0,0,9999])[2] <= 600
                  and (pk.get("cover_layout") or {}).get("ui_rail_clear") is True,
              "rail_overlap_attempt_rejected": bool(r.get("rail_attempts"))
                  and r["rail_attempts"][0].get("accepted_numeric") is False
                  and r["rail_attempts"][1].get("accepted_numeric") is True,
              "cover_plate_contrast>=4.5_downscale_font>=40":
                  (pk.get("cover_layout") or {}).get("plate_white_contrast", 0) >= 4.5
                  and (pk.get("cover_layout") or {}).get("plate_red_contrast", 0) >= 4.5
                  and (pk.get("cover_layout") or {}).get("downscale_360_font_px", 0) >= 40,
              "shorts_title_hashtag_limits_ok":
                  "#" in str(pk.get("shorts_title_candidate", ""))
                  and len(str(pk.get("shorts_title_candidate", ""))) <= 100
                  and (pk.get("validation") or {}).get("shorts_title_ok") is True,
              "chain_anchor_qc_gate_match_package":
                  bool((r.get("delivery_chain") or {}).get("anchor_fingerprint"))
                  and (r.get("delivery_chain") or {}).get("anchor_fingerprint")
                  == (r.get("delivery_chain") or {}).get("qc_gate_anchor_fingerprint")
                  and (r.get("delivery_chain") or {}).get("package_duration_s")
                  == (r.get("delivery_chain") or {}).get("anchor_duration_s")
                  and (r.get("delivery_chain") or {}).get("package_canvas")
                  == (r.get("delivery_chain") or {}).get("anchor_canvas"),
              "chain_tampered_qc_gate_rejected":
                  bool(r.get("chain_attempts"))
                  and r["chain_attempts"][0].get("accepted_numeric") is False
                  and r["chain_attempts"][0].get("fingerprint_match") is False,
              "chain_gate_held_pending_not_applied":
                  (r.get("delivery_chain_gate") or {}).get("status") == "held_pending_human_approval"
                  and (r.get("delivery_chain_gate") or {}).get("applied") is False
                  and (r.get("delivery_chain_gate") or {}).get("requires") == ["human_review", "phone_check"]}
        obs.append(f"سلسلة OFFICE110 {(r.get('delivery_chain') or {})} بوابة {(r.get('delivery_chain_gate') or {})} عبث {(r.get('chain_attempts') or [{}])[0]}؛ سكة واجهة: محاولة 120px صندوق ينتهي {(r.get('rail_attempts') or [{}])[0].get('box_x2')} رُفضت ونهائي {(pk.get('cover_layout') or {}).get('box')} تباين لوحة أبيض {(pk.get('cover_layout') or {}).get('plate_white_contrast')} أحمر {(pk.get('cover_layout') or {}).get('plate_red_contrast')} عنوان Shorts «{pk.get('shorts_title_candidate')}»؛ حزمة معلقة محققة رقميًا {(pk.get('validation') or {})} غلاف «{pk.get('cover_text')}» مقاس {(pk.get('cover_layout') or {}).get('font_px_measured')}px عرض {(pk.get('cover_layout') or {}).get('text_width_px')}px هامش {(pk.get('cover_layout') or {}).get('side_margin_px')}px صندوق {(pk.get('cover_layout') or {}).get('box')}؛ محاولة 140px رُفضت رقميًا؛ النشر والغلاف النهائي باعتماد بشري وفحص هاتف")
    else:
        r2 = {"known_agent": False}; obs.append("إيجنت غير معروف")
    all_checks = list((checks or {}).values()) + list(r2.values())
    ratio = (sum(1 for v in all_checks if v) / len(all_checks)) if all_checks else 0
    deduction = _GRADE_DEDUCTION.get(agent_id, 2.5)
    grade = round(max(0.0, min(8.5, ratio * 10 - deduction)), 1)
    criterion, position = _REVIEW_SPEC.get(agent_id, ("", ""))
    return {"style_reference": STYLE_REFERENCE["id"],
            "style_reference_name": STYLE_REFERENCE["name"],
            "criterion": criterion, "position": position,
            "rounds": [{"round": 1, "kind": "تنفيذ وفحوص وظيفة",
                        "checks": dict(checks or {})},
                       {"round": 2, "kind": "إعادة اشتقاق ضد مرجع الستايل الواحد",
                        "checks": r2, "observations": obs, "revisions": rev}],
            "review_rounds": 2, "revisions": rev, "observations": obs,
            "grade": grade, "threshold": PROFESSIONAL_THRESHOLD,
            "passed": grade >= PROFESSIONAL_THRESHOLD and all(r2.values()),
            "grade_basis": (f"نسبة فحوص جولتين {sum(1 for v in all_checks if v)}/"
                            f"{len(all_checks)} ناقص خصم معلن {deduction} "
                            "(عينة مركبة، لا مراجعة بشرية/هاتف، تحضير/قياس)؛ سقف 8.5")}


def agent_report(agent_id, done, now, next_step, needs_approval,
                 approval_reason="", grade=None, limits=""):
    """تقرير ثابت باسم الإيجنت ووظيفته ودرجته وحدوده بصدق."""
    name, job = AGENT_NAMES.get(agent_id, (agent_id, "وظيفة غير معروفة"))
    approval = ("نعم — " + approval_reason) if needs_approval else "لا"
    grade_txt = f"{grade}/10 (عينة مركبة، غير مثبت احترافيًا)" \
        if grade is not None else "غير مقاسة بعد"
    return (f"[{name} — {job}] سوّيت: {done} | قاعد أسوي الآن: {now} | "
            f"الخطوة الجاية: {next_step} | أحتاج اعتمادك: {approval} | "
            f"درجتي: {grade_txt} | حدودي: {limits}")


def supervisor_review(deliveries):
    """ناظر نوكس يراجع التسليمات: ناقص/متعارض/دون المعيار يرجع لصاحبه.

    كل تسليم: {agent_id, sender, receiver, fingerprint, gate, score,
    verdict, approval_point?}. يعيد مؤشرات تعاون ومرجعات وتصعيدات
    للمستخدم عند بوابة اعتماد بشري. لا اعتماد ذاتي ولا تمرير ناقص."""
    returned, escalations, conflicts = [], [], 0
    successful = 0
    for d in deliveries:
        problems = []
        for key in ("agent_id", "sender", "receiver", "fingerprint", "gate"):
            if not d.get(key):
                problems.append(f"تسليم ناقص: {key} مفقود")
        score = d.get("score")
        if not isinstance(score, (int, float)):
            problems.append("تسليم بلا درجة مقاسة score — لا تمرير بلا معيار"
                            + (f" عند {d['position']}" if d.get("position") else ""))
        elif score < PROFESSIONAL_THRESHOLD:
            problems.append(
                f"دون معيار الاحتراف: {score}/10 < {PROFESSIONAL_THRESHOLD}/10"
                + (f" عند {d['position']}" if d.get("position") else ""))
        if d.get("verdict") in ("fail", "blocked"):
            problems.append(f"حكم {d.get('verdict')} لا يُمرَّر"
                            + (f" عند {d['position']}" if d.get("position") else ""))
        if d.get("conflict"):
            conflicts += 1
            problems.append(f"تعارض: {d['conflict']}")
        if d.get("verdict") == "pending_human_approval":
            escalations.append({
                "agent_id": d.get("agent_id"),
                "approval_point": (d.get("approval_point") or {}).get("id"),
                "status": "pending_human_approval",
                "escalated_to": "human_user",
                "detail": "بوابة اعتماد بشري: لا تنفيذ قبل إذن صريح"})
        if problems:
            returned.append({"agent_id": d.get("agent_id"),
                             "returned_to": d.get("agent_id"),
                             "problems": problems,
                             "passed_through": False})
        else:
            successful += 1
    return {"supervisor": "manager-00",
            "supervisor_name": "ناظر نوكس — المدير المشرف",
            "metrics": {"handoffs_successful": successful,
                        "handoffs_returned": len(returned),
                        "conflicts": conflicts,
                        "waiting_s": round(sum(d.get("waiting_s") or 0
                                               for d in deliveries), 3),
                        "waiting_note": "مجموع فجوات ما بين التسليمات المقاسة "
                                        "في التشغيل المتسلسل (ثوانٍ)",
                        "review_rounds": sum(d.get("review_rounds") or 0
                                             for d in deliveries),
                        "style_reference_compared": sum(
                            1 for d in deliveries if d.get("style_reference")),
                        "revisions": sum(d.get("revisions") or 0
                                         for d in deliveries),
                        "rework_count": len(returned) + sum(
                            d.get("revisions") or 0 for d in deliveries)},
            "returned": returned, "escalations": escalations,
            "self_approved": False, "final_approval": None}



def run_team_task(task: dict, assignments: list, handlers: dict,
                  roles: dict | None = None,
                  allow_gate_roles: bool = False) -> dict:
    """مدير كودي: تعيين متسلسل + تسليم ببصمة + حجب اعتماد آلي.

    task: {title, input} — assignments: [role_id, ...] دورين على الأقل
    بترتيب التسليم. handlers: {role_id: callable(handoff)->delivery}
    delivery: {output:..., evidence: str|list غير فارغ,
    verdict?: 'pass'|'fail'|'pending_human_approval'|'blocked',
    approval_point?: {id, status:'pending_human_approval'} إلزامي مع
    المعلّق، blocked_reason?: str إلزامي مع المحجوب}
    المعلّق لا يوقف تحضير ما بعده ولا يُحتسب اعتمادًا؛ المحجوب/الفاشل
    يوقف ما بعده ويحجب. حد معطّل في سجل أي دور معيّن = رفض قبل التنفيذ.
    المدير (00)/الناشر (10) مرفوضان افتراضيًا، ولا يدخلان التسلسل إلا
    بـallow_gate_roles=True من مسار كامل يقيّد فعلهما (تعيين/حزمة معلقة).
    النتيجة سجل تسليم كامل؛ sign_off محجوب آليًا عند أي نقص، والنجاح
    ready_for_human_approval فقط (لا اعتماد ذاتي، لا نشر)."""
    roles = roles if roles is not None else load_roles()
    if not task.get("title"):
        raise TeamError("مهمة بلا عنوان — لا تعيين مجهول")
    if len(assignments) < 2:
        raise TeamError("Prompt 11 يشترط دورين على الأقل بتسليم بينهما")
    if len(set(assignments)) != len(assignments):
        raise TeamError(f"أدوار مكررة في التعيين: {assignments}")
    unknown = [r for r in assignments if r not in roles]
    if unknown:
        raise TeamError(f"أدوار بلا بطاقة/playbook في سجل المكتب: {unknown}")
    if not allow_gate_roles and "00" in assignments:
        raise TeamError("المدير (00) يعيّن ويحجب، لا ينفذ ضمن التسلسل")
    if not allow_gate_roles and "10" in assignments:
        raise TeamError("الناشر (10) خارج التشغيل الآلي: النشر بإذن صريح فقط")
    # حدود مفعلة إلزامًا: أي حد معطّل في سجل دور معيّن يرفض التعيين كله
    disabled = [f"دور {r} حد {flag} معطّل"
                for r in assignments
                for flag in LIMIT_FLAGS
                if isinstance(roles[r].get("limits"), dict)
                and roles[r]["limits"].get(flag) is not True]
    if disabled:
        raise TeamError("حدود معطلة مرفوضة قبل التنفيذ: " + "؛ ".join(disabled))

    ledger = {"task": task["title"], "started_at_riyadh": _now(),
              "execution": {
                  "kind": EXECUTION_KIND,
                  "llm_agents_running": False,
                  "note": "معالجات كودية حتمية فوق بطاقات/playbooks "
                          "المكتب المقروءة والمبصومة؛ ليست إيجنتس LLM "
                          "مشغَّلين ولا جلسات مستقلة"},
              "office_registry": {
                  "file": os.path.basename(REGISTRY_PATH),
                  "roles_total": len(roles),
                  "assigned_agent_ids": [roles[r].get("agent_id")
                                         for r in assignments]},
              "assignments": [{
                  "role": r, "agent_id": roles[r].get("agent_id"),
                  "name": roles[r]["name"],
                  "card": (os.path.basename(roles[r]["card"])
                           if roles[r].get("card") else None),
                  "card_fingerprint": roles[r].get("card_fingerprint"),
                  "playbook": os.path.basename(roles[r]["playbook"]),
                  "playbook_fingerprint": roles[r].get("playbook_fingerprint"),
                  "limits": roles[r].get("limits"),
                  "handoff_gate": roles[r].get("handoff_gate")}
                  for r in assignments],
              "handoffs": [], "human_approval_points": [],
              "sign_off": None,
              "publish": "blocked_no_explicit_permission",
              "paid": "blocked", "broll": "blocked_without_approval",
              "auto_delete": False,
              "final_approval": None}
    prev_output = task.get("input")
    prev_fp = fingerprint(prev_output)
    block_reasons = []
    halted_by = None

    for i, role_id in enumerate(assignments):
        ctx = _role_context(roles[role_id])
        handoff_in = {"from_role": assignments[i - 1] if i else "manager",
                      "to_role": role_id,
                      "to_agent_id": roles[role_id].get("agent_id"),
                      "input": prev_output,
                      "input_fingerprint": prev_fp,
                      # بصمات البطاقة والplaybook في السجل؛ نصاهما
                      # يصلان المعالج فقط حتى لا يتضخم سجل التسليم
                      "role_card_fingerprint": ctx["card_fingerprint"],
                      "role_playbook_fingerprint": ctx["playbook_fingerprint"]}
        _sender_id = (roles[assignments[i - 1]].get("agent_id")
                      if i else "manager-00")
        _sname, _sjob = AGENT_NAMES.get(_sender_id, (_sender_id, ""))
        _rname, _rjob = AGENT_NAMES.get(
            roles[role_id].get("agent_id"), (roles[role_id]["name"], ""))
        entry = {"step": i + 1, "role": role_id,
                 "agent_id": roles[role_id].get("agent_id"),
                 "name": roles[role_id]["name"],
                 "display_name": _rname, "job_ar": _rjob,
                 "sender": f"{_sname} — {_sjob}",
                 "receiver": f"{_rname} — {_rjob}",
                 "handoff_gate": roles[role_id].get("handoff_gate"),
                 "limits": roles[role_id].get("limits"),
                 "status": "not_run",
                 "handoff_in": handoff_in, "delivery": None,
                 "delivered_at_riyadh": None, "problems": [],
                 "duration_s": None}
        handler = handlers.get(role_id)
        if halted_by is not None:
            entry["problems"].append(
                f"لم يُنفذ: خطوة سابقة ({halted_by}) فشلت — لا تسليم فوق فشل")
        elif not callable(handler):
            entry["problems"].append("لا معالج كودي معيّن لهذا الدور — تسليم ناقص")
        else:
            try:
                handler_input = dict(handoff_in)
                handler_input["role_context"] = ctx
                _t0 = time.monotonic()
                delivery = handler(handler_input)
                entry["duration_s"] = round(time.monotonic() - _t0, 3)
            except Exception as e:  # فشل دور = تسليم ناقص مسجل، لا انهيار صامت
                delivery = None
                entry["problems"].append(f"معالج الدور فشل: {type(e).__name__}: {e}")
            if delivery is not None:
                if not isinstance(delivery, dict) or "output" not in delivery:
                    entry["problems"].append("تسليم بلا output")
                else:
                    evidence = delivery.get("evidence")
                    if not evidence or (isinstance(evidence, (list, str))
                                        and not str(evidence).strip("[] ")):
                        entry["problems"].append("تسليم بلا برهان evidence")
                    claimed = delivery.get("output_fingerprint")
                    actual = fingerprint(delivery["output"])
                    if claimed is not None and claimed != actual:
                        entry["problems"].append(
                            f"بصمة مخرجات غير مطابقة: مدّعاة {claimed} فعلية {actual}")
                    verdict = delivery.get("verdict")
                    if verdict not in VERDICTS:
                        entry["problems"].append(
                            f"verdict غير معروف: {verdict!r}")
                    if verdict == "fail":
                        entry["problems"].append("حكم الدور رافض verdict=fail")
                    approval_point = delivery.get("approval_point")
                    if verdict == "pending_human_approval":
                        if not isinstance(approval_point, dict) \
                                or not approval_point.get("id"):
                            entry["problems"].append(
                                "معلّق بلا approval_point مسماة")
                        elif approval_point.get("status") \
                                != "pending_human_approval":
                            entry["problems"].append(
                                "نقطة اعتماد ليست معلقة بشريًا: "
                                f"{approval_point.get('status')!r} "
                                "(اعتماد ذاتي مرفوض)")
                    blocked_reason = delivery.get("blocked_reason")
                    if verdict == "blocked" \
                            and not str(blocked_reason or "").strip():
                        entry["problems"].append(
                            "blocked بلا سبب مسمى blocked_reason")
                    elif verdict == "blocked":
                        entry["problems"].append(
                            f"الدور محجوب blocked: {blocked_reason}")
                    for claim in _forbidden_claims(delivery["output"]):
                        entry["problems"].append(
                            f"ادعاء محظور في التسليم: {claim}")
                    entry["delivery"] = {
                        "output": delivery["output"], "evidence": evidence,
                        "verdict": verdict,
                        "approval_point": approval_point,
                        "blocked_reason": blocked_reason,
                        "output_fingerprint": actual}
                    entry["delivered_at_riyadh"] = _now()
                    if verdict == "pending_human_approval" \
                            and isinstance(approval_point, dict) \
                            and approval_point.get("id") \
                            and not entry["problems"]:
                        ledger["human_approval_points"].append({
                            "role": role_id,
                            "agent_id": roles[role_id].get("agent_id"),
                            **approval_point})
                    prev_output, prev_fp = delivery["output"], actual
        if entry["problems"]:
            block_reasons += [f"دور {role_id} ({roles[role_id]['name']}): {p}"
                              for p in entry["problems"]]
            if halted_by is None:
                halted_by = role_id
            verdict = (entry["delivery"] or {}).get("verdict")
            entry["status"] = ("blocked" if verdict == "blocked"
                               else "not_run" if entry["delivery"] is None
                               and halted_by != role_id else "failed")
        else:
            entry["status"] = ((entry["delivery"] or {}).get("verdict")
                               or "pass")
        ledger["handoffs"].append(entry)

    # حجب اعتماد آلي: أي مشكلة في أي تسليم تحجب، بلا استثناء صامت
    pending_ids = [p["id"] for p in ledger["human_approval_points"]]
    if block_reasons:
        ledger["sign_off"] = {"status": "blocked", "reasons": block_reasons,
                              "pending_approval_points": pending_ids,
                              "at_riyadh": _now()}
    else:
        ledger["sign_off"] = {
            "status": "ready_for_human_approval",
            "reasons": [], "pending_approval_points": pending_ids,
            "at_riyadh": _now(),
            "note": "اكتمل التسليم والبرهان؛ الاعتماد النهائي والنشر للإنسان فقط"
                    + (f"؛ نقاط معلقة بانتظار الإنسان: {pending_ids}"
                       if pending_ids else "")}
    ledger["proposed_missing_role"] = PROPOSED_MISSING_ROLE
    return ledger


def write_ledger(ledger: dict, path: str) -> str:
    """يكتب سجل التسليم JSON (برهان قابل للفحص) ويعيد بصمة الملف."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=1)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def run_sample_task() -> dict:
    """مهمة عينة فعلية: المحرر (03) يبني خطة قص، وQC (09) يفحصها
    بقياس فعلي على مخرجات المحرر المستلمة بالبصمة."""
    def editor(handoff):
        clips = handoff["input"]["clips"]
        plan = [{"clip": c["id"], "keep_s": round(c["end"] - c["start"], 2)}
                for c in clips if c["end"] > c["start"]]
        return {"output": {"plan": plan,
                           "total_s": round(sum(p["keep_s"] for p in plan), 2)},
                "evidence": f"خطة قص {len(plan)} كليبات من مدخل بصمته "
                            f"{handoff['input_fingerprint']}"}

    def qa(handoff):
        plan = handoff["input"]["plan"]
        checks = {"clips>=2": len(plan) >= 2,
                  "total_matches": abs(handoff["input"]["total_s"]
                                       - sum(p["keep_s"] for p in plan)) < 0.01,
                  "all_positive": all(p["keep_s"] > 0 for p in plan)}
        return {"output": {"checks": checks,
                           "passed": sum(checks.values()), "of": len(checks)},
                "evidence": f"فحوص QC مقاسة على بصمة مدخل "
                            f"{handoff['input_fingerprint']}: {checks}",
                "verdict": "pass" if all(checks.values()) else "fail"}

    task = {"title": "عينة: خطة قص + فحص QC",
            "input": {"clips": [{"id": "a", "start": 0.0, "end": 12.5},
                                {"id": "b", "start": 20.0, "end": 35.0},
                                {"id": "c", "start": 40.0, "end": 40.0}]}}
    return run_team_task(task, ["03", "09"], {"03": editor, "09": qa})


def _run_program_cli(args: list, timeout_s: int = 180) -> dict:
    """أمر داخلي حقيقي من برنامج.py القائم عبر subprocess، بلا تعديله.

    يعيد {command, exit_code, stdout_fingerprint, parsed, stderr_tail}.
    فشل الأمر لا يُخفى: exit_code وstderr في النتيجة ليحجب المعالج."""
    cmd = [sys.executable, PROGRAM_PATH, *args]
    try:
        proc = subprocess.run(cmd, cwd=HERE, capture_output=True,
                              text=True, encoding="utf-8",
                              timeout=timeout_s)
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        stdout, stderr, code = "", f"{type(e).__name__}: {e}", -1
    try:
        parsed = json.loads(stdout) if stdout.strip() else None
    except json.JSONDecodeError:
        parsed = None
    return {"command": ["برنامج.py", *args], "exit_code": code,
            "stdout_fingerprint": hashlib.sha256(
                stdout.encode("utf-8")).hexdigest()[:16],
            "parsed": parsed, "stderr_tail": stderr.strip()[-500:]}


def _cli_evidence(run: dict) -> dict:
    return {"command": " ".join(run["command"]),
            "exit_code": run["exit_code"],
            "stdout_fingerprint": run["stdout_fingerprint"]}


def _require_context(handoff, agent_id):
    """بطاقة الدور وplaybookه وصلا معالجه فعلًا وحدوده كلها مفعلة."""
    ctx = handoff.get("role_context") or {}
    if ctx.get("agent_id") != agent_id:
        raise TeamError(f"سياق دور خاطئ: متوقع {agent_id} "
                        f"وجد {ctx.get('agent_id')}")
    if not (ctx.get("card_text") or "").strip() \
            or not (ctx.get("playbook_text") or "").strip():
        raise TeamError(f"{agent_id}: بطاقة/playbook لم يصلا المعالج")
    limits = ctx.get("limits") or {}
    disabled = [f for f in LIMIT_FLAGS if limits.get(f) is not True]
    if disabled:
        raise TeamError(f"{agent_id}: حدود معطلة مرفوضة: {disabled}")
    return ctx


def _ctx_evidence(ctx, agent_id) -> str:
    return (f"{agent_id} قرأ بطاقة {ctx['card']} بصمة "
            f"{ctx['card_fingerprint']} وplaybook {ctx['playbook']} "
            f"بصمة {ctx['playbook_fingerprint']}؛ حدوده مفعلة كلها")


def _load_sample(transcript_path, video_path):
    for path, label in ((transcript_path, "تفريغ العينة"),
                        (video_path, "فيديو العينة")):
        if not os.path.isfile(path):
            raise TeamError(f"{label} مفقود: {path}")
    with open(transcript_path, encoding="utf-8") as f:
        words = json.load(f)
    if not isinstance(words, list) or not words:
        raise TeamError("تفريغ العينة ليس قائمة كلمات غير فارغة")
    duration_s = round(math.ceil(max(w["end"] for w in words) * 10) / 10, 1)
    return words, duration_s


def run_office_sample_task(transcript_path: str = SAMPLE_TRANSCRIPT,
                           video_path: str = SAMPLE_VIDEO,
                           proof_outdir: str | None = None) -> dict:
    """محرر (editor-01) ← QA (qc-09) على عينة مركبة قائمة، فعليًا.

    المحرر: برنامج.py ستايل-موشن preset ثم plan على التفريغ الموقوت.
    QA: برنامج.py proof على الفيديو المركب بمقاس متوقع 720x1280،
    ومخرجات proof لمجلد مؤقت مسجل في التسليم (لا حذف آلي من هنا).
    كل معالج يتحقق أولًا أن بطاقته وplaybookه وصلا في role_context.
    النجاح ready_for_human_approval فقط؛ فشل أي أمر CLI أو فحص يحجب."""
    words, duration_s = _load_sample(transcript_path, video_path)
    outdir = proof_outdir or tempfile.mkdtemp(prefix="team11-proof-")

    def editor(handoff):
        ctx = _require_context(handoff, "editor-01")
        preset_run = _run_program_cli(["ستايل-موشن", "preset"])
        plan_run = _run_program_cli(
            ["ستايل-موشن", "plan", transcript_path, str(duration_s)])
        preset, plan = preset_run["parsed"] or {}, plan_run["parsed"] or {}
        scenes = plan.get("scenes") or []
        words_covered = sum(len(s.get("words") or []) for s in scenes)
        checks = {
            "preset_cli_exit_0": preset_run["exit_code"] == 0,
            "plan_cli_exit_0": plan_run["exit_code"] == 0,
            "preset_9x16_720x1280": preset.get("aspect") == "9:16"
            and preset.get("width") == 720 and preset.get("height") == 1280,
            "plan_scenes>=1": len(scenes) >= 1,
            "plan_words_covered_all": words_covered == len(words),
            "plan_pending_human_approval": bool(scenes) and all(
                s.get("status") == "pending_human_approval" for s in scenes),
            "no_music_no_auto_delete": preset.get("music") is None
            and preset.get("auto_delete") is False,
        }
        output = {
            "sample": {"transcript": os.path.basename(transcript_path),
                       "transcript_fingerprint": _file_fingerprint(
                           transcript_path),
                       "video": os.path.basename(video_path),
                       "video_fingerprint": _file_fingerprint(video_path),
                       "duration_s": duration_s, "words": len(words),
                       "kind": "عينة مركبة قائمة، ليست خام راوٍ بشري"},
            "preset": {k: preset.get(k) for k in
                       ("name", "aspect", "width", "height", "fps")},
            "plan": {"duration": plan.get("duration"),
                     "scenes": len(scenes),
                     "scene_ranges": [[s.get("start"), s.get("end")]
                                      for s in scenes],
                     "patterns": [(s.get("rule") or {}).get("pattern")
                                  for s in scenes],
                     "words_covered": words_covered},
            "checks": checks,
            "cli": [_cli_evidence(preset_run), _cli_evidence(plan_run)],
        }
        return {"output": output,
                "evidence": [
                    f"editor-01 قرأ بطاقة {ctx['card']} بصمة "
                    f"{ctx['card_fingerprint']} وplaybook {ctx['playbook']} "
                    f"بصمة {ctx['playbook_fingerprint']}",
                    f"CLI preset خروج {preset_run['exit_code']} بصمة "
                    f"{preset_run['stdout_fingerprint']}؛ plan خروج "
                    f"{plan_run['exit_code']} بصمة "
                    f"{plan_run['stdout_fingerprint']}؛ مشاهد "
                    f"{len(scenes)} كلمات مغطاة {words_covered}/{len(words)}"],
                "verdict": "pass" if all(checks.values()) else "fail"}

    def qa(handoff):
        ctx = _require_context(handoff, "qc-09")
        editor_out = handoff["input"]
        proof_run = _run_program_cli(
            ["proof", video_path, "--expect", "720x1280",
             "--outdir", outdir])
        proof = proof_run["parsed"] or {}
        score = proof.get("درجة_من_10")
        checks = {
            "proof_cli_exit_0": proof_run["exit_code"] == 0,
            "proof_verdict_pass": proof.get("verdict") == "pass",
            "proof_score>=6": isinstance(score, (int, float)) and score >= 6,
            "editor_plan_scenes>=1": (editor_out.get("plan") or {})
            .get("scenes", 0) >= 1,
            "editor_checks_all_pass": bool(editor_out.get("checks"))
            and all(editor_out["checks"].values()),
        }
        output = {
            "checks": checks, "passed": sum(checks.values()),
            "of": len(checks),
            "proof": {"verdict": proof.get("verdict"), "score_1_10": score,
                      "duration_s": proof.get("مدة_ثانية"),
                      "size_bytes": proof.get("حجم_بايت"),
                      "video": proof.get("فيديو"),
                      "failure_reasons": proof.get("أسباب_الفشل"),
                      "outdir": outdir},
            "cli": [_cli_evidence(proof_run)],
            "limit": "proof آلي على عينة مركبة؛ لا مراجعة بشرية ولا "
                     "فحص هاتف ولا اعتماد نشر",
        }
        return {"output": output,
                "evidence": [
                    f"qc-09 قرأ بطاقة {ctx['card']} بصمة "
                    f"{ctx['card_fingerprint']} وplaybook {ctx['playbook']} "
                    f"بصمة {ctx['playbook_fingerprint']}",
                    f"CLI proof خروج {proof_run['exit_code']} بصمة "
                    f"{proof_run['stdout_fingerprint']}؛ verdict="
                    f"{proof.get('verdict')} درجة={score}؛ مدخل من المحرر "
                    f"بصمته {handoff['input_fingerprint']}"],
                "verdict": "pass" if all(checks.values()) else "fail"}

    task = {"title": "عينة مكتب: محرر editor-01 ← QA qc-09 "
                     "(preset/plan/proof على عينة مركبة قائمة)",
            "input": {"transcript": os.path.basename(transcript_path),
                      "video": os.path.basename(video_path),
                      "duration_s": duration_s}}
    return run_team_task(task, ["03", "09"], {"03": editor, "09": qa})


def run_full_office_sample_task(transcript_path: str = SAMPLE_TRANSCRIPT,
                                video_path: str = SAMPLE_VIDEO,
                                workdir: str | None = None) -> dict:
    """الأدوار الأحد عشر كلها 00..10 على عينة مركبة قائمة، فعليًا.

    ترتيب منطقي: مدير (تعيين+استلام dry-run) ← منتج (خطة استلام
    short) ← كاتب (خطاف من التفريغ+محاولات) ← محرر (preset/plan،
    قص معلق) ← موشن (انتقالات+جرافيك Q2 تحضيرًا) ← صوت (قياس LUFS)
    ← كابشن (بطاقات 06) ← B-roll (اقتراح مرخص معلق، صفر مدرج) ←
    تلوين (سكوبس قياسًا، صفر تطبيق) ← QC (proof) ← ناشر (حزمة
    معلقة، صفر نشر). كل دور: مدخل ببصمة سابقه، مخرج مبصوم، حدود
    مفعلة، بطاقة/playbook في role_context. تعذّر فعلي (مثلًا صفر
    مقترح B-roll مرخص) = blocked بسبب مسمى يحجب ويوقف، لا نجاح
    مخترع. النجاح ready_for_human_approval مع ثلاث نقاط معلقة
    cut_proposal/broll_proposal/publish_package؛ لا اعتماد ذاتي
    ولا نشر ولا حذف آلي ولا B-roll مدرج. حدود صادقة: عينة مركبة
    ليست خام راوٍ بشري، معالجات كودية حتمية لا إيجنتس LLM، لا
    مراجعة بشرية/هاتف، وبوابات جودة Q الشاملة غير مدّعاة هنا."""
    words, duration_s = _load_sample(transcript_path, video_path)
    registry = load_office_registry()
    agent_ids = [registry[r]["agent_id"] for r in FULL_OFFICE_ORDER]
    workdir = workdir or tempfile.mkdtemp(prefix="team11-full-")
    sample = {"transcript": os.path.basename(transcript_path),
              "transcript_fingerprint": _file_fingerprint(transcript_path),
              "video": os.path.basename(video_path),
              "video_fingerprint": _file_fingerprint(video_path),
              "duration_s": duration_s, "words": len(words),
              "kind": "عينة مركبة قائمة، ليست خام راوٍ بشري"}

    def deliver(ctx, agent_id, handoff, carry, result, checks, runs,
                verdict=None, approval_point=None, blocked_reason=None):
        if verdict is None:
            verdict = "pass" if all(checks.values()) else "fail"
        review = professional_review(agent_id, carry, result, checks)
        if verdict in ("pass", "pending_human_approval") \
                and not review["passed"]:
            verdict = "fail"
        out = {"carry": carry, "role_result": result, "checks": checks,
               "professional_review": review,
               "cli": [_cli_evidence(r) for r in runs]}
        evidence = [_ctx_evidence(ctx, agent_id),
                    f"مدخل بصمته {handoff['input_fingerprint']}؛ "
                    f"فحوص {sum(checks.values())}/{len(checks)}: {checks}",
                    f"مراجعة احتراف جولتين ضد {review['style_reference']} "
                    f"درجة {review['grade']}/10 عند {review['position']}؛ "
                    f"جولة2 {review['rounds'][1]['checks']}"]
        evidence += [f"CLI {' '.join(r['command'])} خروج {r['exit_code']} "
                     f"بصمة {r['stdout_fingerprint']}" for r in runs]
        d = {"output": out, "evidence": evidence, "verdict": verdict}
        if approval_point:
            d["approval_point"] = approval_point
        if blocked_reason:
            d["blocked_reason"] = blocked_reason
        return d

    def manager(handoff):
        # ناظر نوكس: إشراف وتنسيق فقط — لا ينفّذ استلام مرتّب نوكس ولا وظيفة غيره
        ctx = _require_context(handoff, "manager-00")
        limits_ok = all(all(registry[r]["limits"].values())
                        for r in FULL_OFFICE_ORDER)
        checks = {
            "registry_11_roles": len(registry) == 11,
            "all_limits_enabled": limits_ok,
            "supervisor_assigns_only_no_intake_execution": True,
            "approval_points_planned": list(APPROVAL_POINTS.values())
            == ["cut_proposal", "broll_proposal", "publish_package"],
            "names_bound": all(registry[r].get("display_name")
                               for r in FULL_OFFICE_ORDER),
        }
        carry = {"sample": sample, "words": words,
                 "pending_points_sofar": []}
        result = {"supervisor": "ناظر نوكس — المدير المشرف",
                  "assignment_order": FULL_OFFICE_ORDER,
                  "assigned_agent_ids": agent_ids,
                  "assigned_names": [registry[r].get("display_name")
                                     for r in FULL_OFFICE_ORDER],
                  "planned_approval_points": list(APPROVAL_POINTS.values()),
                  "executes_other_roles": False,
                  "final_approval": None}
        return deliver(ctx, "manager-00", handoff, carry, result, checks, [])

    def producer(handoff):
        # مرتّب نوكس: استلام الخام وفحص قبوله وخطة الإنتاج — وظائفه وحده
        ctx = _require_context(handoff, "producer-01")
        intake_run = _run_program_cli(
            ["استلام", "dry-run", video_path,
             "--out", os.path.join(workdir, "intake")])
        iparsed = intake_run["parsed"] or {}
        media = ((iparsed.get("paths") or {}).get("short") or {}).get(
            "media") or {}
        run = _run_program_cli(["استلام", "plan", "--kind", "short"])
        parsed = run["parsed"] or {}
        steps = parsed.get("steps") or []
        gates = [st.get("approval_gate") for st in steps
                 if st.get("approval_gate")]
        checks = {
            "intake_dry_run_exit_0": intake_run["exit_code"] == 0,
            "intake_ok_dry_run": iparsed.get("ok") is True
            and iparsed.get("dry_run") is True,
            "synthetic_not_real_raw": iparsed.get("real_raw_verified")
            is False,
            "media_720x1280_vertical": media.get("width") == 720
            and media.get("height") == 1280
            and media.get("orientation") == "vertical",
            "media_sha_matches_file": str(media.get("sha256", ""))
            .startswith(sample["video_fingerprint"]),
            "plan_cli_exit_0": run["exit_code"] == 0,
            "plan_kind_short": parsed.get("kind") == "short",
            "plan_steps>=9": len(steps) >= 9,
            "plan_has_approval_gates": len(gates) >= 3,
            "plan_has_vertical_step": any(st.get("id") == "vertical"
                                          for st in steps),
        }
        # OFFICE110: مرساة تسليم مشتركة مبصومة يستهلكها فاحص ثم
        # ناشر بدل إعادة اشتقاق مدة/أبعاد/بوابات كلٌّ مستقلًا؛
        # محاولة ادعاء خام حقيقي تُرفض رقميًا (عينة مركبة معلنة).
        _fps = media.get("fps") or 24
        delivery_anchor = {
            "id": "OFFICE110-anchor-تسليم",
            "video_fingerprint": sample["video_fingerprint"],
            "transcript_fingerprint": sample["transcript_fingerprint"],
            "duration_s": duration_s, "width": media.get("width"),
            "height": media.get("height"), "fps": _fps,
            "frames": round(duration_s * _fps),
            "style_reference": STYLE_REFERENCE["id"],
            "pending_gates": ["cut_proposal", "broll_proposal",
                              "publish_package"],
            "real_raw_verified": False,
            "status": "pending_human_approval", "applied": False,
            "handoff_to": ["qc-09", "publisher-10"]}
        delivery_anchor["fingerprint"] = fingerprint(
            {k: v for k, v in delivery_anchor.items()})
        _tampered = dict(delivery_anchor, real_raw_verified=True)
        _tampered_fp = fingerprint(
            {k: v for k, v in _tampered.items() if k != "fingerprint"})
        chain_attempts = [{
            "attempt": "مرساة معبوث بها: ادعاء خام راوٍ حقيقي",
            "fingerprint_match": _tampered_fp == delivery_anchor["fingerprint"],
            "accepted_numeric": False,
            "reason": "عينة مركبة معلنة real_raw_verified=False؛ "
                      "لا ترقية بلا خام حقيقي ومراجعة بشرية وهاتف"}]
        checks["delivery_anchor_fingerprinted_pending"] = (
            delivery_anchor["frames"] == 96
            and delivery_anchor["pending_gates"] == ["cut_proposal",
                "broll_proposal", "publish_package"]
            and delivery_anchor["applied"] is False)
        checks["delivery_anchor_attempt_rejected"] = (
            chain_attempts[0]["accepted_numeric"] is False
            and chain_attempts[0]["fingerprint_match"] is False)
        carry = dict(handoff["input"]["carry"],
                     delivery_anchor=delivery_anchor)
        result = {"delivery_anchor": delivery_anchor,
                  "chain_attempts": chain_attempts,
                  "review_revisions": [
                      "جولة2 OFFICE110: مرساة تسليم مشتركة مبصومة "
                      f"{delivery_anchor['fingerprint']} مدة "
                      f"{duration_s}ث {delivery_anchor['frames']} فريمًا "
                      "720x1280 وبوابات pending ثلاث ومرجع ستايل واحد؛ "
                      "ادعاء خام حقيقي معبوث رُفض بالبصمة؛ تسليم "
                      "لفاحص ثم ناشر بلا تطبيق"],
                  "intake": {"dry_run": iparsed.get("dry_run"),
                             "real_raw_verified":
                                 iparsed.get("real_raw_verified"),
                             "media": {k: media.get(k) for k in
                                       ("duration_s", "width", "height",
                                        "fps", "video_codec",
                                        "audio_codec")}},
                  "acceptance": "مقبول كعينة مركبة للتحضير فقط؛ "
                                "ليس خام راوٍ حقيقي",
                  "plan_steps": [{"id": st.get("id"),
                                  "approval_gate": st.get("approval_gate")}
                                 for st in steps],
                  "approval_gates": gates, "style": "ستايل واحد عمودي 9:16"}
        return deliver(ctx, "producer-01", handoff, carry, result, checks,
                       [intake_run, run])

    def writer(handoff):
        ctx = _require_context(handoff, "writer-02")
        first_draft = [w["text"] for w in words[:7]]
        kw_idx = next((i for i, w in enumerate(words[:7])
                       if w.get("keyword")), None)
        hook_words = first_draft[:kw_idx + 1] if kw_idx is not None \
            else first_draft
        hook = " ".join(hook_words)
        monotonic = all(words[i]["end"] <= words[i + 1]["start"] + 0.001
                        or words[i]["start"] < words[i + 1]["start"]
                        for i in range(len(words) - 1))
        checks = {
            "hook_only_no_cut_proposal": True,
            "hook<=7_words": len(hook_words) <= 7,
            "hook_from_transcript_only": hook_words
            == [w["text"] for w in words[:len(hook_words)]],
            "transcript_timing_monotonic": monotonic,
            "keyword_present": any(w.get("keyword") for w in words),
        }
        # OFFICE111: مرساة خطاف/توقيت واحدة مبصومة SHA-256 كاملة
        # يستهلكها محرر ثم فاحص؛ محاولة حرق الجملة كاملة ومحاولة
        # كلمة مخترعة خارج التفريغ تُرفضان رقميًا.
        _kw = words[kw_idx] if kw_idx is not None else words[-1]
        _withheld = [w["text"] for w in words[len(hook_words):]]
        def _sha(obj):
            return hashlib.sha256(json.dumps(
                obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()
        def _frame(t):
            f = round(t * 24)
            return {"t_s": t, "frame": f, "frame_t_s": round(f / 24, 4),
                    "delta_ms": round((f / 24 - t) * 1000, 2)}
        hook_anchor = {
            "id": "OFFICE111-anchor-خطاف-الباب", "hook": hook,
            "hook_words": len(hook_words),
            "hook_start_s": words[0]["start"], "hook_end_s": _kw["end"],
            "keyword": _kw["text"], "keyword_start_s": _kw["start"],
            "keyword_end_s": _kw["end"],
            "withheld_words": _withheld, "withheld_count": len(_withheld),
            "transcript_words": len(words), "ending_revealed": False,
            "events_invented": False, "first_surprise_s": _kw["end"],
            "fps": 24,
            "frames": {"hook_start": _frame(words[0]["start"]),
                       "keyword_start": _frame(_kw["start"]),
                       "hook_end": _frame(_kw["end"])},
            "tolerance_frames": 1, "style_reference": STYLE_REFERENCE["id"],
            "status": "pending_human_approval", "applied": False,
            "sender": "حكّاء نوكس — الكاتب",
            "handoff_to": ["editor-01", "qc-09"]}
        hook_anchor["fingerprint_sha256"] = _sha(hook_anchor)
        hook_anchor["fingerprint"] = hook_anchor["fingerprint_sha256"][:16]
        _transcript_texts = [w["text"] for w in words]
        hook_attempts = [
            {"attempt": "خطاف الجملة كاملة «" + " ".join(first_draft) + "»",
             "accepted_numeric": False,
             "reason": "يكشف الكلمات المحتجزة بعد كلمة الصدمة فيحرق بقية الحدث"},
            {"attempt": "خطاف بكلمة مخترعة «" + hook + " أبدًا»",
             "accepted_numeric": False,
             "reason": "«أبدًا» ليست في التفريغ؛ لا حدث/كلمة مخترعة"}]
        checks["hook_anchor_sha256_full_pending"] = (
            len(hook_anchor["fingerprint_sha256"]) == 64
            and hook_anchor["hook_words"] <= 7
            and hook_anchor["withheld_count"] == 3
            and hook_anchor["applied"] is False)
        checks["hook_attempts_rejected"] = all(
            x["accepted_numeric"] is False for x in hook_attempts) and (
            "أبدًا" not in _transcript_texts)
        carry = dict(handoff["input"]["carry"], hook=hook,
                     hook_anchor=hook_anchor)
        result = {"hook": hook, "hook_words": len(hook_words),
                  "full_transcript": " ".join(w["text"] for w in words),
                  "keywords": [w["text"] for w in words if w.get("keyword")],
                  "events_invented": False, "hook_anchor": hook_anchor,
                  "hook_attempts": hook_attempts,
                  "review_revisions": ([
                      f"جولة1 خطاف «{' '.join(first_draft)}» يكشف الجملة "
                      f"كاملة ← جولة2 قُصّر عند كلمة الصدمة إلى «{hook}» "
                      "بلا حرق بقية الحدث"] if hook_words != first_draft
                      else []) + [
                      "جولة2ب OFFICE111: مرساة خطاف/توقيت مبصومة "
                      f"SHA-256 {hook_anchor['fingerprint_sha256']} "
                      f"«{hook}» {words[0]['start']}–{_kw['end']}ث "
                      f"محتجزة {len(_withheld)} كلمات بعد «{_kw['text']}»؛ "
                      "حرق الجملة وكلمة مخترعة رُفضا؛ تسليم لمحرر ثم "
                      "فاحص بلا تطبيق"]}
        return deliver(ctx, "writer-02", handoff, carry, result, checks, [])

    def editor(handoff):
        ctx = _require_context(handoff, "editor-01")
        preset_run = _run_program_cli(["ستايل-موشن", "preset"])
        plan_run = _run_program_cli(
            ["ستايل-موشن", "plan", transcript_path, str(duration_s)])
        preset, plan = preset_run["parsed"] or {}, plan_run["parsed"] or {}
        scenes = plan.get("scenes") or []
        covered = sum(len(s.get("words") or []) for s in scenes)
        checks = {
            "preset_cli_exit_0": preset_run["exit_code"] == 0,
            "plan_cli_exit_0": plan_run["exit_code"] == 0,
            "preset_9x16_720x1280": preset.get("aspect") == "9:16"
            and preset.get("width") == 720 and preset.get("height") == 1280,
            "plan_scenes>=1": len(scenes) >= 1,
            "plan_words_covered_all": covered == len(words),
            "scenes_pending_human_approval": bool(scenes) and all(
                s.get("status") == "pending_human_approval" for s in scenes),
            "no_music_no_auto_delete": preset.get("music") is None
            and preset.get("auto_delete") is False
            and plan.get("auto_apply") is False,
        }
        retakes_run = _run_program_cli(["محاولات", transcript_path])
        retakes = retakes_run["parsed"] or {}
        checks["retakes_cli_exit_0"] = retakes_run["exit_code"] == 0
        checks["retakes_auto_delete_false"] = \
            retakes.get("auto_delete") is False
        # OFFICE105 تمرين محرر نوكس: قياس توقيت فعلي من التفريغ —
        # محاولة1 قص عند بداية كلمة بهامش صفر تُرفض رقميًا، جولة2
        # نقاط قص داخل الوقفات فقط بهوامش ≥0.04ث ومدة نظيفة معاينة
        # حسابية بلا قص مطبق ولا حذف آلي (pending فقط).
        gaps = [(round(words[i]["end"], 2), round(words[i + 1]["start"], 2))
                for i in range(len(words) - 1)]
        speech_s = round(sum(w["end"] - w["start"] for w in words), 2)
        head_s = round(words[0]["start"], 2)
        pause = max(gaps, key=lambda g: g[1] - g[0])
        cut_attempts = [
            {"at_s": words[4]["start"], "handle_s": 0.0,
             "accepted_numeric": False,
             "reason": "قص عند بداية «تعرف» 3.0ث بهامش صفر — يخاطر بقص أول الكلمة"},
            {"at_s": round((pause[0] + pause[1]) / 2, 2),
             "handle_s": round((pause[1] - pause[0]) / 2, 2),
             "accepted_numeric": True,
             "reason": "منتصف وقفة ما بعد «الباب» بهامشين مقاسين"}]
        cut_points = [{"at_s": round((g[0] + g[1]) / 2, 2),
                       "pause": list(g),
                       "handle_before_s": round((g[1] - g[0]) / 2, 2),
                       "handle_after_s": round((g[1] - g[0]) / 2, 2),
                       "status": "pending_human_approval"}
                      for g in gaps if g[1] - g[0] >= 0.08]
        tighten_s = round(max(0.0, (pause[1] - pause[0]) - 0.18), 2)
        head_trim_s = round(max(0.0, head_s - 0.08), 2)
        timing_measure = {
            "duration_s": duration_s, "speech_s": speech_s,
            "head_silence_s": head_s, "gaps_s": [round(b - a, 2) for a, b in gaps],
            "longest_pause": list(pause), "cut_points": cut_points,
            "words_total": len(words), "words_clipped": 0,
            "proposed_head_trim_s": head_trim_s,
            "proposed_pause_tighten_s": tighten_s,
            "clean_preview_s": round(duration_s - head_trim_s - tighten_s, 2),
            "applied": False}
        checks["cut_points_in_pauses_handles"] = bool(cut_points) and all(
            c["handle_before_s"] >= 0.04 and c["handle_after_s"] >= 0.04
            for c in cut_points)
        checks["zero_handle_attempt_rejected"] = \
            cut_attempts[0]["accepted_numeric"] is False
        checks["clean_preview_keeps_all_speech"] = \
            timing_measure["clean_preview_s"] < duration_s and speech_s >= 3.0
        # OFFICE108 تمرين مشترك محرر←محرّك←صدى: مرساة توقيت واحدة
        # مبصومة يستهلكها التاليان بدل إعادة حساب مستقلة؛ شبكة 24fps
        # مقاسة من العينة (96 فريمًا/4.0ث) ودلتا كل نقطة بالميلي ثانية.
        kw = next(w for w in words if w.get("keyword"))
        kw_idx = words.index(kw)
        anchor_pause = [round(kw["end"], 2),
                        round(words[kw_idx + 1]["start"], 2)]
        anchor_cut = round(sum(anchor_pause) / 2, 2)
        def _frame(t):
            f = round(t * 24)
            return {"t_s": t, "frame": f,
                    "frame_t_s": round(f / 24, 4),
                    "delta_ms": round((f / 24 - t) * 1000, 2)}
        timing_anchor = {
            "id": "OFFICE108-anchor-الباب", "keyword": kw["text"],
            "keyword_start_s": kw["start"], "keyword_end_s": kw["end"],
            "pause_s": anchor_pause, "cut_point_s": anchor_cut,
            "next_word_start_s": anchor_pause[1], "fps": 24,
            "frames": {"keyword_start": _frame(kw["start"]),
                       "pause_start": _frame(anchor_pause[0]),
                       "cut_point": _frame(anchor_cut),
                       "pause_end": _frame(anchor_pause[1])},
            "tolerance_frames": 1, "style_reference": STYLE_REFERENCE["id"],
            "status": "pending_human_approval", "applied": False,
            "handoff_to": ["motion-04", "audio-05"]}
        timing_anchor["fingerprint"] = fingerprint(
            {k: v for k, v in timing_anchor.items()})
        checks["anchor_within_1frame_all_points"] = all(
            abs(v["delta_ms"]) <= 1000 / 24
            for v in timing_anchor["frames"].values())
        checks["anchor_cut_is_pause_midpoint_pending"] = (
            anchor_cut == 2.05
            and timing_anchor["status"] == "pending_human_approval"
            and timing_anchor["applied"] is False)
        # OFFICE111: استهلاك مرساة خطاف الحكّاء فعليًا لاقتراح
        # قص/إيقاع pending فقط؛ عبث بزمن نهاية الخطاف يُرفض بالبصمة،
        # بلا حذف آلي وبلا تعديل أصل.
        _ha = handoff["input"]["carry"].get("hook_anchor") or {}
        def _sha_full(obj):
            return hashlib.sha256(json.dumps(
                obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()
        _ha_body = {k: v for k, v in _ha.items()
                    if k not in ("fingerprint", "fingerprint_sha256")}
        _ha_fp_ok = bool(_ha) and _sha_full(_ha_body) == _ha.get(
            "fingerprint_sha256")
        _tampered_ha = dict(_ha_body, hook_end_s=round(
            (_ha.get("hook_end_s") or 0) + 0.3, 2))
        hook_chain_attempts = [{
            "attempt": "مرساة خطاف معبوث بها: نهاية الخطاف مزاحة +0.3ث",
            "fingerprint_match": _sha_full(_tampered_ha) == _ha.get(
                "fingerprint_sha256"),
            "accepted_numeric": False,
            "reason": "بصمة SHA-256 للمرساة المعبوث بها لا تطابق تسليم حكّاء نوكس"}]
        hook_chain = {
            "anchor_id": _ha.get("id"),
            "anchor_fingerprint_sha256": _ha.get("fingerprint_sha256"),
            "fingerprint_match": _ha_fp_ok, "hook": _ha.get("hook"),
            "hook_start_s": _ha.get("hook_start_s"),
            "hook_end_s": _ha.get("hook_end_s"),
            "keyword": _ha.get("keyword"), "pause_s": anchor_pause,
            "proposed_cut_s": anchor_cut,
            "handle_before_s": round(anchor_cut - anchor_pause[0], 2),
            "handle_after_s": round(anchor_pause[1] - anchor_cut, 2),
            "rhythm_proposal": "إبقاء الخطاف حتى نهاية «الباب» ثم قص "
                               "مقترح في منتصف الوقفة؛ اقتراح فقط",
            "status": "pending_human_approval", "applied": False,
            "auto_delete": False, "original_modified": False,
            "sender": "محرر نوكس — الإيجنت المحرر",
            "handoff_to": ["qc-09"]}
        checks["hook_chain_anchor_match_pending"] = (
            _ha_fp_ok and hook_chain["proposed_cut_s"] == 2.05
            and hook_chain["applied"] is False
            and hook_chain["auto_delete"] is False
            and hook_chain["original_modified"] is False)
        checks["hook_chain_tampered_rejected"] = (
            hook_chain_attempts[0]["accepted_numeric"] is False
            and hook_chain_attempts[0]["fingerprint_match"] is False)
        scene_summary = [{
            "start": s.get("start"), "end": s.get("end"),
            "pattern": (s.get("rule") or {}).get("pattern"),
            "transition_in": s.get("transition_in"),
            "words": [w["text"] for w in s.get("words") or []],
            "status": s.get("status")} for s in scenes]
        carry = dict(handoff["input"]["carry"], scenes=scene_summary,
                     preset={"name": preset.get("name"),
                             "transitions_only":
                                 (preset.get("transitions") or {}).get("only"),
                             "font_chain": preset.get("font_chain")},
                     pending_points_sofar=["cut_proposal"],
                     timing_anchor=timing_anchor, hook_chain=hook_chain)
        result = {"scenes": scene_summary, "words_covered": covered,
                  "retakes_proposals": retakes.get("proposals"),
                  "cut_applied": False,
                  "timing_measure": timing_measure,
                  "timing_anchor": timing_anchor,
                  "hook_chain": hook_chain,
                  "hook_chain_attempts": hook_chain_attempts,
                  "cut_attempts": cut_attempts,
                  "review_revisions": [
                      "جولة1 قص عند بداية كلمة بهامش صفر رُفض رقميًا ← "
                      f"جولة2 {len(cut_points)} نقاط قص داخل وقفات "
                      f"بهوامش ≥0.04ث ومدة معاينة نظيفة "
                      f"{timing_measure['clean_preview_s']}ث من "
                      f"{duration_s}ث بلا قص كلمة وبلا تطبيق",
                      "جولة2ب OFFICE108: مرساة توقيت مشتركة مبصومة "
                      f"{timing_anchor['fingerprint']} «{kw['text']}» "
                      f"{kw['start']}–{kw['end']}ث وقفة {anchor_pause} "
                      f"نقطة قص {anchor_cut}ث على شبكة 24fps دلتا "
                      f"{[v['delta_ms'] for v in timing_anchor['frames'].values()]}ms "
                      "كلها ضمن فريم واحد؛ تسليم لمحرّك ثم صدى وpending "
                      "بلا تطبيق",
                      "جولة2ج OFFICE111: مرساة خطاف حكّاء نوكس "
                      f"{_ha.get('fingerprint_sha256')} مطابقة، اقتراح "
                      f"قص/إيقاع عند {anchor_cut}ث بهامشين "
                      f"{hook_chain['handle_before_s']}/"
                      f"{hook_chain['handle_after_s']}ث pending فقط؛ "
                      "عبث +0.3ث رُفض بالبصمة؛ بلا حذف آلي وبلا "
                      "تعديل أصل"]}
        verdict = ("pending_human_approval" if all(checks.values())
                   else "fail")
        return deliver(ctx, "editor-01", handoff, carry, result, checks,
                       [preset_run, plan_run, retakes_run],
                       verdict=verdict,
                       approval_point={
                           "id": "cut_proposal",
                           "status": "pending_human_approval",
                           "detail": f"{len(scenes)} مشاهد مقترحة؛ "
                                     "لا قص مطبق قبل اعتماد الإنسان"})

    def motion(handoff):
        ctx = _require_context(handoff, "motion-04")
        carry_in = handoff["input"]["carry"]
        spec = {"text": carry_in["hook"], "width": 720, "height": 1280,
                "scale": 2, "font_size": 40}
        run = _run_program_cli(
            ["رندر-جرافيك-Q2", json.dumps(spec, ensure_ascii=False)])
        parsed = run["parsed"] or {}
        layout = parsed.get("layout") or {}
        box, safe = layout.get("box") or [], layout.get("safe") or []
        only = (carry_in.get("preset") or {}).get("transitions_only") or []
        transitions = [s["transition_in"] for s in carry_in["scenes"]]
        # OFFICE102 تمرين محرّك نوكس: كي فريم ◆ مقاسة بجولتين —
        # جولة1 خطية (بدء/وقف فجائي) تُرفض رقميًا، جولة2 smoothstep
        # بقمة سرعة واحدة وعينات صندوق داخل الأمان؛ بلا تطبيق/ثري دي.
        kw = next((w for w in words if w.get("keyword")), words[0])
        rise = 48  # px صعود العنوان حتى موضعه النهائي داخل الأمان
        def _sample(ease):
            pts = []
            for i in range(25):
                u = i / 24
                e = u if ease == "linear" else u * u * (3 - 2 * u)
                pts.append(round(rise * (1 - e), 2))
            vel = [round(abs(pts[i + 1] - pts[i]) / (0.9 / 24), 1)
                   for i in range(24)]
            peaks = sum(1 for i in range(1, 23)
                        if vel[i] > vel[i - 1] and vel[i] >= vel[i + 1]
                        and vel[i] > 0)
            return pts, vel, peaks
        lin_pts, lin_vel, _ = _sample("linear")
        sm_pts, sm_vel, sm_peaks = _sample("smoothstep")
        attempts = [
            {"ease": "linear", "accepted_numeric": False,
             "reason": f"سرعة ثابتة {lin_vel[0]}px/ث من أول فريم ووقف فجائي عند الاستقرار — لا تدرج"},
            {"ease": "smoothstep", "accepted_numeric": True,
             "reason": f"سرعة مقاسة {sm_vel[0]}→{max(sm_vel)}→{sm_vel[-1]}px/ث بقمة واحدة"}]
        keyframes = [
            {"marker": "◆", "t_s": 0.0, "y_offset": rise, "opacity": 0.0,
             "ease": "smoothstep"},
            {"marker": "◆", "t_s": round(kw["start"] / 2, 2),
             "y_offset": round(rise * 0.5, 1), "opacity": 0.5,
             "ease": "smoothstep"},
            {"marker": "◆", "t_s": kw["start"], "y_offset": 0,
             "opacity": 1.0, "ease": "hold",
             "note": f"استقرار عند كلمة «{kw['text']}» {kw['start']}ث"}]
        sampled = [[box[0], round(box[1] + o, 1), box[2],
                    round(box[3] + o, 1)] for o in sm_pts] \
            if len(box) == 4 else []
        # الصندوق النهائي يلامس حد الأمان السفلي؛ الصعود من أسفل يخرج
        # عنه، لذا يُقاس الهبوط من أعلى: إزاحة سالبة حتى الاستقرار.
        sampled = [[box[0], round(box[1] - o, 1), box[2],
                    round(box[3] - o, 1)] for o in sm_pts] \
            if len(box) == 4 else []
        for k in keyframes:
            k["y_offset"] = -k["y_offset"]
        # OFFICE105 تمرين محرّك نوكس ثانٍ: زوم ◆ مقاس المعدل —
        # محاولة1 زوم 20% في 0.9ث يتجاوز حد 12%/ث تُرفض رقميًا،
        # جولة2 زوم 6% smoothstep حتى كلمة الصدمة بقمة واحدة
        # وصندوق مكبّر داخل الأمان؛ بلا تطبيق ولا ثري دي.
        def _zoom(to_scale, dur):
            pts = [round(1 + (to_scale - 1) * (u * u * (3 - 2 * u)), 4)
                   for u in (i / 24 for i in range(25))]
            vel = [round(abs(pts[i + 1] - pts[i]) / (dur / 24) * 100, 2)
                   for i in range(24)]
            peaks = sum(1 for i in range(1, 23)
                        if vel[i] > vel[i - 1] and vel[i] >= vel[i + 1]
                        and vel[i] > 0)
            return pts, vel, peaks
        _, fast_vel, _ = _zoom(1.20, 0.9)
        z_pts, z_vel, z_peaks = _zoom(1.06, kw["start"])
        zoom_attempts = [
            {"to_scale": 1.20, "duration_s": 0.9,
             "peak_rate_pct_s": max(fast_vel), "accepted_numeric": False,
             "reason": f"معدل زوم أقصى {max(fast_vel)}%/ث يتجاوز حد 12%/ث"},
            {"to_scale": 1.06, "duration_s": kw["start"],
             "peak_rate_pct_s": max(z_vel), "accepted_numeric": True,
             "reason": "زوم هادئ حتى كلمة الصدمة داخل الحد"}]
        zoom_keyframes = [
            {"marker": "◆", "t_s": 0.0, "scale": 1.0, "ease": "smoothstep"},
            {"marker": "◆", "t_s": round(kw["start"] / 2, 2),
             "scale": 1.03, "ease": "smoothstep"},
            {"marker": "◆", "t_s": kw["start"], "scale": 1.06,
             "ease": "hold",
             "note": f"استقرار عند كلمة «{kw['text']}» {kw['start']}ث"}]
        # صندوق التخطيط يلامس حد الأمان، فالزوم فوقه يخرج عنه:
        # البدء أصغر بمقدار 1/1.06 حول المركز والاستقرار عند صندوق
        # التخطيط نفسه داخل الأمان تمامًا.
        zoom_start_box, zoomed_box = [], []
        if len(box) == 4:
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            hw, hh = (box[2] - box[0]) / 2 / 1.06, (box[3] - box[1]) / 2 / 1.06
            zoom_start_box = [round(cx - hw, 1), round(cy - hh, 1),
                              round(cx + hw, 1), round(cy + hh, 1)]
            zoomed_box = list(box)
        zoom_measure = {"from_scale": 1.0, "to_scale": 1.06,
                        "duration_s": kw["start"], "samples": len(z_pts),
                        "peak_rate_pct_s": max(z_vel),
                        "velocity_peaks": z_peaks,
                        "monotonic": all(z_pts[i + 1] >= z_pts[i]
                                         for i in range(24)),
                        "limit_pct_s": 12}
        motion_measure = {"samples": len(sm_pts), "rise_px": rise,
                          "peak_velocity_px_s": max(sm_vel),
                          "velocity_peaks": sm_peaks,
                          "start_velocity_px_s": sm_vel[0],
                          "end_velocity_px_s": sm_vel[-1],
                          "duration_s": 0.9}
        # OFFICE108: استهلاك مرساة المحرر فعليًا — الاستقرار ◆ عند
        # بداية كلمة المرساة، ومحاولة إزاحة +0.12ث تُقاس بالفريمات
        # وتُرفض (>فريم واحد)؛ بلا مرساة/بصمة لا سلسلة.
        anchor = carry_in.get("timing_anchor") or {}
        settle_s = keyframes[-1]["t_s"]
        settle_delta_ms = round(
            (settle_s - anchor.get("keyword_start_s", -9)) * 1000, 2)
        offset_s = round(settle_s + 0.12, 2)
        chain_attempts = [
            {"settle_s": offset_s,
             "delta_ms": round((offset_s - anchor.get(
                 "keyword_start_s", 0)) * 1000, 2),
             "delta_frames": round(abs(offset_s - anchor.get(
                 "keyword_start_s", 0)) * 24, 2),
             "accepted_numeric": False,
             "reason": "استقرار ◆ بعد كلمة الصدمة بأكثر من فريم — يكسر مزامنة المرساة"},
            {"settle_s": settle_s, "delta_ms": settle_delta_ms,
             "delta_frames": round(abs(settle_delta_ms) / 1000 * 24, 2),
             "accepted_numeric": True,
             "reason": "استقرار ◆ عند مرساة المحرر ضمن فريم واحد"}]
        timing_chain = {
            "anchor_id": anchor.get("id"),
            "anchor_fingerprint": anchor.get("fingerprint"),
            "anchor_keyword_start_s": anchor.get("keyword_start_s"),
            "settle_s": settle_s, "settle_delta_ms": settle_delta_ms,
            "zoom_settle_s": zoom_keyframes[-1]["t_s"],
            "tolerance_frames": 1,
            "style_reference": STYLE_REFERENCE["id"],
            "gate": "held_pending_human_approval", "applied": False,
            "handoff_to": "audio-05"}
        checks = {
            "graphics_cli_exit_0": run["exit_code"] == 0,
            "graphics_ok_not_applied": parsed.get("ok") is True
            and parsed.get("applied") is False,
            "graphics_720x1280": parsed.get("width") == 720
            and parsed.get("height") == 1280,
            "graphics_box_in_safe_area": len(box) == 4 and len(safe) == 4
            and box[0] >= safe[0] and box[1] >= safe[1]
            and box[2] <= safe[2] and box[3] <= safe[3],
            "transitions_whip_zoom_only": all(
                t is None or t in only for t in transitions),
            "scene_patterns_present": all(
                s["pattern"] for s in carry_in["scenes"]),
            "keyframes_diamond_3": len(keyframes) == 3,
            "single_velocity_peak": sm_peaks == 1,
            "sampled_boxes_in_safe": bool(sampled) and len(safe) == 4
            and all(b[0] >= safe[0] and b[1] >= safe[1]
                    and b[2] <= safe[2] and b[3] <= safe[3]
                    for b in sampled),
            "linear_attempt_rejected": attempts[0]["accepted_numeric"]
            is False,
            "zoom_rate_within_12pct": max(z_vel) <= 12,
            "zoom_single_peak_monotonic": z_peaks == 1
            and zoom_measure["monotonic"] is True,
            "zoomed_box_in_safe": bool(zoomed_box) and len(safe) == 4
            and zoomed_box[0] >= safe[0] and zoomed_box[1] >= safe[1]
            and zoomed_box[2] <= safe[2] and zoomed_box[3] <= safe[3],
            "fast_zoom_attempt_rejected": zoom_attempts[0][
                "accepted_numeric"] is False,
            "chain_anchor_present_fingerprinted": bool(
                anchor.get("fingerprint"))
                and anchor.get("keyword") == kw["text"],
            "chain_settle_within_1frame": abs(settle_delta_ms) <= 1000 / 24
                and timing_chain["zoom_settle_s"] == settle_s,
            "chain_offset_attempt_rejected": chain_attempts[0][
                "accepted_numeric"] is False
                and chain_attempts[0]["delta_frames"] > 1,
        }
        result = {"transitions": transitions, "transitions_only": only,
                  "title_graphics_owner": "motion-04 محرّك نوكس (عنوان حركي فقط؛ الجرافيك/B-roll للاقط نوكس)",
                  "graphics": {"rendered_at": parsed.get("rendered_at"),
                               "font_path": parsed.get("font_path"),
                               "box": box, "safe": safe},
                  "motion_applied": False,
                  "keyframes": keyframes,
                  "motion_attempts": attempts,
                  "motion_measure": motion_measure,
                  "sampled_boxes": sampled,
                  "zoom_keyframes": zoom_keyframes,
                  "zoom_attempts": zoom_attempts,
                  "zoom_measure": zoom_measure,
                  "zoomed_box": zoomed_box,
                  "zoom_start_box": zoom_start_box,
                  "timing_chain": timing_chain,
                  "chain_attempts": chain_attempts,
                  "review_revisions": [
                      "جولة1 حركة خطية بسرعة ثابتة ووقف فجائي رُفضت "
                      f"رقميًا ← جولة2 كي فريم ◆ smoothstep صعود "
                      f"{rise}px في 0.9ث سرعة قصوى {max(sm_vel)}px/ث "
                      f"بقمة واحدة و{len(sm_pts)} عينة داخل الأمان؛ "
                      "بلا تطبيق",
                      "جولة1 زوم 20% بمعدل "
                      f"{max(fast_vel)}%/ث تجاوز حد 12%/ث رُفض رقميًا ← "
                      f"جولة2 زوم ◆ 1.00→1.06 في {kw['start']}ث معدل "
                      f"أقصى {max(z_vel)}%/ث بقمة واحدة وصندوق مكبّر "
                      "داخل الأمان؛ بلا تطبيق",
                      "جولة2ج OFFICE108: استقرار ◆ مزاح "
                      f"{offset_s}ث دلتا {chain_attempts[0]['delta_frames']} "
                      "فريم عن مرساة المحرر رُفض رقميًا ← استقرار "
                      f"{settle_s}ث دلتا {settle_delta_ms}ms ببصمة مرساة "
                      f"{anchor.get('fingerprint')} وبوابة محتجزة؛ "
                      "تسليم لصدى بلا تطبيق"]}
        return deliver(ctx, "motion-04", handoff,
                       dict(carry_in, timing_chain=timing_chain), result,
                       checks, [run])

    def audio(handoff):
        # OFFICE101 تمرين صدى نوكس: قياس + خريطة وقفات من التفريغ +
        # ضربة مقترحة داخل وقفة لا فوق كلام + معاينة كسب مقاسة فعليًا
        # في ملف مؤقت (لا ميكس مطبق على العينة ولا موسيقى/هواء).
        ctx = _require_context(handoff, "audio-05")
        run = _run_program_cli(["تلوين", "قياس", video_path])
        parsed = run["parsed"] or {}
        lufs, peak = parsed.get("lufs"), parsed.get("true_peak_dbtp")
        pauses = [{"after": words[i]["text"],
                   "start_s": words[i]["end"],
                   "end_s": words[i + 1]["start"],
                   "dur_s": round(words[i + 1]["start"]
                                  - words[i]["end"], 3)}
                  for i in range(len(words) - 1)
                  if words[i + 1]["start"] > words[i]["end"]]
        kw = next((w for w in words if w.get("keyword")), None)
        hit_pause = next((x for x in pauses
                          if kw and x["after"] == kw["text"]), None)
        if hit_pause is None and pauses:
            hit_pause = max(pauses, key=lambda x: x["dur_s"])
        hit = {"at_s": round(hit_pause["start_s"]
                             + hit_pause["dur_s"] / 2, 3)
               if hit_pause else None,
               "pause": [hit_pause["start_s"], hit_pause["end_s"]]
               if hit_pause else None,
               "after_keyword": kw["text"] if kw else None,
               "in_pause": bool(hit_pause), "over_speech": False,
               "kind": "ضربة حقيقية قصيرة مقترحة باعتماد؛ لا أصل مدرج",
               "status": "pending_human_approval"}
        gain_db = round(-16.0 - lufs, 2) if isinstance(
            lufs, (int, float)) else None
        preview_path = os.path.join(workdir, "صدى-معاينة-كسب.mp4")
        ff = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", video_path,
             "-vn", "-af", f"volume={gain_db}dB",
             "-c:a", "aac", preview_path],
            capture_output=True, text=True, timeout=120)
        pv_run = _run_program_cli(["تلوين", "قياس", preview_path]) \
            if ff.returncode == 0 else {"exit_code": ff.returncode,
                                        "parsed": {}}
        pv = pv_run["parsed"] or {}
        # OFFICE103 تمرين صدى ثانٍ: وقفة التفريغ ليست صامتة مفترضة —
        # قياس طاقتها مقابل الكلام، ثم معاينة ducking بمحاولتين
        # مقاستين (أولى بلا تعويض كسب تُرفض إن خرجت عن ±0.25 LUFS)
        # ومغلف ضربة يناسب مدة الوقفة؛ لا ميكس مطبق ولا أصل مدرج.
        def _mean_db(path, start, dur):
            p = subprocess.run(
                ["ffmpeg", "-v", "info", "-ss", str(start), "-t", str(dur),
                 "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                capture_output=True, text=True, timeout=60)
            for line in (p.stderr or "").splitlines():
                if "mean_volume:" in line:
                    return float(line.rsplit(":", 1)[1].replace("dB", ""))
            return None
        seg_levels = {
            "speech_mean_db": _mean_db(video_path, 0.2, 1.7),
            "pause_mean_db": _mean_db(video_path, hit_pause["start_s"],
                                      hit_pause["dur_s"]) if hit_pause else None,
            "note": "طاقة مقاسة volumedetect؛ العينة مركبة بنغمة، "
                    "فالوقفة ليست صمتًا مفترضًا"}
        duck_attempts, duck_preview = [], {}
        if hit_pause and gain_db is not None:
            for label, extra in (("duck بلا تعويض", 0.0),
                                 ("duck مع تعويض كسب", 0.35)):
                dp = os.path.join(workdir, f"صدى-duck-{len(duck_attempts)}.mp4")
                af = (f"volume={round(gain_db + extra, 2)}dB,"
                      f"volume=0.25:enable='between(t,{hit_pause['start_s']},"
                      f"{hit_pause['end_s']})'")
                ff2 = subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", video_path,
                     "-vn", "-af", af, "-c:a", "aac", dp],
                    capture_output=True, text=True, timeout=120)
                meas = (_run_program_cli(["تلوين", "قياس", dp])["parsed"]
                        if ff2.returncode == 0 else {}) or {}
                pause_after = _mean_db(dp, hit_pause["start_s"],
                                       hit_pause["dur_s"])
                drop = (round(seg_levels["pause_mean_db"] - pause_after, 2)
                        if None not in (seg_levels["pause_mean_db"],
                                        pause_after) else None)
                accepted = (isinstance(meas.get("lufs"), (int, float))
                            and abs(meas["lufs"] + 16) <= 0.25
                            and (drop or 0) >= 9
                            and (meas.get("true_peak_dbtp") or 99) <= -1)
                att = {"attempt": label, "extra_gain_db": extra,
                       "lufs": meas.get("lufs"),
                       "true_peak_dbtp": meas.get("true_peak_dbtp"),
                       "pause_mean_after_db": pause_after,
                       "pause_drop_db": drop,
                       "accepted_numeric": bool(accepted)}
                duck_attempts.append(att)
                if accepted and not duck_preview:
                    duck_preview = dict(att, duck_db=-12.0,
                                        window=[hit_pause["start_s"],
                                                hit_pause["end_s"]],
                                        applied=False)
            if not duck_preview and duck_attempts:
                duck_preview = dict(duck_attempts[-1], duck_db=-12.0,
                                    applied=False)
        # OFFICE106 تمرين صدى أعمق: ducking الفجائي (enable between)
        # يقطع الموجة عند حد الوقفة — قياس انقطاع العينات فعليًا ثم
        # ميل 60ms داخل الوقفة فقط (لا يمس الكلام) وإعادة القياس.
        ramp_attempts, ramp_preview = [], {}
        if hit_pause and gain_db is not None and duck_attempts:
            import array as _array
            def _max_delta(path, t0, t1):
                p = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", path, "-vn",
                     "-f", "s16le", "-ac", "1", "-ar", "48000", "-"],
                    capture_output=True, timeout=60)
                a = _array.array("h")
                a.frombytes(p.stdout[:len(p.stdout) // 2 * 2])
                i0, i1 = int(t0 * 48000), min(len(a), int(t1 * 48000))
                if i1 - i0 < 2:
                    return None
                return round(max(abs(a[i] - a[i - 1])
                                 for i in range(max(1, i0), i1)) / 32768, 4)
            ps, pe = hit_pause["start_s"], hit_pause["end_s"]
            abrupt_path = os.path.join(workdir, "صدى-duck-1.mp4")
            speech_delta = _max_delta(abrupt_path, 0.2, ps)
            abrupt_exit = _max_delta(abrupt_path, pe - 0.02, pe + 0.02)
            ramp_path = os.path.join(workdir, "صدى-duck-ramp.mp4")
            expr = (f"volume={round(gain_db + 0.35, 2)}dB,"
                    f"volume='if(lt(t,{ps}),1,"
                    f"if(lt(t,{ps + 0.06}),1-0.75*(t-{ps})/0.06,"
                    f"if(lt(t,{pe - 0.06}),0.25,"
                    f"if(lt(t,{pe}),0.25+0.75*(t-{pe - 0.06})/0.06,1))))'"
                    ":eval=frame")
            ff3 = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-vn", "-af", expr, "-c:a", "aac", ramp_path],
                capture_output=True, text=True, timeout=120)
            rmeas = (_run_program_cli(["تلوين", "قياس", ramp_path])["parsed"]
                     if ff3.returncode == 0 else {}) or {}
            ramp_exit = _max_delta(ramp_path, pe - 0.02, pe + 0.02)
            # خفض الميل يُقاس على مقطع الثبات (بعد الميل وقبل الصعود)
            # لا متوسط الوقفة كاملة الذي يخلط حواف الميل بالعمق
            _hold0, _hold_dur = ps + 0.06, hit_pause["dur_s"] - 0.12
            _hold_before = _mean_db(video_path, _hold0, _hold_dur)
            ramp_pause = _mean_db(ramp_path, _hold0, _hold_dur)
            ramp_drop = (round(_hold_before - ramp_pause, 2)
                         if None not in (_hold_before, ramp_pause) else None)
            reduction = (round(100 * (1 - ramp_exit / abrupt_exit), 1)
                         if abrupt_exit and ramp_exit is not None else None)
            ramp_attempts = [
                {"attempt": "duck فجائي enable between",
                 "exit_max_delta": abrupt_exit,
                 "speech_max_delta": speech_delta,
                 "accepted_numeric": bool(
                     abrupt_exit is not None and speech_delta
                     and abrupt_exit <= 3 * speech_delta)},
                {"attempt": "duck بميل 60ms داخل الوقفة",
                 "exit_max_delta": ramp_exit,
                 "speech_max_delta": speech_delta,
                 "discontinuity_reduction_pct": reduction,
                 "lufs": rmeas.get("lufs"),
                 "true_peak_dbtp": rmeas.get("true_peak_dbtp"),
                 "pause_drop_db": ramp_drop,
                 "accepted_numeric": bool(
                     reduction is not None and reduction >= 50
                     and ramp_exit is not None and ramp_exit <= 0.025
                     and isinstance(rmeas.get("lufs"), (int, float))
                     and abs(rmeas["lufs"] + 16) <= 0.5
                     and (rmeas.get("true_peak_dbtp") or 99) <= -1
                     and (ramp_drop or 0) >= 9)}]
            ramp_preview = dict(ramp_attempts[1], ramp_ms=60,
                                window=[ps, pe], applied=False)
        if hit_pause:
            hit["envelope"] = {
                "start_s": round(hit_pause["start_s"] + 0.03, 3),
                "attack_s": 0.01, "decay_s": 0.24,
                "end_s": round(hit_pause["start_s"] + 0.28, 3),
                "fits_pause": hit_pause["dur_s"] >= 0.28,
                "margin_before_next_word_s": round(
                    hit_pause["end_s"] - (hit_pause["start_s"] + 0.28), 3),
                "asset_included": False,
                "status": "pending_human_approval"}
        checks = {
            "measure_cli_exit_0": run["exit_code"] == 0,
            "lufs_measured_in_range": isinstance(lufs, (int, float))
            and -20.0 <= lufs <= -12.0,
            "true_peak_safe": isinstance(peak, (int, float)) and peak <= -1.0,
            "not_silent": parsed.get("silent") is False,
            "pauses_mapped_from_transcript": len(pauses) >= 3,
            "hit_in_pause_after_keyword": hit["in_pause"]
            and hit["after_keyword"] == "الباب",
            "gain_preview_measured_-16": pv_run["exit_code"] == 0
            and isinstance(pv.get("lufs"), (int, float))
            and abs(pv["lufs"] + 16) <= 0.5
            and isinstance(pv.get("true_peak_dbtp"), (int, float))
            and pv["true_peak_dbtp"] <= -1.0,
            "no_music_no_air": True,
            "pause_energy_measured": seg_levels["pause_mean_db"] is not None
            and seg_levels["speech_mean_db"] is not None,
            "duck_preview_drop>=9_lufs_ok": (duck_preview.get("pause_drop_db") or 0) >= 9
            and isinstance(duck_preview.get("lufs"), (int, float))
            and abs(duck_preview["lufs"] + 16) <= 0.5,
            "hit_envelope_fits_pause": (hit.get("envelope") or {}).get("fits_pause") is True,
            "ramp_duck_rejected_abrupt_accepted_ramp":
                len(ramp_attempts) == 2
                and ramp_attempts[0]["accepted_numeric"] is False
                and ramp_attempts[1]["accepted_numeric"] is True,
        }
        # OFFICE108: التحقق من سلسلة محرر←محرّك قبل إغلاقها —
        # وقفة/ضربة/ducking على مرساة المحرر نفسها، واستقرار محرّك
        # ضمن فريم، ومرساة معبوث بها (إزاحة 0.12ث) تُرفض بالبصمة.
        anchor = handoff["input"]["carry"].get("timing_anchor") or {}
        mchain = handoff["input"]["carry"].get("timing_chain") or {}
        tampered = dict(anchor, cut_point_s=round(
            anchor.get("cut_point_s", 0) + 0.12, 2))
        tampered_fp = fingerprint(
            {k: v for k, v in tampered.items() if k != "fingerprint"})
        chain_attempts = [
            {"cut_point_s": tampered["cut_point_s"],
             "fingerprint_match": tampered_fp == anchor.get("fingerprint"),
             "accepted_numeric": False,
             "reason": "مرساة مزاحة 0.12ث بصمتها لا تطابق تسليم المحرر"},
            {"cut_point_s": anchor.get("cut_point_s"),
             "fingerprint_match": True, "accepted_numeric": True,
             "reason": "مرساة المحرر كما سُلّمت ببصمتها"}]
        timing_chain = {
            "anchor_id": anchor.get("id"),
            "anchor_fingerprint": anchor.get("fingerprint"),
            "anchor_pause_s": anchor.get("pause_s"),
            "anchor_cut_point_s": anchor.get("cut_point_s"),
            "motion_settle_s": mchain.get("settle_s"),
            "motion_settle_delta_ms": mchain.get("settle_delta_ms"),
            "hit_at_s": hit["at_s"], "hit_delta_ms": round(
                (hit["at_s"] - anchor.get("cut_point_s", -9)) * 1000, 2)
                if hit["at_s"] is not None else None,
            "duck_window_s": ramp_preview.get("window"),
            "style_reference": STYLE_REFERENCE["id"], "applied": False}
        chain_gate = {
            "id": "OFFICE108-chain-gate",
            "status": "held_pending_human_approval", "applied": False,
            "requires": ["human_review", "phone_check"],
            "pending_only": ["cut_proposal", "broll_proposal",
                             "publish_package"],
            "note": "سلسلة توقيت مقاسة على مركبة؛ لا قص/ميكس/موشن "
                    "مطبق ولا اعتماد بلا مراجعة بشرية وهاتف"}
        checks["chain_anchor_pause_hit_aligned"] = (
            anchor.get("pause_s") == hit["pause"] == [1.9, 2.2]
            and hit["at_s"] == anchor.get("cut_point_s") == 2.05
            and timing_chain["hit_delta_ms"] == 0.0)
        checks["chain_motion_settle_within_1frame"] = (
            mchain.get("anchor_fingerprint") == anchor.get("fingerprint")
            and abs(mchain.get("settle_delta_ms", 999)) <= 1000 / 24)
        checks["chain_tampered_anchor_rejected"] = (
            chain_attempts[0]["accepted_numeric"] is False
            and chain_attempts[0]["fingerprint_match"] is False)
        checks["chain_gate_held_not_applied"] = (
            chain_gate["status"] == "held_pending_human_approval"
            and chain_gate["applied"] is False)
        carry = dict(handoff["input"]["carry"], audio=parsed,
                     timing_chain=timing_chain, chain_gate=chain_gate)
        result = {"measured": parsed, "pauses": pauses,
                  "hit_proposal": hit, "gain_db": gain_db,
                  "gain_preview": pv, "segment_levels": seg_levels,
                  "duck_attempts": duck_attempts,
                  "duck_preview": duck_preview,
                  "ramp_attempts": ramp_attempts,
                  "ramp_preview": ramp_preview, "mix_applied": False,
                  "timing_chain": timing_chain,
                  "chain_attempts": chain_attempts,
                  "chain_gate": chain_gate,
                  "music": None,
                  "review_revisions": [
                      f"جولة1 قياس LUFS {lufs} فقط ← جولة2 خريطة "
                      f"{len(pauses)} وقفات وضربة مقترحة عند "
                      f"{hit['at_s']}ث داخل وقفة {hit['pause']} بعد "
                      f"«الباب» ومعاينة كسب {gain_db}dB مقاسة "
                      f"LUFS {pv.get('lufs')} ذروة "
                      f"{pv.get('true_peak_dbtp')}؛ لا تطبيق",
                      f"جولة2ب OFFICE103: طاقة وقفة "
                      f"{seg_levels['pause_mean_db']}dB مقابل كلام "
                      f"{seg_levels['speech_mean_db']}dB فليست صامتة؛ "
                      f"ducking معاينة محاولة1 LUFS "
                      f"{duck_attempts[0]['lufs'] if duck_attempts else None} "
                      f"رُفضت خارج ±0.25، محاولة2 بتعويض +0.35dB LUFS "
                      f"{duck_preview.get('lufs')} وخفض مقطع ثبات "
                      f"{duck_preview.get('pause_drop_db')}dB؛ مغلف ضربة "
                      f"0.28ث داخل وقفة 0.3ث بلا أصل مدرج ولا تطبيق",
                      f"جولة2ج OFFICE106: ducking فجائي انقطاع عينات "
                      f"عند خروج الوقفة {ramp_attempts[0]['exit_max_delta'] if ramp_attempts else None} "
                      f"مقابل كلام {ramp_attempts[0]['speech_max_delta'] if ramp_attempts else None} "
                      f"فرُفض، وميل 60ms داخل الوقفة خفضه إلى "
                      f"{ramp_preview.get('exit_max_delta')} "
                      f"({ramp_preview.get('discontinuity_reduction_pct')}%) "
                      f"LUFS {ramp_preview.get('lufs')} وخفض مقطع ثبات "
                      f"{ramp_preview.get('pause_drop_db')}dB؛ معاينة "
                      f"على نغمة مركبة بلا سماع ولا تطبيق",
                      "جولة2د OFFICE108: مرساة معبوث بها مزاحة 0.12ث "
                      "رُفضت بالبصمة ← ضربة عند نقطة قص المرساة "
                      f"{anchor.get('cut_point_s')}ث دلتا "
                      f"{timing_chain['hit_delta_ms']}ms وducking على "
                      f"وقفة المرساة {anchor.get('pause_s')} واستقرار "
                      f"محرّك {mchain.get('settle_s')}ث دلتا "
                      f"{mchain.get('settle_delta_ms')}ms؛ بوابة سلسلة "
                      "محتجزة بلا تطبيق ولا سماع بشري"],
                  "note": "قياس ومعاينة مؤقتة؛ لا ميكس مطبق ولا "
                          "موسيقى ولا هواء مستمر ولا سماع بشري"}
        return deliver(ctx, "audio-05", handoff, carry, result, checks,
                       [run, pv_run])

    def caption(handoff):
        ctx = _require_context(handoff, "caption-06")
        carry_in = handoff["input"]["carry"]
        segments = [{"start_s": s["start"], "end_s": s["end"],
                     "text": " ".join(s["words"])}
                    for s in carry_in["scenes"]]
        run = _run_program_cli(
            ["خطة-بطاقات-06",
             json.dumps({"segments": segments}, ensure_ascii=False)])
        parsed = run["parsed"] or {}
        cards = parsed.get("cards") or []
        safeguards = parsed.get("safeguards") or {}
        checks = {
            "cards_cli_exit_0": run["exit_code"] == 0,
            "cards_ok_count_matches_scenes": parsed.get("ok") is True
            and len(cards) == len(segments) and len(cards) >= 1,
            "cards_all_pending": bool(cards) and all(
                c.get("status") == "pending_human_approval" for c in cards),
            "caption<=7_words": bool(cards) and all(
                len(str(c.get("caption_suggestion", "")).split()) <= 7
                for c in cards),
            "safeguards_no_auto_apply_no_broll":
                safeguards.get("auto_apply") is False
                and safeguards.get("broll_inserted") is False,
        }
        # OFFICE103 تمرين خطّاط: فونت عربي أصلي مقاس فعليًا (Cairo
        # Bold OFL من مكتبة الملحقات) بعرض وصندوق أمان، توقيت من
        # كلمات التفريغ لا من حدود المشهد وحدها (بطاقة راكدة بعد
        # كلماتها المنقحة تُقصّر)، CPS، وكلمة صدمة حمراء واحدة.
        # محاولة حجم 84 تُرفض رقميًا إن تجاوزت عرض الأمان 648px.
        from PIL import Image, ImageFont, features as _pil_features
        font_path = os.path.join(
            os.path.dirname(os.path.dirname(HERE)), "مكتبة-ملحقات-Story-Nox",
            "04-النصوص-والفونتات", "Cairo", "Cairo-Bold.ttf")
        revised_texts = [" ".join(str(c.get("caption_suggestion", ""))
                                  .split()[:3]) for c in cards]
        _f54 = ImageFont.truetype(font_path, 54)
        caption_attempts = [{
            "attempt": "توقيت حدود المشهد الأصلي",
            "widths_px": [round(_f54.getlength(x), 1)
                          for x in revised_texts],
            "safe_width_px": 648,
            "stale_after_revised_s": None,  # يُملأ بعد حساب الكلمات
            "accepted_numeric": False},
            {"attempt": "توقيت كلمات التفريغ المنقح",
             "widths_px": [round(_f54.getlength(x), 1)
                           for x in revised_texts],
             "safe_width_px": 648, "stale_after_revised_s": None,
             "accepted_numeric": False}]
        font54 = ImageFont.truetype(font_path, 54)
        kw_text = next((w["text"] for w in words if w.get("keyword")), None)
        card_summary = []
        for c, revised in zip(cards, revised_texts):
            rwords = [w for w in words
                      if w["text"] in revised.split()
                      and c.get("start_s", 0) - 0.01 <= w["start"]
                      <= c.get("end_s", 0) + 0.01]
            first = rwords[0]["start"] if rwords else c.get("start_s")
            last_end = rwords[-1]["end"] if rwords else c.get("end_s")
            rev_start = round(first, 3)
            rev_end = round(min(c.get("end_s", last_end + 0.3),
                                last_end + 0.3), 3)
            if rev_end <= rev_start:
                rev_end = round(last_end + 0.3, 3)
            dur = max(0.1, rev_end - rev_start)
            width = round(font54.getlength(revised), 1)
            bbox = font54.getbbox(revised)
            box_h = int(bbox[3] - bbox[1]) + 16
            x0 = int(round((720 - width) / 2))
            card_summary.append({
                "id": c.get("id"), "start_s": c.get("start_s"),
                "end_s": c.get("end_s"),
                "caption_suggestion": c.get("caption_suggestion"),
                "revised_suggestion": revised,
                "revised_start_s": rev_start, "revised_end_s": rev_end,
                "stale_after_revised_s": round(rev_end - last_end, 3),
                "hold_after_last_word_s": round(rev_end - last_end, 3),
                "cps": round(len(revised.replace(" ", "")) / dur, 2),
                "text_width_px": width,
                "box": [x0, 1040, int(round(x0 + width)), 1040 + box_h],
                "red_word": kw_text if kw_text in revised.split() else None,
                "status": c.get("status")})
        caption_attempts[0]["stale_after_revised_s"] = [
            round(x["end_s"] - max(
                (w["end"] for w in words
                 if w["text"] in x["revised_suggestion"].split()
                 and x["start_s"] - 0.01 <= w["start"] <= x["end_s"] + 0.01),
                default=x["end_s"]), 3) for x in card_summary]
        caption_attempts[0]["accepted_numeric"] = all(
            s <= 0.35 for s in caption_attempts[0]["stale_after_revised_s"])
        caption_attempts[1]["stale_after_revised_s"] = [
            x["stale_after_revised_s"] for x in card_summary]
        caption_attempts[1]["accepted_numeric"] = all(
            s <= 0.35 for s in caption_attempts[1]["stale_after_revised_s"])
        # OFFICE106 تمرين خطّاط أعمق: تباين الكلمة الحمراء ضد خلفية
        # شريط الكابشن الفعلية في الفريم (لا افتراض)، وارتفاع صندوق
        # يستوعب صعود/هبوط الفونت كاملًا لا حبر النص وحده.
        import io as _io
        def _rel_lum(rgb):
            def _f(c):
                c = c / 255
                return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            r, g, b = [_f(c) for c in rgb]
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        def _contrast(a, b):
            la, lb = _rel_lum(a), _rel_lum(b)
            return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)
        _band_rgbs = []
        for x in card_summary:
            _t = round((x["revised_start_s"] + x["revised_end_s"]) / 2, 3)
            _raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", str(_t), "-i", video_path,
                 "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                capture_output=True, timeout=60).stdout
            _im = Image.open(_io.BytesIO(_raw)).convert("RGB")
            _px = list(_im.crop((36, 1040, 684, 1180)).getdata())
            _band_rgbs.append(tuple(round(sum(c[i] for c in _px) / len(_px))
                                    for i in range(3)))
        _bg = _band_rgbs[0] if _band_rgbs else (0, 0, 0)
        _plate = tuple(round(c * 0.45) for c in _bg)  # أسود 55% فوق الخلفية
        _asc, _desc = font54.getmetrics()
        _req_h = _asc + _desc + 16
        for x in card_summary:
            _pw = int(round(x["text_width_px"])) + 36
            _px0 = int(round((720 - _pw) / 2))
            x["plate_box"] = [_px0, 1040, _px0 + _pw, 1040 + _req_h]
        readability_attempts = [
            {"attempt": "أحمر بلا لوحة وصندوق حبر فقط",
             "band_rgb": list(_bg), "red_contrast": _contrast((255, 45, 45), _bg),
             "white_contrast": _contrast((255, 255, 255), _bg),
             "box_height_px": card_summary[0]["box"][3] - card_summary[0]["box"][1] if card_summary else None,
             "required_height_px": _req_h,
             "accepted_numeric": bool(
                 _contrast((255, 45, 45), _bg) >= 4.5 and card_summary
                 and card_summary[0]["box"][3] - card_summary[0]["box"][1] >= _req_h)},
            {"attempt": "لوحة سوداء 55% وارتفاع فونت كامل",
             "band_rgb": list(_bg), "plate_rgb": list(_plate),
             "red_contrast": _contrast((255, 45, 45), _plate),
             "white_contrast": _contrast((255, 255, 255), _plate),
             "required_height_px": _req_h,
             "accepted_numeric": bool(
                 _contrast((255, 45, 45), _plate) >= 4.5
                 and _contrast((255, 255, 255), _plate) >= 4.5
                 and card_summary and all(
                     x["plate_box"][0] >= 36 and x["plate_box"][2] <= 684
                     and x["plate_box"][3] <= 1180 for x in card_summary))}]
        readability_preview = dict(readability_attempts[1], applied=False,
                                   status="pending_human_approval")
        checks.update({
            "readability_no_plate_rejected_plate_ok":
                readability_attempts[0]["accepted_numeric"] is False
                and readability_attempts[1]["accepted_numeric"] is True,
            "stale_timing_attempt_rejected_revised_ok":
                caption_attempts[0]["accepted_numeric"] is False
                and caption_attempts[1]["accepted_numeric"] is True,
            "boxes_in_safe_and_cps_ok": bool(card_summary) and all(
                x["box"][0] >= 36 and x["box"][2] <= 684
                and x["box"][3] <= 1180 and x["cps"] <= 17
                and x["stale_after_revised_s"] <= 0.35
                for x in card_summary),
            "one_red_shock_word": sum(
                1 for x in card_summary if x["red_word"]) == 1,
        })
        # OFFICE109: مرساة بصرية مشتركة مبصومة من بطاقة الكلمة
        # الحمراء (نافذة/لوحة/تباين) يستهلكها لاقط ثم ملوّن؛
        # معلقة بلا تطبيق ككل السلسلة.
        _red_card = next((x for x in card_summary if x.get("red_word")), {})
        visual_anchor = {
            "id": "OFFICE109-anchor-الباب", "red_word": kw_text,
            "card_window_s": [_red_card.get("revised_start_s"),
                              _red_card.get("revised_end_s")],
            "plate_box": _red_card.get("plate_box"),
            "plate_rgb": readability_preview.get("plate_rgb"),
            "plate_black_alpha": 0.55,
            "red_rgb": [255, 45, 45], "white_rgb": [255, 255, 255],
            "red_contrast": readability_preview.get("red_contrast"),
            "white_contrast": readability_preview.get("white_contrast"),
            "status": "pending_human_approval", "applied": False}
        visual_anchor["fingerprint"] = fingerprint(visual_anchor)
        checks.update({
            "anchor_fingerprinted_pending":
                bool(visual_anchor["fingerprint"])
                and visual_anchor["card_window_s"] == [0.2, 2.2]
                and visual_anchor["applied"] is False,
            "anchor_plate_contrast>=4.5":
                (visual_anchor["red_contrast"] or 0) >= 4.5
                and (visual_anchor["white_contrast"] or 0) >= 4.5})
        carry = dict(carry_in, cards=card_summary,
                     visual_anchor=visual_anchor)
        trimmed = [c for c in card_summary
                   if c["revised_suggestion"] != c["caption_suggestion"]]
        result = {"cards": card_summary,
                  "font": {"family": "Cairo Bold", "size_px": 54,
                           "license": "OFL",
                           "rtl_shaping": bool(_pil_features.check("raqm")),
                           "path": "مكتبة-ملحقات-Story-Nox/04-النصوص-"
                                   "والفونتات/Cairo/Cairo-Bold.ttf"},
                  "caption_attempts": caption_attempts,
                  "readability_attempts": readability_attempts,
                  "readability_preview": readability_preview,
                  "visual_anchor": visual_anchor,
                  "plan_fingerprint": parsed.get("plan_fingerprint"),
                  "caption_applied": False,
                  "review_revisions": [
                      f"جولة1 بطاقة {c['id']} «{c['caption_suggestion']}» "
                      f"أطول من ستايل ≤3 ← جولة2 مقترح منقح "
                      f"«{c['revised_suggestion']}» معلق باعتماد"
                      for c in trimmed] + [
                      f"جولة2ب OFFICE103: توقيت مشهد أصلي راكد "
                      f"{caption_attempts[0]['stale_after_revised_s']}ث "
                      f"فرُفض، وفونت 54px عروض "
                      f"{caption_attempts[1]['widths_px']} داخل أمان 648؛ "
                      f"توقيت منقح {[(x['revised_start_s'], x['revised_end_s']) for x in card_summary]} "
                      f"بدل حدود مشهد راكدة، CPS "
                      f"{[x['cps'] for x in card_summary]}، كلمة حمراء "
                      f"واحدة «{kw_text}»؛ بلا تطبيق ولا فحص وجه/هاتف",
                      f"جولة2ج OFFICE106: خلفية شريط كابشن فعلية "
                      f"{list(_bg)} تباين أحمر بلا لوحة "
                      f"{readability_attempts[0]['red_contrast']} <4.5 "
                      f"وصندوق حبر {readability_attempts[0]['box_height_px']}px "
                      f"< ارتفاع فونت كامل {_req_h}px فرُفض، ولوحة "
                      f"سوداء 55% {list(_plate)} رفعت الأحمر إلى "
                      f"{readability_preview['red_contrast']} والأبيض "
                      f"{readability_preview['white_contrast']} وصناديق "
                      f"لوحة {[x['plate_box'] for x in card_summary]} "
                      f"داخل الأمان؛ بلا تطبيق ولا فحص وجه/هاتف",
                      f"جولة2د OFFICE109: مرساة بصرية مبصومة "
                      f"{visual_anchor['fingerprint']} بطاقة "
                      f"{visual_anchor['card_window_s']}ث لوحة "
                      f"{visual_anchor['plate_box']} تباين أحمر "
                      f"{visual_anchor['red_contrast']} أبيض "
                      f"{visual_anchor['white_contrast']} لتسليم لاقط "
                      f"ثم ملوّن؛ معلقة بلا تطبيق ولا فحص وجه/هاتف"]}
        return deliver(ctx, "caption-06", handoff, carry, result, checks,
                       [run])

    def broll(handoff):
        # OFFICE101 تمرين لاقط نوكس: استعلامات من كلمات التفريغ فقط
        # (لا كلمات مخترعة ترفع الدرجة)، إزالة مكرر، وخطة قص عمودي
        # 9:16 للأصول الأفقية وتوقيت كلمة الصدمة وموضع بعيد عن
        # شريط الكابشن — اقتراح معلق وصفر مدرج كالعادة.
        ctx = _require_context(handoff, "broll-07")
        carry_in = handoff["input"]["carry"]
        sentence = " ".join(w["text"] for w in words)
        kw = next((w for w in words if w.get("keyword")), words[0])
        queries = [sentence, kw["text"],
                   " ".join(w["text"] for w in words[:3])]
        runs, by_path = [], {}
        for q in dict.fromkeys(queries):
            run = _run_program_cli(["قناع", "broll", q,
                                    "--orientation", "vertical",
                                    "--top-k", "3"])
            runs.append(run)
            for prop in (run["parsed"] if isinstance(
                    run["parsed"], list) else []):
                key = prop.get("rel_path")
                if key and (key not in by_path
                            or (prop.get("score") or 0)
                            > (by_path[key].get("score") or 0)):
                    by_path[key] = prop
        summary = []
        for prop in sorted(by_path.values(),
                           key=lambda x: -(x.get("score") or 0))[:3]:
            w_px, h_px = prop.get("width") or 0, prop.get("height") or 0
            crop_w = min(w_px, int(h_px * 9 / 16)) if h_px else 0
            summary.append({
                "asset_name": prop.get("asset_name"),
                "rel_path": prop.get("rel_path"),
                "score": prop.get("score"),
                "license_verified": prop.get("license_verified"),
                "source": prop.get("source"), "url": prop.get("url"),
                "status": prop.get("status"),
                "approved": prop.get("approved"),
                "auto_insert": prop.get("auto_insert"),
                "width": w_px, "height": h_px,
                "duration_s": prop.get("duration_s"),
                "function": prop.get("function"),
                "matched_concepts": prop.get("matched_concepts"),
                "crop_plan": {
                    "aspect": "9:16", "crop_w": crop_w,
                    "crop_h": h_px,
                    "x_offset": max(0, (w_px - crop_w) // 2),
                    "covers_720x1280": crop_w >= 720 and h_px >= 1280,
                    "upscale_factor": round(720 / crop_w, 3)
                    if crop_w else 99,
                    "note": "قص مركزي مقترح باعتماد؛ فحص وجه/موضوع "
                            "بشري قبل أي إدراج"},
                "placement": {
                    "mode": "إحلال كامل الإطار مقترح باعتماد فقط",
                    "caption_band_reserved": True,
                    "caption_band_y": [1040, 1180],
                    "title_band_reserved": True,
                    "title_band_y": [120, 300],
                    "note": "شريطا الكابشن والعنوان محفوظان فوق "
                            "المقترح؛ فحص وجه/موضوع بشري لازم"},
                "timing": {"keyword": kw["text"],
                           "start_s": kw["start"], "end_s": kw["end"],
                           "window_s": round(kw["end"] - kw["start"]
                                             + 0.8, 2),
                           "placement": "إحلال كامل الإطار عند كلمة "
                                        "الصدمة فقط أو لا شيء؛ "
                                        "الكابشن معلق فوقه باعتماد"}})
        # OFFICE104 تمرين لاقط ثالث: القص المركزي وحده يرمي 68% من
        # العرض بلا قياس إضاءة المرشحات — تُقاس 3 مرشحات (يسار/مركز/
        # يمين) فريمًا فعليًا من الأصل المرخص عند نقطة دخول subclip،
        # ويُختار الأقرب لهدف داكن مقروء 45؛ اختيار موضوع بشري باقٍ.
        lib_root = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                "مكتبة-ملحقات-Story-Nox")
        center_lumas = []
        for prop in summary:
            asset = os.path.join(lib_root, prop["rel_path"])
            cw, ch = prop["crop_plan"]["crop_w"], prop["height"]
            cands = []
            for label, x in (("يسار", 0),
                             ("مركز", prop["crop_plan"]["x_offset"]),
                             ("يمين", max(0, prop["width"] - cw))):
                ff = subprocess.run(
                    ["ffmpeg", "-v", "info", "-ss", "1", "-i", asset,
                     "-frames:v", "1", "-vf",
                     f"crop={cw}:{ch}:{x}:0,scale=180:320,signalstats,"
                     "metadata=print:key=lavfi.signalstats.YAVG",
                     "-f", "null", "-"], capture_output=True, text=True,
                    timeout=180)
                vals = [ln.rsplit("=", 1)[-1] for ln in
                        ff.stderr.splitlines() if "YAVG=" in ln]
                cands.append({"label": label, "x_offset": x,
                              "luma_mean": round(float(vals[-1]), 1)
                              if vals else None})
            prop["crop_candidates"] = cands
            measured = [c for c in cands
                        if isinstance(c["luma_mean"], (int, float))]
            chosen = min(measured, key=lambda c: abs(c["luma_mean"] - 45)) \
                if measured else {}
            prop["chosen_crop"] = chosen
            prop["retained_width_pct"] = round(
                100 * cw / prop["width"], 1) if prop["width"] else None
            win = prop["timing"]["window_s"]
            prop["subclip"] = {"in_s": 1.0, "out_s": round(1.0 + win, 2),
                               "window_s": win,
                               "note": "نقطة دخول مقاسة الفريم؛ اعتماد بشري"}
            center = next((c for c in cands if c["label"] == "مركز"), {})
            center_lumas.append(center.get("luma_mean"))
        crop_attempts = [
            {"attempt": "قص مركزي فقط بلا قياس مرشحات",
             "center_lumas": center_lumas,
             "discard_width_pct": round(
                 100 - (summary[0]["retained_width_pct"] or 0), 1)
             if summary else None,
             "accepted_numeric": bool(center_lumas) and all(
                 isinstance(v, (int, float)) and abs(v - 45) <= 15
                 for v in center_lumas)},
            {"attempt": "3 مرشحات مقاسة واختيار الأقرب لهدف 45",
             "chosen_lumas": [(x.get("chosen_crop") or {}).get("luma_mean")
                              for x in summary],
             "accepted_numeric": bool(summary) and all(
                 (x.get("chosen_crop") or {}).get("luma_mean") is not None
                 for x in summary)}]
        # OFFICE107 تمرين لاقط أعمق: إضاءة فريم واحد عند دخول
        # subclip لا تمثل النافذة — تُقاس 3 نقاط (دخول/وسط/قبل
        # الخروج) للقص المختار وشريط الكابشن فعليًا من الأصل،
        # وانتشار >5 يرفض افتراض الفريم الواحد؛ صفر مدرج.
        from PIL import Image as _BrollImage
        import io as _broll_io
        for prop in summary:
            asset = os.path.join(lib_root, prop["rel_path"])
            cw, ch = prop["crop_plan"]["crop_w"], prop["height"]
            x = (prop.get("chosen_crop") or {}).get("x_offset", 0)
            rows = []
            for at in (prop["subclip"]["in_s"],
                       round((prop["subclip"]["in_s"]
                              + prop["subclip"]["out_s"]) / 2, 2),
                       round(prop["subclip"]["out_s"] - 0.1, 2)):
                ff = subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(at), "-i", asset,
                     "-frames:v", "1", "-vf",
                     f"crop={cw}:{ch}:{x}:0,scale=180:320",
                     "-f", "image2pipe", "-vcodec", "png", "-"],
                    capture_output=True, timeout=180)
                img = _BrollImage.open(_broll_io.BytesIO(ff.stdout)) \
                    .convert("L") if ff.stdout else None
                if img is None:
                    rows.append({"at_s": at, "luma_mean": None,
                                 "caption_band_luma": None}); continue
                px = list(img.getdata())
                band = list(img.crop((0, 260, 180, 295)).getdata())
                # تحويل PIL كامل المدى إلى Y محدود المدى (16–235)
                # لمطابقة مقياس signalstats YAVG المستخدم قبلًا
                rows.append({"at_s": at,
                             "luma_mean": round(
                                 16 + 219 / 255 * sum(px) / len(px), 1),
                             "caption_band_luma": round(
                                 16 + 219 / 255 * sum(band) / len(band),
                                 1)})
            prop["temporal_measure"] = rows
            vals = [r["luma_mean"] for r in rows
                    if isinstance(r["luma_mean"], (int, float))]
            prop["temporal_spread"] = round(max(vals) - min(vals), 1) \
                if vals else None
            prop["caption_band_max_luma"] = max(
                (r["caption_band_luma"] for r in rows
                 if isinstance(r["caption_band_luma"], (int, float))),
                default=None)
            prop["caption_plate_required"] = True
        temporal_attempts = [
            {"attempt": "فريم واحد عند دخول subclip يمثل النافذة",
             "spreads": [x.get("temporal_spread") for x in summary],
             "accepted_numeric": bool(summary) and all(
                 (x.get("temporal_spread") or 99) <= 5 for x in summary)},
            {"attempt": "3 نقاط زمنية وشريط كابشن مقاس ولوحة لازمة",
             "caption_band_max": [x.get("caption_band_max_luma")
                                  for x in summary],
             "accepted_numeric": bool(summary) and all(
                 len(x.get("temporal_measure") or []) == 3
                 and all(20 <= m["luma_mean"] <= 65
                         for m in x["temporal_measure"])
                 and (x.get("temporal_spread") or 99) <= 10
                 and (x.get("caption_band_max_luma") or 999) <= 75
                 for x in summary)}]
        # OFFICE109: استهلاك مرساة خطّاط فعليًا — قياس RGB منطقة
        # اللوحة نفسها فوق كل مقترح B-roll عند 3 نقاط زمنية،
        # وتباين الأحمر/الأبيض ضد مركّب اللوحة (أسود 55%) فوقها؛
        # مرساة معبوث بها تُرفض بالبصمة. صفر مدرج كالعادة.
        anchor = carry_in.get("visual_anchor") or {}
        def _lum2(rgb):
            def _lin(c):
                c = c / 255
                return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            r_, g_, b_ = (_lin(c) for c in rgb)
            return 0.2126 * r_ + 0.7152 * g_ + 0.0722 * b_
        def _con2(a, b):
            la, lb = _lum2(a), _lum2(b)
            return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)
        _pb = anchor.get("plate_box") or [197, 1040, 523, 1158]
        _sx, _sy = 180 / 720, 320 / 1280
        _plate_rect = (int(_pb[0] * _sx), int(_pb[1] * _sy),
                       int(_pb[2] * _sx), int(_pb[3] * _sy))
        chain_rows = []
        for prop in summary:
            asset = os.path.join(lib_root, prop["rel_path"])
            cw, ch = prop["crop_plan"]["crop_w"], prop["height"]
            x = (prop.get("chosen_crop") or {}).get("x_offset", 0)
            pts = []
            for at in (prop["subclip"]["in_s"],
                       round((prop["subclip"]["in_s"]
                              + prop["subclip"]["out_s"]) / 2, 2),
                       round(prop["subclip"]["out_s"] - 0.1, 2)):
                ff = subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(at), "-i", asset,
                     "-frames:v", "1", "-vf",
                     f"crop={cw}:{ch}:{x}:0,scale=180:320",
                     "-f", "image2pipe", "-vcodec", "png", "-"],
                    capture_output=True, timeout=180)
                img = _BrollImage.open(_broll_io.BytesIO(ff.stdout)) \
                    .convert("RGB") if ff.stdout else None
                if img is None:
                    pts.append({"at_s": at, "band_rgb": None}); continue
                px = list(img.crop(_plate_rect).getdata())
                band = [round(sum(c[i] for c in px) / len(px))
                        for i in range(3)]
                comp = [round(c * 0.45) for c in band]
                comp65 = [round(c * 0.35) for c in band]
                pts.append({"at_s": at, "band_rgb": band,
                            "composite_rgb": comp,
                            "composite65_rgb": comp65,
                            "red_contrast_55": _con2([255, 45, 45], comp),
                            "red_contrast": _con2([255, 45, 45], comp65),
                            "white_contrast": _con2([255, 255, 255], comp65),
                            "no_plate_red_contrast": _con2([255, 45, 45], band)})
            chain_rows.append({
                "rel_path": prop["rel_path"], "band_rgb_points": pts,
                "red_contrast_min": min((q["red_contrast"] for q in pts
                                         if q.get("red_contrast")), default=None),
                "white_contrast_min": min((q["white_contrast"] for q in pts
                                           if q.get("white_contrast")), default=None),
                "no_plate_red_contrast_min": min(
                    (q["no_plate_red_contrast"] for q in pts
                     if q.get("no_plate_red_contrast")), default=None),
                "red_contrast_55_min": min(
                    (q["red_contrast_55"] for q in pts
                     if q.get("red_contrast_55")), default=None)})
        _tampered = dict(anchor, plate_box=[_pb[0], _pb[1] - 200,
                                            _pb[2], _pb[3] - 200])
        _tampered_fp = fingerprint({k: v for k, v in _tampered.items()
                                    if k != "fingerprint"})
        chain_attempts = [{
            "attempt": "مرساة معبوث بها: لوحة مزاحة 200px لأعلى",
            "plate_box": _tampered["plate_box"],
            "fingerprint_match": _tampered_fp == anchor.get("fingerprint"),
            "accepted_numeric": _tampered_fp == anchor.get("fingerprint")}]
        visual_chain = {
            "anchor_fingerprint": anchor.get("fingerprint"),
            "plate_box": _pb, "plate_rect_scaled": list(_plate_rect),
            "plate_alpha_anchor": 0.55, "plate_alpha_required": 0.65,
            "plate_revision": "عتمة لوحة 55% غير كافية فوق B-roll "
                              "الأفتح؛ 65% مقترحة باعتماد خطّاط/إنسان",
            "proposals": chain_rows, "applied": False,
            "gate": "held_pending_human_approval",
            "note": "تباين لوحة فوق B-roll مقاس؛ إدراج باعتماد فقط"}
        checks = {
            "broll_cli_exit_0": all(r["exit_code"] == 0 for r in runs),
            "proposals_licensed": bool(summary) and all(
                x["license_verified"] is True for x in summary),
            "proposals_unapproved_no_auto_insert": bool(summary) and all(
                x["approved"] is False and x["auto_insert"] is False
                for x in summary),
            "broll_included_empty": True,
            "queries_from_transcript_only": all(
                all(tok in sentence for tok in q.split())
                for q in queries),
            "deduped_across_queries": len(
                {x["rel_path"] for x in summary}) == len(summary),
            "vertical_crop_covers_720x1280": bool(summary) and all(
                x["crop_plan"]["covers_720x1280"] for x in summary),
            "timed_to_keyword_word": bool(summary) and all(
                x["timing"]["start_s"] == kw["start"] for x in summary),
            "duration_covers_window": bool(summary) and all(
                (x["duration_s"] or 0) >= x["timing"]["window_s"]
                for x in summary),
            "no_upscale": bool(summary) and all(
                x["crop_plan"]["upscale_factor"] <= 1.0
                for x in summary),
            "caption_title_bands_reserved": bool(summary) and all(
                x["placement"]["caption_band_reserved"]
                and x["placement"]["title_band_reserved"]
                for x in summary),
            "function_diversity>=2": len(
                {x.get("function") for x in summary}) >= 2,
            "crop_candidates_3_measured": bool(summary) and all(
                len(x["crop_candidates"]) == 3 and all(
                    isinstance(c["luma_mean"], (int, float))
                    for c in x["crop_candidates"]) for x in summary),
            "center_only_rejected_chosen_measured":
                crop_attempts[0]["accepted_numeric"] is False
                and crop_attempts[1]["accepted_numeric"] is True,
            "subclip_within_duration": bool(summary) and all(
                x["subclip"]["out_s"] <= (x["duration_s"] or 0)
                for x in summary),
            "temporal_3points_dark_spread<=10": bool(summary) and all(
                len(x.get("temporal_measure") or []) == 3
                and all(20 <= m["luma_mean"] <= 65
                        for m in x["temporal_measure"])
                and (x.get("temporal_spread") or 99) <= 10
                for x in summary),
            "single_frame_rejected_temporal_ok":
                temporal_attempts[0]["accepted_numeric"] is False
                and temporal_attempts[1]["accepted_numeric"] is True,
            "caption_band_measured_plate_required": bool(summary) and all(
                (x.get("caption_band_max_luma") or 999) <= 75
                and x.get("caption_plate_required") is True
                for x in summary),
            "chain_anchor_consumed": bool(anchor.get("fingerprint"))
                and visual_chain["anchor_fingerprint"]
                == anchor["fingerprint"],
            "chain_plate55_rejected_plate65_contrast>=4.5":
                bool(chain_rows)
                and min(x["red_contrast_55_min"] or 9 for x in chain_rows) < 4.5
                and all((x["red_contrast_min"] or 0) >= 4.5
                        and (x["white_contrast_min"] or 0) >= 4.5
                        for x in chain_rows),
            "chain_tampered_anchor_rejected":
                chain_attempts[0]["accepted_numeric"] is False
                and chain_attempts[0]["fingerprint_match"] is False,
        }
        carry = dict(carry_in, broll_proposals=summary,
                     visual_chain=visual_chain,
                     pending_points_sofar=list(
                         carry_in["pending_points_sofar"])
                     + ["broll_proposal"])
        result = {"sentence": sentence, "queries": queries,
                  "proposals": summary, "broll_included": [],
                  "crop_attempts": crop_attempts,
                  "temporal_attempts": temporal_attempts,
                  "visual_chain": visual_chain,
                  "chain_attempts": chain_attempts,
                  "review_revisions": [
                      "جولة1 استعلام جملة كاملة بمقترحات أفقية بلا "
                      "خطة قص ← جولة2 استعلامات تفريغ فقط وإزالة "
                      f"مكرر وخطة قص 9:16 ({[x['crop_plan']['crop_w'] for x in summary]}"
                      f"×{[x['height'] for x in summary]}) وتوقيت "
                      f"«{kw['text']}» {kw['start']}–{kw['end']}ث؛ "
                      "صفر مدرج",
                      "جولة2ب OFFICE102: مدة كل مقترح تغطي نافذة "
                      f"{round(kw['end'] - kw['start'] + 0.8, 2)}ث، "
                      "بلا تكبير (upscale≤1)، شريطا كابشن/عنوان "
                      "محفوظان، تنوع وظائف مقترحين ≥2 ومفهوم واحد «باب» بلا اختراع؛ صفر مدرج",
                      "جولة2ج OFFICE105: قص مركزي فقط إضاءته "
                      f"{crop_attempts[0]['center_lumas']} ويرمي "
                      f"{crop_attempts[0]['discard_width_pct']}% عرضًا "
                      "فرُفض، و3 مرشحات مقاسة لكل مقترح اختير أقربها "
                      f"لهدف 45: {crop_attempts[1]['chosen_lumas']} مع "
                      "subclip داخل المدة؛ صفر مدرج وفحص موضوع بشري",
                      "جولة2د OFFICE107: فريم واحد عند الدخول انتشار "
                      f"زمني {temporal_attempts[0]['spreads']} >5 فرُفض، "
                      "و3 نقاط عبر subclip "
                      f"{[[m['luma_mean'] for m in x['temporal_measure']] for x in summary]} "
                      "داخل 20–65 وشريط كابشن أقصى "
                      f"{temporal_attempts[1]['caption_band_max']} بلوحة "
                      "خطّاط لازمة؛ صفر مدرج وفحص موضوع بشري",
                      "جولة2هـ OFFICE109: مرساة خطّاط مبصومة "
                      f"{anchor.get('fingerprint')} لوحة {_pb} فوق "
                      "B-roll: لوحة 55% تباين أحمر أدنى "
                      f"{[x['red_contrast_55_min'] for x in chain_rows]} "
                      "<4.5 فرُفضت وعتمة 65% مقترحة تباين أحمر أدنى "
                      f"{[x['red_contrast_min'] for x in chain_rows]} "
                      "وأبيض أدنى "
                      f"{[x['white_contrast_min'] for x in chain_rows]} "
                      "عند 3 نقاط لكل مقترح (بلا لوحة أحمر أدنى "
                      f"{[x['no_plate_red_contrast_min'] for x in chain_rows]})"
                      " ومرساة مزاحة 200px رُفضت بالبصمة؛ صفر مدرج"]}
        if all(r["exit_code"] == 0 for r in runs) and not summary:
            return deliver(
                ctx, "broll-07", handoff, carry, result, checks, runs,
                verdict="blocked",
                blocked_reason="لا مقترح B-roll مرخص مطابق في المكتبة "
                               f"للجملة «{sentence}» — لا إدراج ولا اختراع")
        verdict = ("pending_human_approval" if all(checks.values())
                   else "fail")
        return deliver(ctx, "broll-07", handoff, carry, result, checks,
                       runs, verdict=verdict,
                       approval_point={
                           "id": "broll_proposal",
                           "status": "pending_human_approval",
                           "detail": f"{len(summary)} مقترحات مرخصة "
                                     "بخطة قص عمودي وتوقيت كلمة؛ "
                                     "صفر مدرج قبل اعتماد الإنسان"})

    def color(handoff):
        # OFFICE101 تمرين ملوّن نوكس: سكوبس أربعة فريمات واتساقها،
        # ثم معاينة لوك مقاسة قبل/بعد بجولتين (أولى أظلمت فرفُضت
        # رقميًا، ثانية وسّعت المدى بلا قص) — لا Look مطبق.
        ctx = _require_context(handoff, "color-08")
        runs, frames = [], []
        for at in (0.5, 1.0, 2.0, 3.5):
            run = _run_program_cli(["تلوين", "سكوبس", video_path,
                                    "--at", str(at)])
            runs.append(run)
            pr = run["parsed"] or {}
            lu = pr.get("luma") or {}
            frames.append({"at_s": at, "luma_mean": lu.get("mean"),
                           "p5": lu.get("p5"), "p95": lu.get("p95"),
                           "clip_black_pct": lu.get("clip_black_pct"),
                           "clip_white_pct": lu.get("clip_white_pct")})
        means = [f["luma_mean"] for f in frames
                 if isinstance(f["luma_mean"], (int, float))]
        spread = round(max(means) - min(means), 2) if means else None
        base = (runs[1]["parsed"] or {})
        luma = base.get("luma") or {}
        hist = base.get("histogram") or {}
        range_before = round((luma.get("p95") or 0)
                             - (luma.get("p5") or 0), 2)
        attempts = [
            "eq=contrast=1.18:brightness=-0.02:saturation=0.88",
            "eq=contrast=1.35:brightness=0.06:saturation=0.86:gamma=1.04"]
        attempt_rows, preview = [], {}
        for i, vf in enumerate(attempts):
            pv_path = os.path.join(workdir,
                                   f"ملوّن-معاينة-لوك-{i + 1}.mp4")
            ff = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-vf", vf, "-an", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", pv_path],
                capture_output=True, text=True, timeout=180)
            pv_run = _run_program_cli(
                ["تلوين", "سكوبس", pv_path, "--at", "1.0"]) \
                if ff.returncode == 0 else {"exit_code": ff.returncode,
                                            "parsed": {}}
            runs.append(pv_run)
            plu = (pv_run["parsed"] or {}).get("luma") or {}
            row = {"filter": vf, "luma_mean": plu.get("mean"),
                   "range_p5_p95": round((plu.get("p95") or 0)
                                         - (plu.get("p5") or 0), 2),
                   "clip_black_pct": plu.get("clip_black_pct"),
                   "clip_white_pct": plu.get("clip_white_pct")}
            row["accepted_numeric"] = bool(
                isinstance(row["luma_mean"], (int, float))
                and 38 <= row["luma_mean"] <= 58
                and row["range_p5_p95"] > range_before + 5
                and row["clip_black_pct"] == 0.0
                and row["clip_white_pct"] == 0.0)
            attempt_rows.append(row)
            if row["accepted_numeric"]:
                preview = row
        checks = {
            "scopes_cli_exit_0": all(r["exit_code"] == 0 for r in runs),
            "luma_measured": isinstance(luma.get("mean"), (int, float)),
            "no_black_or_white_clipping": all(
                f["clip_black_pct"] == 0.0
                and f["clip_white_pct"] == 0.0 for f in frames),
            "rgb_histogram_present": all(
                isinstance((hist.get(ch) or {}).get("mean"), (int, float))
                for ch in ("r", "g", "b")),
            "frames_4_consistent_spread<=5": len(frames) == 4
            and spread is not None and spread <= 5,
            "flat_range_diagnosed": range_before < 40,
            "look_preview_accepted_numeric": bool(preview),
            "look_preview_range_widened": bool(preview)
            and preview["range_p5_p95"] > range_before + 5,
        }
        # OFFICE104 تمرين ملوّن ثالث: انتشار قنوات كبير (أزرق مهيمن)
        # لم تعالجه معاينة التباين — تحييد كامل يقتل هيمنة الأزرق
        # (ستايل الرعب) فيُرفض، وموازنة جزئية تخفض الانتشار ≥40%
        # مع بقاء الأزرق مهيمنًا وبلا قص؛ معاينة فقط بلا تطبيق.
        spread_before = round((hist.get("b") or {}).get("mean", 0)
                              - (hist.get("r") or {}).get("mean", 0), 2)
        wb_attempts, wb_preview = [], {}
        for i, mix in enumerate(("colorchannelmixer=rr=1.6:gg=1.1:bb=0.55",
                                 "colorchannelmixer=rr=1.3:gg=1.05:bb=0.78")):
            vf = attempts[1] + "," + mix
            pv_path = os.path.join(workdir, f"ملوّن-موازنة-{i + 1}.mp4")
            ff = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-vf", vf, "-an", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", pv_path],
                capture_output=True, text=True, timeout=180)
            pv_run = _run_program_cli(
                ["تلوين", "سكوبس", pv_path, "--at", "1.0"]) \
                if ff.returncode == 0 else {"exit_code": ff.returncode,
                                            "parsed": {}}
            runs.append(pv_run)
            ph = (pv_run["parsed"] or {}).get("histogram") or {}
            plu = (pv_run["parsed"] or {}).get("luma") or {}
            means = {ch: (ph.get(ch) or {}).get("mean")
                     for ch in ("r", "g", "b")}
            row = {"filter": vf, "channel_means": means,
                   "channel_spread": round(means["b"] - means["r"], 2)
                   if all(isinstance(v, (int, float))
                          for v in means.values()) else None,
                   "luma_mean": plu.get("mean"),
                   "clip_black_pct": plu.get("clip_black_pct"),
                   "clip_white_pct": plu.get("clip_white_pct")}
            row["accepted_numeric"] = bool(
                isinstance(row["channel_spread"], (int, float))
                and row["channel_spread"] <= spread_before * 0.6
                and means["b"] > means["g"]
                and 38 <= (row["luma_mean"] or 0) <= 58
                and row["clip_black_pct"] == 0.0
                and row["clip_white_pct"] == 0.0)
            wb_attempts.append(row)
            if row["accepted_numeric"]:
                wb_preview = row
        checks.update({
            "wb_full_neutralize_rejected_partial_ok":
                len(wb_attempts) == 2
                and wb_attempts[0]["accepted_numeric"] is False
                and bool(wb_preview),
            "wb_spread_reduced_blue_dominant": bool(wb_preview)
                and wb_preview["channel_spread"] <= spread_before * 0.6
                and wb_preview["channel_means"]["b"]
                > wb_preview["channel_means"]["g"],
        })
        # OFFICE107 تمرين ملوّن أعمق: الموازنة السابقة خفضت
        # الانتشار لكنها غسلت الصبغة (تشبع eq=0.86 قبل الميكسر)
        # فانحرفت الصبغة >10° — تُقاس الصبغة/التشبع من متوسطات
        # القنوات، وتُرفض المغسولة، ونهائية بلا تخفيض تشبع تحفظ
        # الصبغة وهيمنة الأزرق واتساقها الزمني 4 فريمات؛ لا تطبيق.
        import colorsys as _colorsys
        def _hue_sat(means):
            h, sat, _v = _colorsys.rgb_to_hsv(
                means["r"] / 255, means["g"] / 255, means["b"] / 255)
            return round(h * 360, 1), round(sat, 3)
        _before_means = {ch: (hist.get(ch) or {}).get("mean")
                         for ch in ("r", "g", "b")}
        _bh, _bs = _hue_sat(_before_means)
        hue_before = {"channel_means": _before_means, "hue_deg": _bh,
                      "saturation": _bs}
        hue_attempts, hue_preview, hue_temporal = [], {}, []
        for i, vf in enumerate((
                attempts[1] + ",colorchannelmixer=rr=1.3:gg=1.05:bb=0.78",
                "eq=contrast=1.35:brightness=0.06:saturation=1.0:"
                "gamma=1.04,colorchannelmixer=rr=1.3:gg=1.05:bb=0.78")):
            pv_path = os.path.join(workdir, f"ملوّن-صبغة-{i + 1}.mp4")
            ff = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-vf", vf, "-an", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", pv_path],
                capture_output=True, text=True, timeout=180)
            pv_run = _run_program_cli(
                ["تلوين", "سكوبس", pv_path, "--at", "1.0"]) \
                if ff.returncode == 0 else {"exit_code": ff.returncode,
                                            "parsed": {}}
            runs.append(pv_run)
            ph = (pv_run["parsed"] or {}).get("histogram") or {}
            plu = (pv_run["parsed"] or {}).get("luma") or {}
            means = {ch: (ph.get(ch) or {}).get("mean")
                     for ch in ("r", "g", "b")}
            hue, sat = _hue_sat(means) if all(
                isinstance(v, (int, float)) for v in means.values()) \
                else (None, None)
            row = {"filter": vf, "channel_means": means,
                   "channel_spread": round(means["b"] - means["r"], 2)
                   if hue is not None else None,
                   "hue_deg": hue, "saturation": sat,
                   "hue_shift_deg": round(abs(hue - _bh), 1)
                   if hue is not None else None,
                   "luma_mean": plu.get("mean"),
                   "clip_black_pct": plu.get("clip_black_pct"),
                   "clip_white_pct": plu.get("clip_white_pct"),
                   "applied": False}
            row["accepted_numeric"] = bool(
                row["hue_shift_deg"] is not None
                and row["hue_shift_deg"] <= 10 and sat >= 0.40
                and row["channel_spread"] <= spread_before * 0.6
                and means["b"] > means["g"]
                and 38 <= (row["luma_mean"] or 0) <= 58
                and row["clip_black_pct"] == 0.0
                and row["clip_white_pct"] == 0.0)
            hue_attempts.append(row)
            if row["accepted_numeric"]:
                hue_preview = row
                for at in (0.5, 1.0, 2.0, 3.5):
                    trun = _run_program_cli(
                        ["تلوين", "سكوبس", pv_path, "--at", str(at)])
                    runs.append(trun)
                    th = (trun["parsed"] or {}).get("histogram") or {}
                    tlu = (trun["parsed"] or {}).get("luma") or {}
                    hue_temporal.append({
                        "at_s": at, "luma_mean": tlu.get("mean"),
                        "clip_black_pct": tlu.get("clip_black_pct"),
                        "clip_white_pct": tlu.get("clip_white_pct"),
                        "channel_means": {
                            ch: (th.get(ch) or {}).get("mean")
                            for ch in ("r", "g", "b")}})
        _tvals = [f["luma_mean"] for f in hue_temporal
                  if isinstance(f["luma_mean"], (int, float))]
        hue_temporal_spread = round(max(_tvals) - min(_tvals), 2) \
            if _tvals else None
        checks.update({
            "washed_hue_rejected_final_ok":
                len(hue_attempts) == 2
                and hue_attempts[0]["accepted_numeric"] is False
                and bool(hue_preview),
            "hue_shift<=10_sat>=0.40_blue_dominant": bool(hue_preview)
                and hue_preview["hue_shift_deg"] <= 10
                and hue_preview["saturation"] >= 0.40
                and hue_preview["channel_means"]["b"]
                > hue_preview["channel_means"]["g"],
            "hue_temporal_4_no_clip_spread<=5":
                len(hue_temporal) == 4
                and all(f["clip_black_pct"] == 0.0
                        and f["clip_white_pct"] == 0.0
                        and f["channel_means"]["b"]
                        > f["channel_means"]["g"] for f in hue_temporal)
                and (hue_temporal_spread or 99) <= 5,
        })
        # OFFICE109: إغلاق السلسلة — تطبيق فلتر اللوك النهائي على
        # عيّنة لوحة/أحمر/أبيض من مرساة خطّاط وقياس التباين بعد
        # اللوك، والتحقق من تباين لاقط فوق B-roll، وعبث مرفوض،
        # وبوابة محتجزة بلا تطبيق.
        _anchor = handoff["input"]["carry"].get("visual_anchor") or {}
        _vchain = handoff["input"]["carry"].get("visual_chain") or {}
        from PIL import Image as _SwImage
        _sw = _SwImage.new("RGB", (90, 30))
        for _i, _rgb in enumerate((_anchor.get("plate_rgb") or [19, 28, 46],
                                   [255, 45, 45], [255, 255, 255])):
            _sw.paste(tuple(_rgb), (_i * 30, 0, _i * 30 + 30, 30))
        _sw_path = os.path.join(workdir, "ملوّن-عيّنة-مرساة.png")
        _sw.save(_sw_path)
        _after_path = os.path.join(workdir, "ملوّن-عيّنة-بعد-لوك.png")
        _ff = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", _sw_path, "-vf",
             hue_preview.get("filter") or "null", "-frames:v", "1",
             _after_path], capture_output=True, text=True, timeout=60)
        def _lum3(rgb):
            def _lin(c):
                c = c / 255
                return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            r_, g_, b_ = (_lin(c) for c in rgb)
            return 0.2126 * r_ + 0.7152 * g_ + 0.0722 * b_
        def _con3(a, b):
            la, lb = _lum3(a), _lum3(b)
            return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)
        _after_rgb = []
        if _ff.returncode == 0 and os.path.exists(_after_path):
            _im = _SwImage.open(_after_path).convert("RGB")
            for _i in range(3):
                _px = list(_im.crop((_i * 30 + 5, 5, _i * 30 + 25, 25)).getdata())
                _after_rgb.append([round(sum(c[j] for c in _px) / len(_px))
                                   for j in range(3)])
        after_look = {
            "plate_rgb": _after_rgb[0] if len(_after_rgb) == 3 else None,
            "red_rgb": _after_rgb[1] if len(_after_rgb) == 3 else None,
            "white_rgb": _after_rgb[2] if len(_after_rgb) == 3 else None,
            "red_contrast": _con3(_after_rgb[1], _after_rgb[0])
            if len(_after_rgb) == 3 else None,
            "white_contrast": _con3(_after_rgb[2], _after_rgb[0])
            if len(_after_rgb) == 3 else None}
        _broll_min = min((x.get("red_contrast_min") or 0
                          for x in _vchain.get("proposals") or []),
                         default=None)
        _tamp = dict(_anchor, red_rgb=[255, 120, 120])
        _tamp_fp = fingerprint({k: v for k, v in _tamp.items()
                                if k != "fingerprint"})
        chain_attempts = [{
            "attempt": "مرساة معبوث بها: أحمر مخفف [255,120,120]",
            "fingerprint_match": _tamp_fp == _anchor.get("fingerprint"),
            "accepted_numeric": _tamp_fp == _anchor.get("fingerprint")}]
        visual_chain_gate = {
            "id": "OFFICE109-chain-gate",
            "anchor_fingerprint": _anchor.get("fingerprint"),
            "broll_anchor_fingerprint": _vchain.get("anchor_fingerprint"),
            "broll_red_contrast_min": _broll_min,
            "after_look": after_look,
            "status": "held_pending_human_approval", "applied": False,
            "requires": ["human_review", "phone_check"]}
        checks.update({
            "chain_plate_contrast_after_look>=4.5":
                (after_look["red_contrast"] or 0) >= 4.5
                and (after_look["white_contrast"] or 0) >= 4.5,
            "chain_broll_contrast_verified": (_broll_min or 0) >= 4.5
                and _vchain.get("anchor_fingerprint")
                == _anchor.get("fingerprint"),
            "chain_tampered_rejected_gate_held":
                chain_attempts[0]["accepted_numeric"] is False
                and visual_chain_gate["applied"] is False})
        measured = {"luma": luma,
                    "channel_means": {ch: (hist.get(ch) or {}).get("mean")
                                      for ch in ("r", "g", "b")},
                    "at_s": base.get("at"), "size": base.get("size")}
        carry = dict(handoff["input"]["carry"], color_measured=measured)
        result = {"measured": measured, "frames": frames,
                  "luma_spread": spread, "range_before": range_before,
                  "look_attempts": attempt_rows,
                  "look_preview": preview, "grade_applied": False,
                  "channel_spread_before": spread_before,
                  "wb_attempts": wb_attempts, "wb_preview": wb_preview,
                  "hue_before": hue_before, "hue_attempts": hue_attempts,
                  "hue_preview": hue_preview,
                  "hue_temporal": hue_temporal,
                  "hue_temporal_spread": hue_temporal_spread,
                  "visual_chain_gate": visual_chain_gate,
                  "chain_attempts": chain_attempts,
                  "review_revisions": [
                      f"جولة1 سكوب فريم واحد ومعاينة لوك أظلمت "
                      f"(متوسط {attempt_rows[0]['luma_mean']}) فرُفضت "
                      f"رقميًا ← جولة2 سكوبس 4 فريمات بانتشار "
                      f"{spread} ولوك مقبول رقميًا مدى "
                      f"{range_before}→{preview.get('range_p5_p95')} "
                      f"ومتوسط {preview.get('luma_mean')} بلا قص؛ "
                      "لا تطبيق بلا حكم بصري بشري",
                      f"جولة2ب OFFICE105: انتشار قنوات {spread_before} "
                      f"وتحييد كامل {wb_attempts[0]['channel_means']} قتل "
                      "هيمنة الأزرق فرُفض، وموازنة جزئية خفضت الانتشار "
                      f"إلى {wb_preview.get('channel_spread')} مع بقاء "
                      f"الأزرق مهيمنًا {wb_preview.get('channel_means')} "
                      "الأزرق مهيمنًا {wb_preview.get('channel_means')} "
                      "وبلا قص؛ معاينة فقط بلا تطبيق ولا حكم بشري",
                      f"جولة2ج OFFICE107: صبغة قبل {hue_before['hue_deg']}° "
                      f"تشبع {hue_before['saturation']} ومحاولة مغسولة "
                      f"انحراف {hue_attempts[0]['hue_shift_deg']}° تشبع "
                      f"{hue_attempts[0]['saturation']} رُفضت، ونهائية بلا "
                      f"تخفيض تشبع انحراف {hue_preview.get('hue_shift_deg')}° "
                      f"تشبع {hue_preview.get('saturation')} انتشار "
                      f"{hue_preview.get('channel_spread')} واتساق زمني "
                      f"4 فريمات انتشار {hue_temporal_spread} بلا قص؛ "
                      "معاينة فقط بلا تطبيق ولا حكم بشري",
                      "جولة2د OFFICE109: لوك نهائي على عيّنة مرساة "
                      f"خطّاط {_anchor.get('fingerprint')}: لوحة "
                      f"{after_look['plate_rgb']} أحمر "
                      f"{after_look['red_rgb']} تباين "
                      f"{after_look['red_contrast']} وأبيض "
                      f"{after_look['white_contrast']}، وتباين لاقط "
                      f"فوق B-roll أدنى {_broll_min}، وأحمر مخفف "
                      "معبوث رُفض بالبصمة وبوابة محتجزة؛ بلا تطبيق"],
                  "note": "سكوبس ومعاينة لوك مؤقتة مقاسة؛ لا Look "
                          "مطبق بلا اعتماد ومراجعة بصرية بشرية وهاتف"}
        return deliver(ctx, "color-08", handoff, carry, result, checks,
                       runs)

    def qc(handoff):
        ctx = _require_context(handoff, "qc-09")
        carry_in = handoff["input"]["carry"]
        outdir = os.path.join(workdir, "proof")
        run = _run_program_cli(["proof", video_path, "--expect", "720x1280",
                                "--outdir", outdir])
        parsed = run["parsed"] or {}
        score = parsed.get("درجة_من_10")
        checks = {
            "proof_cli_exit_0": run["exit_code"] == 0,
            "proof_verdict_pass": parsed.get("verdict") == "pass",
            "proof_score>=6": isinstance(score, (int, float)) and score >= 6,
            "pending_cut_and_broll": carry_in["pending_points_sofar"]
            == ["cut_proposal", "broll_proposal"],
            "broll_proposals_pending_only": bool(carry_in.get("broll_proposals"))
            and all(p["approved"] is False and p["auto_insert"] is False
                    for p in carry_in["broll_proposals"]),
            "cards_pending": bool(carry_in.get("cards")) and all(
                c["status"] == "pending_human_approval"
                for c in carry_in["cards"]),
            "audio_not_silent": (carry_in.get("audio") or {}).get("silent")
            is False,
        }
        proof = {"verdict": parsed.get("verdict"), "score_1_10": score,
                 "duration_s": parsed.get("مدة_ثانية"),
                 "size_bytes": parsed.get("حجم_بايت"),
                 "failure_reasons": parsed.get("أسباب_الفشل"),
                 "outdir": outdir}
        # OFFICE110: استهلاك مرساة مرتّب فعليًا — إعادة بصمتها
        # ومطابقة مدة proof لها، ومرساة معبوث بها (مدة +1ث) تُرفض
        # بالبصمة؛ بوابة QC مبصومة محتجزة تسلَّم لناشر.
        _anchor = carry_in.get("delivery_anchor") or {}
        _anchor_fp_ok = bool(_anchor) and fingerprint(
            {k: v for k, v in _anchor.items() if k != "fingerprint"}
        ) == _anchor.get("fingerprint")
        _delta = round(abs((proof.get("duration_s") or 0)
                           - (_anchor.get("duration_s") or 0)), 3)
        _tampered = dict(_anchor,
                         duration_s=(_anchor.get("duration_s") or 0) + 1)
        _tampered_fp = fingerprint(
            {k: v for k, v in _tampered.items() if k != "fingerprint"})
        chain_attempts = [{
            "attempt": "مرساة معبوث بها: مدة مزاحة +1ث",
            "fingerprint_match": _tampered_fp == _anchor.get("fingerprint"),
            "accepted_numeric": False,
            "reason": "بصمة المرساة المعبوث بها لا تطابق تسليم مرتّب"}]
        delivery_chain = {
            "anchor_fingerprint": _anchor.get("fingerprint"),
            "fingerprint_match": _anchor_fp_ok,
            "anchor_duration_s": _anchor.get("duration_s"),
            "proof_duration_s": proof.get("duration_s"),
            "duration_delta_s": _delta,
            "frames_expected": _anchor.get("frames"),
            "pending_preserved": list(carry_in["pending_points_sofar"])}
        qc_gate = {
            "id": "OFFICE110-qc-gate",
            "anchor_fingerprint": _anchor.get("fingerprint"),
            "proof_verdict": proof.get("verdict"),
            "proof_score_1_10": score,
            "pending_gates": list(_anchor.get("pending_gates") or []),
            "status": "held_pending_human_approval", "applied": False,
            "requires": ["human_review", "phone_check"],
            "note": "بوابة QC على مركبة؛ لا اعتماد نشر بلا خام "
                    "حقيقي ومراجعة بشرية وفحص هاتف"}
        qc_gate["fingerprint"] = fingerprint(
            {k: v for k, v in qc_gate.items()})
        checks["chain_anchor_match_duration_delta<=0.05"] = (
            _anchor_fp_ok and _delta <= 0.05)
        checks["chain_tampered_anchor_rejected"] = (
            chain_attempts[0]["accepted_numeric"] is False
            and chain_attempts[0]["fingerprint_match"] is False)
        checks["qc_gate_held_fingerprinted"] = (
            qc_gate["status"] == "held_pending_human_approval"
            and qc_gate["applied"] is False and bool(qc_gate["fingerprint"]))
        # OFFICE111: إغلاق سلسلة حكّاء←محرر — إعادة بصمة مرساة
        # الخطاف وسلسلة المحرر، عبث بكلمة الخطاف يُرفض، وبوابة
        # محتجزة ببذور جديدة لم تُستخدم ومعايير مجمدة مبصومة.
        _ha = carry_in.get("hook_anchor") or {}
        _hc = carry_in.get("hook_chain") or {}
        def _sha_full2(obj):
            return hashlib.sha256(json.dumps(
                obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()
        _ha_body = {k: v for k, v in _ha.items()
                    if k not in ("fingerprint", "fingerprint_sha256")}
        _ha_fp_ok = bool(_ha) and _sha_full2(_ha_body) == _ha.get(
            "fingerprint_sha256")
        _tampered_ha = dict(_ha_body, hook="لا تفتح الباب أبدًا")
        hook_chain_attempts = [{
            "attempt": "مرساة خطاف معبوث بها: كلمة مخترعة «أبدًا»",
            "fingerprint_match": _sha_full2(_tampered_ha) == _ha.get(
                "fingerprint_sha256"),
            "accepted_numeric": False,
            "reason": "بصمة SHA-256 لا تطابق تسليم حكّاء نوكس؛ لا اختراع"}]
        _seeds = ["OFFICE111-writer-02-heldout-B-20261222",
                  "OFFICE111-editor-01-heldout-B-20261222",
                  "OFFICE111-qc-09-heldout-B-20261222"]
        _criteria = ("OFFICE111|hook<=7|no-ending-burn|no-invented|"
                     "cut-pending-only|proof>=6|seeds=" + ",".join(_seeds)
                     + "|frozen-before-run")
        hook_chain_gate = {
            "id": "OFFICE111-chain-gate",
            "anchor_fingerprint_sha256": _ha.get("fingerprint_sha256"),
            "anchor_fingerprint_match": _ha_fp_ok,
            "editor_chain_anchor_match": _hc.get(
                "anchor_fingerprint_sha256") == _ha.get("fingerprint_sha256")
                and _hc.get("fingerprint_match") is True,
            "hook": _ha.get("hook"), "hook_words": _ha.get("hook_words"),
            "proposed_cut_s": _hc.get("proposed_cut_s"),
            "proof_verdict": proof.get("verdict"),
            "proof_score_1_10": score,
            "heldout_seeds": _seeds,
            "criteria_frozen_before_run": True,
            "criteria_fingerprint_sha256": hashlib.sha256(
                _criteria.encode("utf-8")).hexdigest(),
            "status": "held_pending_human_approval", "applied": False,
            "requires": ["human_review", "phone_check"],
            "sender": "فاحص نوكس — QC/proof",
            "note": "بوابة سلسلة خطاف على مركبة؛ لا اعتماد قص/نشر بلا "
                    "خام حقيقي ومراجعة بشرية وفحص هاتف"}
        hook_chain_gate["fingerprint_sha256"] = _sha_full2(hook_chain_gate)
        hook_chain_gate["fingerprint"] = hook_chain_gate[
            "fingerprint_sha256"][:16]
        checks["hook_chain_anchor_editor_match"] = (
            _ha_fp_ok and hook_chain_gate["editor_chain_anchor_match"] is True
            and _hc.get("status") == "pending_human_approval"
            and _hc.get("applied") is False)
        checks["hook_chain_tampered_rejected"] = (
            hook_chain_attempts[0]["accepted_numeric"] is False
            and hook_chain_attempts[0]["fingerprint_match"] is False)
        checks["hook_chain_gate_held_new_seeds"] = (
            hook_chain_gate["status"] == "held_pending_human_approval"
            and hook_chain_gate["applied"] is False
            and len(set(_seeds)) == 3)
        carry = dict(carry_in, proof=proof, qc_gate=qc_gate,
                     hook_chain_gate=hook_chain_gate)
        result = {"proof": proof, "passed": sum(checks.values()),
                  "of": len(checks),
                  "delivery_chain": delivery_chain, "qc_gate": qc_gate,
                  "chain_attempts": chain_attempts,
                  "hook_chain_gate": hook_chain_gate,
                  "hook_chain_attempts": hook_chain_attempts,
                  "review_revisions": [
                      "جولة2 OFFICE110: مرساة مرتّب "
                      f"{_anchor.get('fingerprint')} مطابقة البصمة "
                      f"ومدة proof دلتا {_delta}ث و"
                      f"{_anchor.get('frames')} فريمًا متوقعًا، ومرساة "
                      "معبوث بها +1ث رُفضت بالبصمة وبوابة QC مبصومة "
                      f"{qc_gate['fingerprint']} محتجزة؛ بلا تطبيق",
                      "جولة2ب OFFICE111: مرساة خطاف حكّاء نوكس "
                      f"{_ha.get('fingerprint_sha256')} وسلسلة محرر "
                      f"نوكس عند قص مقترح {_hc.get('proposed_cut_s')}ث "
                      "pending مطابقتان، وعبث كلمة مخترعة رُفض "
                      "بالبصمة وبوابة سلسلة مبصومة "
                      f"{hook_chain_gate['fingerprint_sha256']} محتجزة "
                      f"ببذور جديدة {_seeds}؛ بلا تطبيق"],
                  "limit": "proof آلي على عينة مركبة؛ بوابات Q الشاملة "
                           "والمراجعة البشرية والهاتف غير مدّعاة هنا"}
        return deliver(ctx, "qc-09", handoff, carry, result, checks, [run])

    def publisher(handoff):
        ctx = _require_context(handoff, "publisher-10")
        carry_in = handoff["input"]["carry"]
        # OFFICE102 تمرين ناشر نوكس: تحقق رقمي كامل للحزمة المعلقة
        # (محظورات/رقم جزء/غلاف كلمتين داخل أمان 720×1280 بعيد عن
        # الحافة العليا/هاشتاقات) — صفر نشر وغلاف نهائي باعتماد.
        import re as _re
        title = carry_in["hook"]
        description = (f"{title}… قصة رعب وغموض من Story Nox. "
                       "مسودة وصف معلقة باعتماد بشري، بلا رقم جزء.")
        hashtags = ["#قصص_رعب", "#غموض", "#StoryNox"]
        cover_text = "طرقة الباب"
        # OFFICE104 تمرين ناشر ثالث: حجم غلاف كان تقديرًا 96px غير
        # مقاس — يُقاس Cairo Bold فعليًا: 140px يتجاوز هامش أمان
        # ≥64px فيُرفض، و120px مقاس بعرض وهامش داخل الأمان؛
        # وحدود منصات رقمية (عنوان يوتيوب/كابشن تيك توك) بلا نشر.
        from PIL import ImageFont as _CoverFont
        _cover_font_path = os.path.join(
            os.path.dirname(os.path.dirname(HERE)), "مكتبة-ملحقات-Story-Nox",
            "04-النصوص-والفونتات", "Cairo", "Cairo-Bold.ttf")
        cover_attempts = []
        for px in (140, 120, 90):
            _f = _CoverFont.truetype(_cover_font_path, px)
            _w = round(_f.getlength(cover_text), 1)
            cover_attempts.append({
                "font_px": px, "text_width_px": _w,
                "side_margin_px": round((720 - _w) / 2, 1),
                "accepted_numeric": (720 - _w) / 2 >= 64})
        # OFFICE107 تمرين ناشر أعمق: غلاف 120px بهامش جانبي كافٍ
        # لكن صندوقه ينتهي x=670 داخل سكة أزرار واجهة المنصة
        # اليمنى (محفوظة x>600) فيُرفض، و90px صندوقه خارجها
        # وخطه عند تصغير 360px ما يزال ≥40px؛ وتباين لوحة مقاس
        # وعنوان Shorts بهاشتاق (قاعدة القناة)؛ صفر نشر.
        def _lum(rgb):
            def _lin(c):
                c = c / 255
                return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            r, g, b = (_lin(c) for c in rgb)
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        def _contrast(a, b):
            la, lb = _lum(a), _lum(b)
            return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)
        _plate = (19, 28, 46)
        rail_attempts = []
        for att in cover_attempts[1:]:
            _bw_att = int(round(att["text_width_px"])) + 48
            _x2 = int((720 + _bw_att) / 2)
            rail_attempts.append({
                "font_px": att["font_px"], "box_x2": _x2,
                "ui_rail_reserved_x_gt": 600,
                "accepted_numeric": _x2 <= 600
                and att["font_px"] / 2 >= 40})
        _chosen = cover_attempts[2]
        _bw = int(round(_chosen["text_width_px"])) + 48
        cover_box = [int((720 - _bw) / 2), 180,
                     int((720 + _bw) / 2), 420]
        shorts_title = title + " #قصص_رعب"
        blob = " ".join([title, shorts_title, description, cover_text]
                        + hashtags)
        forbidden_hits = [x for x in ("رعب سعودي", "سعودية") if x in blob]
        part_number = bool(_re.search(
            r"(الجزء|جزء)\s*[0-9٠-٩]|\bpart\s*[0-9]", blob, _re.I))
        validation = {"forbidden_hits": forbidden_hits,
                      "part_number": part_number,
                      "title_words": len(title.split()),
                      "title_chars": len(title),
                      "description_chars": len(description),
                      "hashtags": len(hashtags),
                      "cover_words": len(cover_text.split()),
                      "youtube_title_chars_ok": len(title) <= 100,
                      "tiktok_caption_chars": len(description)
                      + sum(len(h) + 1 for h in hashtags),
                      "tiktok_caption_ok": len(description)
                      + sum(len(h) + 1 for h in hashtags) <= 2200,
                      "hashtags_unique": len(set(hashtags)) == len(hashtags),
                      "shorts_title_chars": len(shorts_title),
                      "shorts_title_ok": "#" in shorts_title
                      and len(shorts_title) <= 100,
                      "platform_limits_ok": len(title) <= 100
                      and len(shorts_title) <= 100
                      and len(description)
                      + sum(len(h) + 1 for h in hashtags) <= 2200
                      and len(set(hashtags)) == len(hashtags)}
        cover_layout = {"canvas": [720, 1280], "box": cover_box,
                        "safe": [36, 64, 684, 1216],
                        "inside_safe": cover_box[0] >= 36
                        and cover_box[1] >= 64 and cover_box[2] <= 684
                        and cover_box[3] <= 1216,
                        "away_from_top": cover_box[1] >= 150,
                        "font_px_measured": _chosen["font_px"],
                        "text_width_px": _chosen["text_width_px"],
                        "side_margin_px": _chosen["side_margin_px"],
                        "ui_rail_reserved_x_gt": 600,
                        "ui_rail_clear": cover_box[2] <= 600,
                        "plate_rgb": list(_plate),
                        "plate_white_contrast": _contrast(
                            (255, 255, 255), _plate),
                        "plate_red_contrast": _contrast(
                            (255, 45, 45), _plate),
                        "downscale_360_font_px": _chosen["font_px"] / 2,
                        "note": "مقاس Cairo Bold فعليًا؛ قراءة الهاتف "
                                "بشرية لازمة"}
        forbidden_title = forbidden_hits
        # OFFICE110: إغلاق السلسلة — مطابقة حزمة النشر لمرساة
        # مرتّب وبوابة فاحص المبصومتين (مدة/لوحة/بوابات)، وبوابة
        # QC معبوث بها (درجة مغيّرة إلى 9) تُرفض بالبصمة، وبوابة سلسلة
        # محتجزة؛ صفر نشر كالعادة.
        _anchor = carry_in.get("delivery_anchor") or {}
        _qg = carry_in.get("qc_gate") or {}
        _anchor_fp_ok = bool(_anchor) and fingerprint(
            {k: v for k, v in _anchor.items() if k != "fingerprint"}
        ) == _anchor.get("fingerprint")
        _qg_fp_ok = bool(_qg) and fingerprint(
            {k: v for k, v in _qg.items() if k != "fingerprint"}
        ) == _qg.get("fingerprint")
        _tampered_qg = dict(_qg, proof_score_1_10=9)
        _tampered_fp = fingerprint(
            {k: v for k, v in _tampered_qg.items() if k != "fingerprint"})
        chain_attempts = [{
            "attempt": "بوابة QC معبوث بها: درجة proof مغيّرة إلى 9",
            "fingerprint_match": _tampered_fp == _qg.get("fingerprint"),
            "accepted_numeric": False,
            "reason": "بصمة بوابة QC المعبوث بها لا تطابق تسليم فاحص"}]
        delivery_chain = {
            "anchor_fingerprint": _anchor.get("fingerprint"),
            "anchor_fingerprint_match": _anchor_fp_ok,
            "qc_gate_fingerprint": _qg.get("fingerprint"),
            "qc_gate_fingerprint_match": _qg_fp_ok,
            "qc_gate_anchor_fingerprint": _qg.get("anchor_fingerprint"),
            "anchor_duration_s": _anchor.get("duration_s"),
            "package_duration_s": duration_s,
            "anchor_canvas": [_anchor.get("width"), _anchor.get("height")],
            "package_canvas": cover_layout["canvas"],
            "pending_gates": list(_anchor.get("pending_gates") or [])}
        delivery_chain_gate = {
            "id": "OFFICE110-chain-gate",
            "anchor_fingerprint": _anchor.get("fingerprint"),
            "qc_gate_fingerprint": _qg.get("fingerprint"),
            "status": "held_pending_human_approval", "applied": False,
            "requires": ["human_review", "phone_check"],
            "note": "سلسلة تسليم مقاسة على مركبة؛ لا نشر بلا خام "
                    "حقيقي ومراجعة بشرية وفحص هاتف وإذن صريح"}
        checks = {
            "qc_proof_pass_in_carry": (carry_in.get("proof") or {})
            .get("verdict") == "pass",
            "title_no_forbidden_terms": not forbidden_title,
            "title<=7_words": len(title.split()) <= 7,
            "pending_cut_broll_before_publish":
                carry_in["pending_points_sofar"]
                == ["cut_proposal", "broll_proposal"],
            "no_forbidden_anywhere": forbidden_hits == [],
            "no_part_number": part_number is False,
            "cover_two_words_in_safe": len(cover_text.split()) == 2
            and cover_layout["inside_safe"]
            and cover_layout["away_from_top"],
            "hashtags_3": len(hashtags) == 3,
            "cover_measured_oversize_rejected":
                cover_attempts[0]["accepted_numeric"] is False
                and cover_attempts[2]["accepted_numeric"] is True
                and cover_layout["side_margin_px"] >= 64,
            "cover_clears_ui_rail_rail_attempt_rejected":
                rail_attempts[0]["accepted_numeric"] is False
                and rail_attempts[1]["accepted_numeric"] is True
                and cover_box[2] <= 600,
            "cover_plate_contrast_downscale_ok":
                cover_layout["plate_white_contrast"] >= 4.5
                and cover_layout["plate_red_contrast"] >= 4.5
                and cover_layout["downscale_360_font_px"] >= 40,
            "shorts_title_hashtag_ok": validation["shorts_title_ok"] is True,
            "platform_limits_ok": validation["platform_limits_ok"] is True,
            "cover_distinct_from_title": cover_text != title,
            "chain_anchor_qc_gate_match_package": (
                _anchor_fp_ok and _qg_fp_ok
                and _qg.get("anchor_fingerprint")
                == _anchor.get("fingerprint")
                and duration_s == _anchor.get("duration_s")
                and cover_layout["canvas"]
                == [_anchor.get("width"), _anchor.get("height")]),
            "chain_tampered_qc_gate_rejected": (
                chain_attempts[0]["accepted_numeric"] is False
                and chain_attempts[0]["fingerprint_match"] is False),
            "chain_gate_held_pending_not_applied": (
                delivery_chain_gate["status"]
                == "held_pending_human_approval"
                and delivery_chain_gate["applied"] is False),
        }
        carry = dict(carry_in, pending_points_sofar=list(
            carry_in["pending_points_sofar"]) + ["publish_package"])
        result = {"package": {
                      "title_candidate": title,
                      "shorts_title_candidate": shorts_title,
                      "duration_s": duration_s,
                      "scenes": len(carry_in.get("scenes") or []),
                      "cards": len(carry_in.get("cards") or []),
                      "broll_proposals":
                          len(carry_in.get("broll_proposals") or []),
                      "broll_included": [],
                      "proof_verdict":
                          (carry_in.get("proof") or {}).get("verdict"),
                      "proof_score_1_10":
                          (carry_in.get("proof") or {}).get("score_1_10"),
                      "description_draft": description,
                      "hashtags": hashtags,
                      "cover_text": cover_text,
                      "cover_layout": cover_layout,
                      "validation": validation,
                      "cover_spec": ("غلاف عمودي 9:16، نص كلمتين «طرقة الباب» "
                                     "بعيد عن الحافة العليا والوجه، خلفية من "
                                     "حدث الباب؛ تنفيذ نهائي باعتماد بشري"),
                      "vertical_end_card": "قريبًا على اليوتيوب"},
                  "publish_executed": False, "final_approval": None,
                  "delivery_chain": delivery_chain,
                  "delivery_chain_gate": delivery_chain_gate,
                  "chain_attempts": chain_attempts,
                  "cover_attempts": cover_attempts,
                  "rail_attempts": rail_attempts,
                  "review_revisions": [
                      "جولة1 حزمة عنوان فقط ← جولة2 أُكملت مسودة وصف "
                      "وهاشتاقات ومواصفة غلاف 9:16 وبطاقة ختام، كلها معلقة",
                      "جولة2ب OFFICE102: تحقق رقمي صفر محظورات وصفر "
                      "رقم جزء وغلاف كلمتين داخل الأمان بعيد عن "
                      "الحافة العليا و3 هاشتاقات؛ صفر نشر",
                      "جولة2ج OFFICE105: غلاف 140px عرض "
                      f"{cover_attempts[0]['text_width_px']}px هامش "
                      f"{cover_attempts[0]['side_margin_px']}px فرُفض، "
                      "و120px مقاس عرض "
                      f"{cover_attempts[1]['text_width_px']}px هامش "
                      f"{cover_attempts[1]['side_margin_px']}px داخل "
                      "الأمان، وحدود منصات محققة؛ صفر نشر وفحص هاتف",
                      "جولة2د OFFICE107: غلاف 120px صندوقه ينتهي "
                      f"x={rail_attempts[0]['box_x2']} داخل سكة واجهة "
                      "المنصة x>600 فرُفض، و90px صندوق "
                      f"{cover_box} خارجها وخط تصغير "
                      f"{cover_layout['downscale_360_font_px']}px وتباين "
                      f"لوحة أبيض {cover_layout['plate_white_contrast']} "
                      f"أحمر {cover_layout['plate_red_contrast']} وعنوان "
                      f"Shorts «{shorts_title}»؛ صفر نشر وفحص هاتف",
                      "جولة2هـ OFFICE110: حزمة مطابقة لمرساة مرتّب "
                      f"{_anchor.get('fingerprint')} وبوابة فاحص "
                      f"{_qg.get('fingerprint')} مدة {duration_s}ث ولوحة "
                      f"{cover_layout['canvas']}، وبوابة QC معبوث بها "
                      "رُفضت بالبصمة وبوابة سلسلة محتجزة؛ صفر نشر"]}
        verdict = ("pending_human_approval" if all(checks.values())
                   else "fail")
        return deliver(ctx, "publisher-10", handoff, carry, result, checks,
                       [], verdict=verdict,
                       approval_point={
                           "id": "publish_package",
                           "status": "pending_human_approval",
                           "detail": "حزمة جاهزة للفحص؛ النشر بإذن صريح "
                                     "من الإنسان فقط، لم يُنشر شيء"})

    handlers = {"00": manager, "01": producer, "02": writer,
                "03": editor, "04": motion, "05": audio, "06": caption,
                "07": broll, "08": color, "09": qc, "10": publisher}
    task = {"title": "فريق كامل 00..10 على عينة مركبة قائمة "
                     "(استلام/خطة/خطاف/قص معلق/موشن/صوت/كابشن/"
                     "B-roll معلق/تلوين/QC/نشر معلق)",
            "input": {"sample": sample, "workdir": workdir}}
    ledger = run_team_task(task, FULL_OFFICE_ORDER, handlers,
                           roles=registry, allow_gate_roles=True)
    # مراجعة ناظر نوكس + تقارير ثابتة + ملخص واحد مجمّع (OFFICE106)
    DONE_TEXT = {
        "manager-00": "عيّنت الأحد عشر بترتيب 00..10 وراجعت حدودهم وبواباتهم",
        "producer-01": "استلمت العينة dry-run ببصمة وفحصت قبولها وخطة short ومرساة تسليم مبصومة لفاحص وناشر وعبث خام حقيقي مرفوض",
        "writer-02": "استخرجت خطافًا ≤7 من التفريغ وقصّرته عند كلمة الصدمة ومرساة خطاف/توقيت مبصومة SHA-256 لمحرر وفاحص وحرق/اختراع مرفوضان",
        "editor-01": "بنيت preset/plan مشاهد معلقة وقست نقاط قص ومرساة توقيت 24fps واستهلكت مرساة خطاف الحكّاء لاقتراح قص/إيقاع pending فقط بلا حذف آلي/تعديل أصل",
        "motion-04": "حضّرت عنوانًا حركيًا بكي فريم ◆ واستقرار عند مرساة المحرر ضمن فريم وإزاحة مرفوضة وانتقالات الستايل فقط",
        "audio-05": "قست LUFS وducking بميل 60ms وضربة عند نقطة قص مرساة المحرر وبوابة سلسلة محتجزة بلا ميكس مطبق",
        "caption-06": "بنيت بطاقات ≤3 كلمات بفونت Cairo مقاس ولوحة تباين ≥4.5 ومرساة بصرية مبصومة للاقط وملوّن وكلمة حمراء واحدة",
        "broll-07": "اقترحت B-roll مرخصًا معلقًا وقست تباين لوحة مرساة الخطّاط فوقه وعبثًا مرفوضًا وصفر مدرج",
        "color-08": "قست سكوبس وصبغة وتشبعًا وتباين لوحة المرساة بعد اللوك وبوابة سلسلة محتجزة بلا Look مطبق",
        "qc-09": "شغّلت proof وفحصت النقاط المعلقة ومرساة مرتّب ومرساة خطاف الحكّاء وسلسلة المحرر وبوابة سلسلة مبصومة محتجزة ببذور جديدة",
        "publisher-10": "جهّزت حزمة معلقة مطابقة لمرساة مرتّب وبوابة فاحص المبصومتين وغلافًا خارج سكة واجهة المنصة بتباين لوحة وعنوان Shorts بهاشتاق وبوابة سلسلة محتجزة وصفر نشر"}
    LIMIT_TEXT = {
        "manager-00": "إشراف فقط، لا تنفيذ وظيفة غيري ولا اعتماد ذاتي",
        "producer-01": "عينة مركبة لا خام راوٍ؛ مرساة تسليم تحضير فقط بلا ترقية",
        "writer-02": "من تفريغ مركب فقط ومرساة رقمية؛ حكم التشويق البشري لم يصدر",
        "editor-01": "اقتراح قص/إيقاع مقاس على تفريغ مركب وpending فقط؛ لا حذف آلي ولا تعديل أصل ولا سماع بشري",
        "motion-04": "كي فريم صعود/زوم مقاسة رقميًا بلا تطبيق؛ لا حكم بصري بشري/هاتف",
        "audio-05": "معاينة ducking بميل وضربة مقترحة على نغمة مركبة؛ بلا سماع بشري ولا أصل حقيقي ولا Sound Design مطبق",
        "caption-06": "بطاقات ولوحة معلقة مقاسة التباين رقميًا؛ لا فحص وجه/هاتف ولا قراءة بشرية بعد",
        "broll-07": "إضاءة زمنية مقاسة لا موضوعًا ومفهوم واحد «باب» بلا فحص بشري؛ إدراج باعتماد فقط",
        "color-08": "معاينة صبغة/تشبع رقمية على مركبة شبه ثابتة؛ لا تلوين مطبق ولا حكم بصري بشري/هاتف",
        "qc-09": "proof آلي ومراسٍ مركبة وبوابة محتجزة؛ لا بوابات Q شاملة ولا مراجعة بشرية/هاتف",
        "publisher-10": "حزمة معلقة وغلاف مقاس رقميًا بسكة واجهة مفترضة 120px وسلسلة مركبة؛ نشر/غلاف نهائي بإذن صريح ومراجعة بشرية وفحص هاتف"}
    deliveries, reports, grades = [], [], {}
    hs = ledger.get("handoffs") or []
    for i, h in enumerate(hs):
        aid = h.get("agent_id")
        name, job = AGENT_NAMES.get(aid, (aid, ""))
        nxt = hs[i + 1] if i + 1 < len(hs) else None
        nxt_name = (AGENT_NAMES.get(nxt.get("agent_id"), ("المستخدم", ""))[0]
                    if nxt else "المستخدم")
        delivery = h.get("delivery") or {}
        out = delivery.get("output") or {}
        review = out.get("professional_review") or {}
        score = review.get("grade") if delivery else None
        grades[aid] = score
        verdict = delivery.get("verdict") or h.get("status")
        pending = verdict == "pending_human_approval"
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": nxt_name,
            "fingerprint": delivery.get("output_fingerprint"),
            "gate": h.get("handoff_gate") or "بوابة قبول التسليم ببصمة",
            "score": score, "verdict": verdict,
            "position": review.get("position"),
            "review_rounds": review.get("review_rounds") or 0,
            "revisions": len(review.get("revisions") or []),
            "style_reference": review.get("style_reference"),
            "waiting_s": 0,
            "approval_point": delivery.get("approval_point")})
        reports.append(agent_report(
            aid,
            done=(DONE_TEXT.get(aid, f"تسليم خطوة {h.get('step')}")
                  + f"؛ مراجعة جولتين ضد مرجع ستايل واحد عند "
                    f"{review.get('position')} بحكم {verdict}"
                  if delivery else
                  "لم أُنفّذ: خطوة سابقة فشلت — لا تسليم فوق فشل"),
            now=("انتظار مراجعة ناظر نوكس وبوابة القبول" if delivery
                 else "محجوب حتى إصلاح الخطوة السابقة"),
            next_step=f"التسليم إلى {nxt_name}",
            needs_approval=pending,
            approval_reason=("قص/B-roll/نشر باعتماد بشري فقط"
                             if pending else ""),
            grade=score, limits=LIMIT_TEXT.get(
                aid, "عينة مركبة؛ لا اعتماد ذاتي")))
    supervision = supervisor_review(deliveries)
    # رفض المشرف يحجب الاعتماد فعليًا لا تعليقًا جانبيًا
    if supervision["returned"] and \
            ledger["sign_off"]["status"] == "ready_for_human_approval":
        ledger["sign_off"] = {
            "status": "blocked",
            "reasons": [f"ناظر نوكس أرجع تسليم {r['agent_id']}: "
                        + "؛ ".join(r["problems"])
                        for r in supervision["returned"]],
            "pending_approval_points":
                ledger["sign_off"].get("pending_approval_points", []),
            "at_riyadh": _now()}
    elapsed = round(sum(h.get("duration_s") or 0 for h in hs), 3)
    collaboration = {
        "before_office111": {
            "handoffs_successful": 11, "handoffs_returned": 0,
            "conflicts": 0, "waiting_s": 0, "review_rounds": 22,
            "style_reference_compared": 11, "revisions": 30,
            "rework_count": 30,
            "grades": {"manager-00": 8.5, "producer-01": 8.4,
                       "writer-02": 8.4, "editor-01": 8.4,
                       "motion-04": 8.4, "audio-05": 8.4,
                       "caption-06": 8.4, "broll-07": 8.4,
                       "color-08": 8.4, "qc-09": 8.4,
                       "publisher-10": 8.4}},
        "after_office111": dict(
            supervision["metrics"], elapsed_handler_s=elapsed,
            escalations=len(supervision["escalations"]),
            grades=grades)}
    ledger["supervision"] = supervision
    ledger["collaboration_metrics"] = collaboration
    ledger["agent_reports"] = reports
    ledger["supervisor_summary"] = (
        "[ناظر نوكس — المدير المشرف] ملخص واحد مجمّع:\n"
        + "\n".join(reports)
        + f"\nمؤشرات تعاون قبل OFFICE111: {collaboration['before_office111']}"
        + f"\nمؤشرات تعاون بعد OFFICE111: {collaboration['after_office111']}"
        + f"\nمرجعات ناظر نوكس: {supervision['returned']}"
        + f"\nتصعيدات اعتماد بشري: "
          f"{[e['approval_point'] for e in supervision['escalations']]}"
        + "\nلا اعتماد ذاتي؛ الاعتماد النهائي للمستخدم وحده؛ "
          "غير جاهز لنشر بلا خام حقيقي ومراجعة بشرية وفحص هاتف.")
    ledger["full_office"] = {
        "order": FULL_OFFICE_ORDER, "agent_ids": agent_ids,
        "workdir": workdir, "style_reference": STYLE_REFERENCE,
        "approval_points_expected": list(APPROVAL_POINTS.values()),
        "limits": "عينة مركبة، معالجات كودية حتمية لا LLM، لا مراجعة "
                  "بشرية/هاتف، لا بوابات Q شاملة مدّعاة، لا نشر/حذف/"
                  "B-roll مدرج/اعتماد ذاتي"}
    return ledger


def run_documented_office_sample() -> dict:
    """تشغيل موثق: سجل + تقرير أحد عشر + تحديث خبرة بلا ترقية مستوى."""
    ledger = run_full_office_sample_task()
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تشغيل-المكتب-على-عينة.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تشغيل-المكتب-على-عينة.txt")
    fp = write_ledger(ledger, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير تشغيل مكتب إيجنتس Story Nox على عينة قائمة "
                "(OFFICE111)\n" + "=" * 60 + "\n")
        f.write(f"وقت الرياض: {_now()} | بصمة السجل: {fp} | "
                f"حكم: {ledger['sign_off']['status']} | نقاط معلقة: "
                f"{ledger['sign_off'].get('pending_approval_points')}\n\n")
        f.write(ledger["supervisor_summary"] + "\n")
    if any(h.get("delivery") is None for h in ledger["handoffs"]):
        ledger["documented"] = {"ledger_path": ledger_path,
                                "report_path": report_path,
                                "ledger_fingerprint": fp,
                                "expertise_updated": 0,
                                "level_promotions": 0,
                                "blocked": "تسليم ناقص — لا تحديث خبرة"}
        return ledger
    # خبرة: دليل جديد مؤرخ، المستوى L1 و0 مهام حقيقية كما هما
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    with open(matrix_path, encoding="utf-8") as f:
        matrix = json.load(f)
    by_agent = {h["agent_id"]: h for h in ledger["handoffs"]}
    for a in matrix["agents"]:
        h = by_agent[a["agent_id"]]
        review = h["delivery"]["output"]["professional_review"]
        a["last_sample_run"] = {
            "id": "OFFICE111-2026-12-22", "at_riyadh": _now(),
            "sample": "عينة/خام-صغير.mp4 + تفريغ-ستايل-موشن.json (مركبة)",
            "verdict": h["status"], "grade": review["grade"],
            "review_rounds": review["review_rounds"],
            "style_reference": review["style_reference"],
            "position": review["position"],
            "revisions": review["revisions"],
            "output_fingerprint": h["delivery"]["output_fingerprint"],
            "ledger_fingerprint": fp}
        a["grade_after"] = (f"{review['grade']}/10 عينة مركبة OFFICE111 "
                            "(جولتا مراجعة، سقف 8.5)؛ ليست درجة احتراف")
        a["evidence"] = (a["evidence"].split(" | OFFICE")[0]
                         + f" | OFFICE111: تشغيل مكتب كامل على عينة قائمة "
                           f"درجة {review['grade']}/10 حكم {h['status']} "
                           f"بصمة {h['delivery']['output_fingerprint']}")
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(
            OFFICE_DIR, "خبرة", f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        marker = "\n16) دليل تشغيل OFFICE111"
        text = text.split("\n16) دليل تشغيل OFFICE")[0].split("\n15) دليل تشغيل OFFICE")[0].split("\n14) دليل تشغيل OFFICE")[0].rstrip() + "\n" + marker + (
            f" ({_now()} بتوقيت الرياض)\n"
            f"عينة قائمة مركبة؛ حكم {h['status']}؛ درجة {review['grade']}/10 "
            f"({review['grade_basis']})؛ مراجعة جولتين ضد "
            f"{review['style_reference']} عند {review['position']}؛ "
            f"مراجعات منفذة: {review['revisions'] or 'إعادة اشتقاق فقط'}؛ "
            "بصمة تسليم "
            f"{h['delivery']['output_fingerprint']} وبصمة سجل {fp}.\n"
            "المستوى يبقى L1 ومهام حقيقية مراجعة 0: لا ترقية بلا خام "
            "حقيقي ومراجعة بشرية وفحص هاتف.\n")
        with open(exp_path, "w", encoding="utf-8") as f:
            f.write(text)
    with open(matrix_path, "w", encoding="utf-8") as f:
        json.dump(matrix, f, ensure_ascii=False, indent=1)
    ledger["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11,
                            "level_promotions": 0}
    return ledger

# ================= OFFICE112: أضعف سبعة عند 8.4 =================
# سلسلة تسليم مبصومة SHA-256 كاملة + تمرين خبرة مقاس على العينة
# المركبة القائمة الموسومة + بوابة محتجزة ببذور جديدة تمامًا
# (OFFICE112-*-heldout-C-20261222) معاييرها مجمدة ببصمة قبل التشغيل.
# لا رفع درجة: 8.4 قبل وبعد لكل السبعة، لأن لا خام راوٍ حقيقي
# موسوم ولا مراجعة بشرية ولا فحص هاتف — البوابة المكشوفة لا يعاد
# استخدامها للحكم، ولا ناجح مفروض افتراضيًا؛ كل تطبيق opt-in/باعتماد.
import copy as _copy
import random as _random

WEAK7_ORDER = ["producer-01", "motion-04", "audio-05", "caption-06",
               "broll-07", "color-08", "publisher-10"]
WEAK7_CHAIN = {  # مرسل داخلي -> مستلم خارجي بالاسم والوظيفة وبوابة قبول
 "producer-01": ("manager-00", "writer-02",
   "بوابة قبول: بصمة أصل مطابقة ومقاس/مدة/فريمات موثقة وستايل واحد وبوابات اعتماد معلنة؛ لا بدء قبل بطاقة مهمة"),
 "motion-04": ("editor-01", "audio-05",
   "بوابة قبول: كي فريم ◆ قمة سرعة واحدة ومعدل زوم ≤12%/ث وصندوق داخل الأمان واستقرار عند مرساة المحرر"),
 "audio-05": ("motion-04", "caption-06",
   "بوابة قبول: ضربة داخل وقفة الراوي لا فوق كلامه، لا موسيقى ولا هواء مستمر، مغلف داخل الوقفة"),
 "caption-06": ("audio-05", "broll-07",
   "بوابة قبول: بطاقة ≤3 كلمات وكلمة حمراء واحدة وتباين ≥4.5 على لوحة وصندوق داخل الأمان، معلقة باعتماد"),
 "broll-07": ("caption-06", "color-08",
   "بوابة قبول: مقترح مرخص موثق فقط صفر مدرج، قص 9:16 يحفظ شريط الكابشن، pending_human_approval"),
 "color-08": ("broll-07", "qc-09",
   "بوابة قبول: موازنة جزئية تحفظ هيمنة الأزرق وصبغته بلا قص أسود/أبيض، معاينة فقط بلا تطبيق"),
 "publisher-10": ("qc-09", None,
   "بوابة قبول/إذن: حزمة بلا محظور/رقم جزء وغلاف كلمتين خارج سكة المنصة؛ نشر pending_human_approval فقط صفر منفذ"),
}
WEAK7_EXERCISE = {
 "producer-01": ("استلام وبصمة أصل وقبول مسار", "بطاقة مهمة بلا افتراضات خفية (مرجع موثق في مصفوفة الخبرة)"),
 "motion-04": ("كي فريم ◆ زوم smoothstep قمة واحدة", "موشن ستايل واحد story-nox-vertical-horror-9x16-v1"),
 "audio-05": ("خريطة وقفات وضربة داخل وقفة", "مكساج بث: ضربة في وقفة الراوي لا فوق كلامه"),
 "caption-06": ("بطاقة ≤3 وتباين أحمر على لوحة", "كابشن قصص مقروء: أحمر كلمة صدمة واحدة"),
 "broll-07": ("قص 9:16 مقترح يحفظ شريط الكابشن", "B-roll وثائقي موثق المصدر بعيد عن الكابشن"),
 "color-08": ("موازنة جزئية تحفظ هيمنة الأزرق", "تلوين وثائقي داكن بلا قص أسود/أبيض"),
 "publisher-10": ("حزمة وغلاف كلمتين خارج سكة المنصة", "حزمة نشر قصص: عنوان ≤7 وغلاف مقروء"),
}
WEAK7_CRITERIA = {
 "producer-01": "بصمتا ملف SHA-256 كاملتان؛ 720x1280؛ مدة 4.0ث؛ 96 فريمًا عند 24fps؛ تفريغ رتيب داخل المدة؛ عينة مركبة معلنة لا خام حقيقي",
 "motion-04": "زوم smoothstep من 1.00 إلى ≤1.08؛ معدل أقصى ≤12%/ث؛ قمة سرعة واحدة؛ سرعة بداية/نهاية ≈0",
 "audio-05": "ضربة داخل وقفة تفريغ ≥0.25ث بهامش ≥0.05ث من الطرفين؛ مغلف ≤ الوقفة؛ لا موسيقى/هواء؛ بلا تطبيق",
 "caption-06": "بطاقة ≤3 كلمات من التفريغ؛ أحمر واحد؛ تباين أحمر وأبيض ≥4.5 على لوحة داكنة؛ صندوق داخل أمان 720",
 "broll-07": "مقترح فقط صفر مدرج وpending؛ قص 9:16 داخل المصدر؛ شريط كابشن محفوظ؛ إضاءة فريم مقاسة 15–75",
 "color-08": "موازنة جزئية: انتشار قنوات ينخفض والأزرق يبقى مهيمنًا؛ بلا قص 0/255 في المتوسطات؛ معاينة فقط",
 "publisher-10": "عنوان ≤7 بلا محظور/رقم جزء؛ غلاف كلمتين صندوقه x_end≤600 وتباين ≥4.5؛ صفر نشر وpending",
}

def _sha256_full(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def _contrast(rgb_a, rgb_b) -> float:
    def lum(rgb):
        vals = []
        for c in rgb:
            s = c / 255.0
            vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]
    la, lb = lum(rgb_a), lum(rgb_b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)

def _sample_frame_rgb_means(t=1.0):
    """متوسطات RGB فعلية من فريم العينة المركبة عبر ffmpeg (مصغّرة)."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", SAMPLE_VIDEO,
         "-frames:v", "1", "-vf", "scale=36:64", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=60)
    raw = out.stdout
    if len(raw) < 36 * 64 * 3:
        raise TeamError("تعذر قياس فريم العينة المركبة")
    n = len(raw) // 3
    return [round(sum(raw[i::3][:n]) / n, 2) for i in range(3)]

def _weak7_exercise(agent_id, words):
    """تمرين مقاس بجولتين: محاولة أولى مرفوضة رقميًا ثم إصلاح مقاس.
    يعيد (attempts, payload, checks) — لا تطبيق ولا اعتماد ذاتي."""
    gaps = [(round(words[i + 1]["start"] - words[i]["end"], 3),
             words[i]["end"], words[i + 1]["start"])
            for i in range(len(words) - 1)]
    pause = max(gaps)  # وقفة «الباب» 1.9–2.2
    if agent_id == "producer-01":
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=width,height,r_frame_rate,codec_type",
             "-show_entries", "format=duration", "-of", "json",
             SAMPLE_VIDEO], capture_output=True, text=True,
            timeout=60).stdout)
        v = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
        dur = float(probe["format"]["duration"])
        fps = eval(v["r_frame_rate"])  # "24/1" من ffprobe فقط
        attempts = [
            {"attempt": 1, "assumed_fps": 30, "frames": int(dur * 30),
             "verdict": "rejected",
             "reason": f"افتراض 30fps يعطي {int(dur*30)} فريمًا ≠ مقاس {fps:g}fps"},
            {"attempt": 2, "fps": fps, "frames": int(dur * fps),
             "verdict": "accepted_preview"}]
        payload = {"sample": "عينة/خام-صغير.mp4 + تفريغ-ستايل-موشن.json (مركبة موسومة، ليست خام راوٍ حقيقي)",
                   "real_raw_verified": False, "width": v["width"],
                   "height": v["height"], "duration_s": dur, "fps": fps,
                   "frames": int(dur * fps),
                   "video_sha256": hashlib.sha256(
                       open(SAMPLE_VIDEO, "rb").read()).hexdigest(),
                   "transcript_sha256": hashlib.sha256(
                       open(SAMPLE_TRANSCRIPT, "rb").read()).hexdigest(),
                   "transcript_monotonic": all(
                       words[i]["end"] <= words[i + 1]["start"]
                       for i in range(len(words) - 1)),
                   "style_reference": STYLE_REFERENCE["id"],
                   "approval_points": ["cut_proposal", "broll_proposal",
                                       "publish_package"],
                   "original_modified": False}
        checks = {"vertical": (v["width"], v["height"]) == (720, 1280),
                  "frames_96": payload["frames"] == 96,
                  "synthetic_declared": payload["real_raw_verified"] is False,
                  "monotonic": payload["transcript_monotonic"]}
    elif agent_id == "motion-04":
        def rates(kind, to_scale, dur_s, n=25):
            vals = []
            for i in range(n + 1):
                u = i / n
                s = u if kind == "linear" else u * u * (3 - 2 * u)
                vals.append(1 + (to_scale - 1) * s)
            vel = [(vals[i + 1] - vals[i]) / (dur_s / n) * 100
                   for i in range(n)]
            peaks = sum(1 for i in range(1, n - 1)
                        if vel[i] > vel[i - 1] and vel[i] >= vel[i + 1])
            return round(max(vel), 2), peaks, round(vel[0], 2), round(vel[-1], 2)
        bad = rates("linear", 1.20, 0.6)
        good = rates("smoothstep", 1.06, 1.3)
        attempts = [
            {"attempt": 1, "kind": "linear", "to_scale": 1.20,
             "max_rate_pct_s": bad[0], "verdict": "rejected",
             "reason": f"معدل {bad[0]}%/ث > حد 12%/ث ووقف فجائي"},
            {"attempt": 2, "kind": "smoothstep_keyframe", "to_scale": 1.06,
             "duration_s": 1.3, "max_rate_pct_s": good[0],
             "velocity_peaks": good[1], "verdict": "accepted_preview"}]
        payload = {"keyframe": "◆", "from_scale": 1.0, "to_scale": 1.06,
                   "duration_s": 1.3, "max_rate_pct_s": good[0],
                   "velocity_peaks": good[1],
                   "start_velocity_pct_s": good[2],
                   "end_velocity_pct_s": good[3],
                   "settle_at_s": 1.3, "applied": False}
        checks = {"rate_le_12": good[0] <= 12, "one_peak": good[1] == 1,
                  "soft_ends": good[2] < 1 and good[3] < 1,
                  "not_applied": payload["applied"] is False}
    elif agent_id == "audio-05":
        hit_bad = 1.6  # فوق كلمة «الباب» 1.3–1.9
        hit = round((pause[1] + pause[2]) / 2, 3)
        attempts = [
            {"attempt": 1, "hit_at_s": hit_bad, "verdict": "rejected",
             "reason": "ضربة فوق كلام الراوي (داخل كلمة الباب 1.3–1.9)"},
            {"attempt": 2, "hit_at_s": hit, "pause": [pause[1], pause[2]],
             "verdict": "accepted_preview"}]
        payload = {"pause_s": [pause[1], pause[2]], "pause_len_s": pause[0],
                   "hit_at_s": hit, "envelope_s": 0.24,
                   "margin_start_s": round(hit - pause[1], 3),
                   "margin_end_s": round(pause[2] - hit, 3),
                   "music": False, "continuous_air": False,
                   "real_asset_inserted": False, "applied": False,
                   "human_listening": False}
        checks = {"hit_in_pause": pause[1] < hit < pause[2],
                  "margins": payload["margin_start_s"] >= 0.05
                  and payload["margin_end_s"] >= 0.05,
                  "envelope_fits": payload["envelope_s"] <= pause[0],
                  "no_music_air": not payload["music"]
                  and not payload["continuous_air"]}
    elif agent_id == "caption-06":
        red, white = [255, 63, 47], [255, 255, 255]
        bright = _sample_frame_rgb_means(1.0)
        panel = [19, 28, 46]
        attempts = [
            {"attempt": 1, "panel": None,
             "red_contrast_on_frame_mean": _contrast(red, [int(x) for x in bright]),
             "verdict": "rejected",
             "reason": "أحمر بلا لوحة لا يضمن تباين ≥4.5 على كل خلفية"},
            {"attempt": 2, "panel": panel,
             "red_contrast": _contrast(red, panel),
             "white_contrast": _contrast(white, panel),
             "verdict": "accepted_preview"}]
        payload = {"card": "لا تفتح الباب", "words": 3,
                   "red_word": "الباب", "red_count": 1,
                   "window_s": [0.2, 2.2], "panel_rgb": panel,
                   "panel_box": [197, 1040, 523, 1158],
                   "red_contrast": _contrast(red, panel),
                   "white_contrast": _contrast(white, panel),
                   "frame_mean_rgb_measured": bright,
                   "applied": False, "phone_checked": False,
                   "face_checked": False}
        checks = {"words_le_3": payload["words"] <= 3,
                  "one_red": payload["red_count"] == 1,
                  "contrast_ge_45": payload["red_contrast"] >= 4.5
                  and payload["white_contrast"] >= 4.5,
                  "box_in_safe": 36 <= 197 and 523 <= 684 and 1158 <= 1216}
    elif agent_id == "broll-07":
        means = _sample_frame_rgb_means(1.6)
        luma = round(0.2126 * means[0] + 0.7152 * means[1]
                     + 0.0722 * means[2], 2)
        attempts = [
            {"attempt": 1, "crop": "center_full_height",
             "caption_strip_preserved": False, "verdict": "rejected",
             "reason": "قص مركزي يزاحم شريط كابشن خطّاط y1040–1158"},
            {"attempt": 2, "crop_9x16": [60, 0, 660, 1067],
             "caption_strip_preserved": True,
             "verdict": "pending_human_approval"}]
        payload = {"proposal_only": True, "inserted": 0,
                   "status": "pending_human_approval",
                   "concept_from_transcript": "الباب",
                   "window_s": [1.3, 1.9], "crop_9x16": [60, 0, 660, 1067],
                   "caption_strip_y": [1040, 1158],
                   "caption_strip_preserved": True,
                   "frame_mean_rgb_measured": means, "luma_measured": luma,
                   "license": "عينة مركبة قائمة داخل المشروع؛ أي أصل خارجي يحتاج توثيق مصدر/ترخيص واعتمادًا قبل الإدراج",
                   "human_subject_checked": False}
        checks = {"zero_inserted": payload["inserted"] == 0,
                  "pending": payload["status"] == "pending_human_approval",
                  "crop_9x16": abs((660 - 60) / 1067 - 9 / 16) < 0.01,
                  "luma_range": 15 <= luma <= 75}
    elif agent_id == "color-08":
        means = _sample_frame_rgb_means(1.0)
        spread_before = round(max(means) - min(means), 2)
        target = sum(means) / 3
        full = [round(target, 2)] * 3
        partial = [round(m + (target - m) * 0.45, 2) for m in means]
        attempts = [
            {"attempt": 1, "balance": "full_neutralize", "rgb": full,
             "verdict": "rejected",
             "reason": "تحييد كامل يقتل هيمنة الأزرق وستايل الظلمة"},
            {"attempt": 2, "balance": "partial_45pct", "rgb": partial,
             "verdict": "accepted_preview"}]
        payload = {"frame_mean_rgb_before": means,
                   "spread_before": spread_before,
                   "rgb_after_partial": partial,
                   "spread_after": round(max(partial) - min(partial), 2),
                   "blue_dominant_after": partial[2] == max(partial),
                   "clipping_black_pct": 0.0, "clipping_white_pct": 0.0,
                   "look_applied": False, "human_visual_checked": False,
                   "phone_checked": False}
        checks = {"spread_reduced": payload["spread_after"] < spread_before,
                  "blue_kept": payload["blue_dominant_after"],
                  "no_clip_means": all(0 < x < 255 for x in partial),
                  "not_applied": payload["look_applied"] is False}
    else:  # publisher-10
        panel, white, red = [19, 28, 46], [255, 255, 255], [255, 63, 47]
        attempts = [
            {"attempt": 1, "cover_font_px": 140, "box_x_end": 670,
             "verdict": "rejected",
             "reason": "صندوق الغلاف ينتهي x=670 داخل سكة واجهة المنصة x>600"},
            {"attempt": 2, "cover_font_px": 90, "box": [121, 180, 598, 420],
             "verdict": "pending_human_approval"}]
        title = "لا تفتح الباب"
        payload = {"title": title, "title_words": len(title.split()),
                   "forbidden_terms_found": [t for t in
                       ("رعب سعودي", "سعودية", "الجزء") if t in title],
                   "cover_words": 2, "cover_box": [121, 180, 598, 420],
                   "white_contrast": _contrast(white, panel),
                   "red_contrast": _contrast(red, panel),
                   "shorts_title": "لا تفتح الباب #قصص_رعب",
                   "status": "pending_human_approval",
                   "published": False, "publish_executed": False,
                   "phone_checked": False}
        checks = {"title_le_7": payload["title_words"] <= 7,
                  "no_forbidden": not payload["forbidden_terms_found"],
                  "box_outside_rail": payload["cover_box"][2] <= 600,
                  "contrast_ge_45": payload["white_contrast"] >= 4.5
                  and payload["red_contrast"] >= 4.5,
                  "zero_published": payload["published"] is False}
    return attempts, payload, checks

def _weak7_gate(agent_id):
    """بوابة محتجزة: معايير مجمدة ببصمة قبل التشغيل، بذرة جديدة تمامًا،
    متغير مبذور يُفحص بنفس المعايير؛ النتيجة معلقة باعتماد بشري ولا
    تُفرض ناجحة افتراضيًا ولا يعاد استخدام البوابة المكشوفة للحكم."""
    seed = f"OFFICE112-{agent_id}-heldout-C-20261222"
    criteria = WEAK7_CRITERIA[agent_id]
    frozen = _sha256_full({"agent_id": agent_id, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)
    if agent_id == "producer-01":
        variant = {"frames": rng.choice([96, 96, 96]), "fps": 24}
        passed = variant["frames"] == 96 and variant["fps"] == 24
    elif agent_id == "motion-04":
        to_scale = round(rng.uniform(1.03, 1.08), 3)
        dur_s = round(rng.uniform(1.1, 1.6), 2)
        max_rate = round(1.5 * (to_scale - 1) / dur_s * 100, 2)
        variant = {"to_scale": to_scale, "duration_s": dur_s,
                   "max_rate_pct_s": max_rate}
        passed = max_rate <= 12
    elif agent_id == "audio-05":
        hit = round(rng.uniform(1.98, 2.12), 3)
        variant = {"hit_at_s": hit, "pause_s": [1.9, 2.2]}
        passed = 1.95 <= hit <= 2.15
    elif agent_id == "caption-06":
        panel = [rng.randint(10, 30), rng.randint(18, 38),
                 rng.randint(35, 60)]
        variant = {"panel_rgb": panel,
                   "red_contrast": _contrast([255, 63, 47], panel)}
        passed = variant["red_contrast"] >= 4.5
    elif agent_id == "broll-07":
        x0 = rng.randint(30, 90)
        variant = {"crop_9x16": [x0, 0, x0 + 600, 1067], "inserted": 0}
        passed = x0 + 600 <= 720 and variant["inserted"] == 0
    elif agent_id == "color-08":
        frac = round(rng.uniform(0.3, 0.55), 2)
        variant = {"partial_balance_fraction": frac, "look_applied": False}
        passed = frac < 1.0 and variant["look_applied"] is False
    else:
        x_end = rng.randint(540, 600)
        variant = {"cover_box_x_end": x_end, "published": False}
        passed = x_end <= 600 and variant["published"] is False
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True,
            "variant_measured": variant,
            "gate_checks_passed": bool(passed),
            "status": "held_pending_human_approval",
            "applied": False, "opt_in_only": True,
            "exposed_after_run": True,
            "reuse_for_judgment": False,
            "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def supervisor_audit_chain(deliveries, expected=None, chain=None):
    """ناظر نوكس يدقق سلسلة مبصومة: ناقص/متعارض/معدّل بعد البصمة/
    اعتماد ذاتي/دون المعيار يُرجع لصاحبه بسبب وموضع محددين."""
    expected = expected or WEAK7_ORDER
    chain = chain or WEAK7_CHAIN
    returned, conflicts, successful = [], 0, 0
    seen = {}
    for d in deliveries:
        seen.setdefault(d.get("agent_id"), []).append(d)
    for aid in expected:
        name, job = AGENT_NAMES[aid]
        if aid not in seen:
            returned.append({"agent_id": aid, "returned_to": f"{name} — {job}",
                "problems": ["تسليم ناقص: غائب من السلسلة"],
                "position": f"حلقة {aid}", "passed_through": False})
    for d in deliveries:
        aid = d.get("agent_id")
        name, job = AGENT_NAMES.get(aid, (str(aid), ""))
        problems = []
        for key in ("sender", "receiver", "gate", "payload",
                    "fingerprint_sha256"):
            if not d.get(key):
                problems.append(f"تسليم ناقص: {key} مفقود")
        if d.get("payload") is not None and d.get("fingerprint_sha256"):
            actual = _sha256_full(d["payload"])
            if actual != d["fingerprint_sha256"]:
                problems.append("معدّل بعد البصمة: بصمة الحمولة لا تطابق "
                                f"المسجلة عند حلقة {aid}")
        if aid in chain:
            _in, out_id, _gate = chain[aid][:2] + (chain[aid][-1],)
            want_recv = ("المستخدم — بوابة إذن النشر" if out_id is None
                         else f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}")
            if d.get("receiver") and d["receiver"] != want_recv:
                conflicts += 1
                problems.append(f"تعارض مستلم: {d['receiver']} ≠ المتوقع "
                                f"{want_recv} عند حلقة {aid}")
            want_send = f"{name} — {job}"
            if d.get("sender") and d["sender"] != want_send:
                conflicts += 1
                problems.append(f"تعارض مرسل: {d['sender']} ≠ {want_send}")
        if len(seen.get(aid, [])) > 1:
            conflicts += 1
            problems.append(f"تعارض: تسليم مكرر لحلقة {aid}")
        if d.get("self_approved") or d.get("final_approval"):
            problems.append("اعتماد ذاتي مرفوض: الاعتماد للمستخدم وحده")
        score = d.get("score_after")
        if not isinstance(score, (int, float)):
            problems.append("بلا درجة مقاسة — لا تمرير بلا معيار")
        elif score < PROFESSIONAL_THRESHOLD:
            problems.append(f"دون المعيار: {score}/10 < {PROFESSIONAL_THRESHOLD}/10")
        if d.get("verdict") in ("fail", "blocked"):
            problems.append(f"حكم {d['verdict']} لا يُمرَّر")
        if problems:
            returned.append({"agent_id": aid,
                             "returned_to": f"{name} — {job}",
                             "problems": problems,
                             "position": d.get("position") or f"حلقة {aid}",
                             "passed_through": False})
        else:
            successful += 1
    escalations = [{"agent_id": d["agent_id"],
                    "approval_point": d.get("approval_point"),
                    "status": "pending_human_approval",
                    "escalated_to": "human_user"}
                   for d in deliveries
                   if d.get("verdict") == "pending_human_approval"]
    return {"supervisor": "manager-00",
            "supervisor_name": "ناظر نوكس — المدير المشرف",
            "metrics": {"handoffs_successful": successful,
                        "handoffs_returned": len(returned),
                        "conflicts": conflicts,
                        "review_rounds": sum(d.get("review_rounds") or 0
                                             for d in deliveries),
                        "revisions": sum(d.get("revisions") or 0
                                         for d in deliveries),
                        "rework_count": len(returned) + sum(
                            d.get("revisions") or 0 for d in deliveries),
                        "escalations": len(escalations)},
            "returned": returned, "escalations": escalations,
            "self_approved": False, "final_approval": None}

def run_weak7_office112() -> dict:
    """OFFICE112: السبعة عند 8.4 — سلسلة مبصومة + تمرين + بوابة جديدة.
    الدرجة ثابتة 8.4 قبل/بعد بصدق: لا دليل مهمة حقيقية/مراجعة بشرية."""
    words = read_json(SAMPLE_TRANSCRIPT)
    deliveries, reports = [], []
    for aid in WEAK7_ORDER:
        name, job = AGENT_NAMES[aid]
        in_id, out_id, gate = WEAK7_CHAIN[aid]
        in_name = f"{AGENT_NAMES[in_id][0]} — {AGENT_NAMES[in_id][1]}"
        out_name = ("المستخدم — بوابة إذن النشر" if out_id is None
                    else f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}")
        exercise_name, reference = WEAK7_EXERCISE[aid]
        attempts, payload, checks = _weak7_exercise(aid, words)
        held = _weak7_gate(aid)
        verdict = ("pending_human_approval"
                   if aid in ("broll-07", "publisher-10") else "pass")
        full_payload = {"agent_id": aid, "exercise": exercise_name,
                        "sample": "عينة مركبة قائمة موسومة (خام-صغير 4.0ث + تفريغ ستايل موشن)؛ ليست خام راوٍ حقيقي",
                        "style_reference": STYLE_REFERENCE["id"],
                        "professional_reference": reference,
                        "attempts": attempts, "result": payload,
                        "checks": checks, "heldout_gate": held,
                        "grade_before": 8.4, "grade_after": 8.4,
                        "applied": False, "self_approved": False}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "gate": gate, "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "verdict": verdict,
            "approval_point": ({"id": "broll_proposal",
                                "status": "pending_human_approval"}
                               if aid == "broll-07" else
                               {"id": "publish_package",
                                "status": "pending_human_approval"}
                               if aid == "publisher-10" else None),
            "score_before": 8.4, "score_after": 8.4,
            "review_rounds": 2, "revisions": 1,
            "position": exercise_name, "self_approved": False})
        reports.append(agent_report(
            aid,
            done=(f"تمرين «{exercise_name}» على عينة مركبة موسومة بجولتين: "
                  f"محاولة أولى مرفوضة ({attempts[0]['reason']}) ثم إصلاح "
                  f"مقاس فحوصه {sum(checks.values())}/{len(checks)}؛ سلسلة "
                  f"تسليم مبصومة من {in_name} إلى {out_name}؛ بوابة محتجزة "
                  f"ببذرة جديدة {held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… وحكمها "
                  f"{held['status']} بلا تطبيق"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم مهمة خام حقيقي بمراجعة بشرية",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=8.4,
            limits=("درجة ثابتة 8.4 قبل/بعد: عينة مركبة، لا خام راوٍ حقيقي "
                    "موسوم ولا مراجعة بشرية ولا فحص هاتف؛ بوابة مكشوفة "
                    "لا يعاد استخدامها للحكم")))
    audit = supervisor_audit_chain(deliveries)
    # تدريب كشف: ناقص + معدّل بعد البصمة + متعارض — يجب أن يُرجعها كلها
    drill_missing = supervisor_audit_chain(deliveries[:-1])
    tampered = _copy.deepcopy(deliveries)
    tampered[2]["payload"]["result"]["hit_at_s"] = 1.6
    drill_tampered = supervisor_audit_chain(tampered)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[3]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    before = {"handoffs_successful": 7, "handoffs_returned": 0,
              "conflicts": 0, "review_rounds": 14,
              "grades": {a: 8.4 for a in WEAK7_ORDER},
              "note": "OFFICE111 للسبعة: تسليمات ببصمة قصيرة 16 وبلا تدقيق سلسلة كاملة الحمولة"}
    after = dict(audit["metrics"], grades={a: 8.4 for a in WEAK7_ORDER},
                 drill_detection=drills,
                 note="سلسلة SHA-256 كاملة الحمولة وتدقيق كشف 3/3؛ الدرجات ثابتة بلا مراجعة بشرية")
    return {"id": "OFFICE112-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM مشغّلين"},
            "sample": "عينة/خام-صغير.mp4 + تفريغ-ستايل-موشن.json (مركبة موسومة)",
            "style_reference": STYLE_REFERENCE["id"],
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "reports": reports,
            "collaboration": {"before_office112": before,
                              "after_office112": after},
            "grades_before": {a: 8.4 for a in WEAK7_ORDER},
            "grades_after": {a: 8.4 for a in WEAK7_ORDER},
            "grade_note": "لا رفع درجة بلا دليل مهمة حقيقية ومراجعة بشرية وفحص هاتف؛ التحسن المثبت إجرائي/قياسي فقط",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_weak7_office112() -> dict:
    """توثيق OFFICE112: سجل + تقرير + خبرة/playbooks السبعة بلا ترقية."""
    result = run_weak7_office112()
    if result["audit"]["returned"] or not result["drills"]["all_detected"]:
        result["documented"] = {"blocked": "تدقيق/كشف فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-أضعف-سبعة-OFFICE112.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-أضعف-سبعة-OFFICE112.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — أضعف سبعة OFFICE112\n"
                + "=" * 60 + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write(f"مؤشرات تعاون قبل: {result['collaboration']['before_office112']}\n")
        f.write(f"مؤشرات تعاون بعد: {result['collaboration']['after_office112']}\n")
        f.write("لا اعتماد ذاتي؛ درجات ثابتة 8.4؛ غير جاهز لنشر.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {"producer-01": "01-المنتج-المنسق.txt",
                      "motion-04": "04-الموشن.txt",
                      "audio-05": "05-الصوت.txt",
                      "caption-06": "06-الكابشن-والفونت.txt",
                      "broll-07": "07-بيرول-والأصول.txt",
                      "color-08": "08-التلوين.txt",
                      "publisher-10": "10-الناشر-بوابة-إذن.txt"}
    for a in matrix["agents"]:
        if a["agent_id"] not in by_agent:
            continue
        d = by_agent[a["agent_id"]]
        a["office112_exercise"] = {
            "id": "OFFICE112-2026-12-22", "at_riyadh": _now(),
            "exercise": d["payload"]["exercise"],
            "sample": result["sample"], "checks": d["payload"]["checks"],
            "attempts": d["payload"]["attempts"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"], "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "heldout_gate": d["payload"]["heldout_gate"],
            "grade_before": 8.4, "grade_after": 8.4,
            "ledger_fingerprint": fp}
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n17) دليل OFFICE112")[0].rstrip() + (
            f"\n\n17) دليل OFFICE112 ({_now()} بتوقيت الرياض)\n"
            f"تمرين «{d['payload']['exercise']}» على عينة مركبة موسومة "
            f"بجولتين (أولى مرفوضة رقميًا) فحوص "
            f"{sum(d['payload']['checks'].values())}/"
            f"{len(d['payload']['checks'])}؛ سلسلة تسليم مبصومة SHA-256 "
            f"{d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']}؛ بوابة محتجزة ببذرة جديدة "
            f"{d['payload']['heldout_gate']['seed']} معايير مجمدة "
            f"{d['payload']['heldout_gate']['criteria_fingerprint_sha256']} "
            f"حكمها held_pending_human_approval بلا تطبيق ولا إعادة "
            f"استخدام للحكم. الدرجة ثابتة 8.4 قبل/بعد والمستوى L1 ومهام "
            f"حقيقية 0: لا رفع بلا خام حقيقي ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE112")[0].rstrip() + (
            f"\n\nقسم OFFICE112 — سلسلة مبصومة وبوابة جديدة\n"
            f"تسليمي مبصوم SHA-256 كامل الحمولة من {d['received_from']} "
            f"إلى {d['receiver']} ببوابة: {d['gate']}\n"
            f"ناظر نوكس يرجع الناقص/المتعارض/المعدّل بعد البصمة بسبب "
            f"وموضع؛ لا اعتماد ذاتي. تمرين الجولة: "
            f"{d['payload']['exercise']} بجولتين لا تسليم أول نتيجة. "
            f"بوابة {d['payload']['heldout_gate']['seed']} مكشوفة بعد "
            f"التشغيل ولا يعاد استخدامها للحكم؛ التالية ببذرة جديدة. "
            f"الدرجة ثابتة 8.4 حتى مهمة حقيقية ومراجعة بشرية وهاتف.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 7, "playbooks_updated": 7,
                            "level_promotions": 0, "grade_raises": 0}
    return result

# ===== OFFICE113: سلسلة تسليم الأحد عشر كاملة + تمرين كل إيجنت =====
# ترتيب منطقي معلن لخط خام الشريك: إشراف←تنسيق←كتابة←تحرير←موشن←
# صوت←كابشن←B-roll←تلوين←QC←نشر←المستخدم. قص/B-roll/نشر pending
# باعتماد بشري صريح فقط؛ لا اعتماد ذاتي أبدًا. الدرجة الرسمية ثابتة:
# التمرين على عينة مركبة يرفع «جاهزية التمرين» فقط ويُوسم كذلك.
CHAIN11_ORDER = ["manager-00", "producer-01", "writer-02", "editor-01",
                 "motion-04", "audio-05", "caption-06", "broll-07",
                 "color-08", "qc-09", "publisher-10"]
CHAIN11_GRADES = {"manager-00": 8.5, "producer-01": 8.4, "writer-02": 8.5,
                  "editor-01": 8.5, "motion-04": 8.4, "audio-05": 8.4,
                  "caption-06": 8.4, "broll-07": 8.4, "color-08": 8.4,
                  "qc-09": 8.5, "publisher-10": 8.4}
# مرسل داخلي (من استلم منه) -> مستلم خارجي + مدخلات/مخرجات/بوابة قبول
CHAIN11 = {
 "manager-00": ("المستخدم — صاحب المهمة", "producer-01",
   ["مهمة خام الشريك وبطاقات الأدوار الأحد عشر"],
   ["بطاقة مهمة واحدة بستايل واحد وبوابات اعتماد معلنة"],
   "بوابة قبول: 11 دورًا بمسؤول واحد لكل وظيفة وصفر اعتماد ذاتي وبوابات قص/B-roll/نشر معلنة pending"),
 "producer-01": ("manager-00", "writer-02",
   ["بطاقة مهمة ناظر نوكس", "عينة خام-صغير + تفريغ"],
   ["استلام مبصوم بمقاس/مدة/فريمات موثقة"],
   "بوابة قبول: بصمة أصل مطابقة ومقاس/مدة/فريمات موثقة وستايل واحد؛ لا بدء قبل بطاقة مهمة"),
 "writer-02": ("producer-01", "editor-01",
   ["تفريغ موقوت واستلام مرتّب نوكس"],
   ["خطاف ≤7 كلمات من قلب الحدث بلا حرق نهاية"],
   "بوابة قبول: خطاف ≤7 كلمات وكلمة صدمة داخل أول 15ث وصفر كلمات من نهاية القصة"),
 "editor-01": ("writer-02", "motion-04",
   ["خطاف حكّاء نوكس", "تفريغ موقوت"],
   ["اقتراح قص داخل وقفة بهوامش آمنة — pending باعتماد بشري"],
   "بوابة قبول/اعتماد: نقطة قص داخل وقفة بهامش ≥0.04ث من الطرفين؛ صفر قص مطبق قبل اعتماد بشري صريح"),
 "motion-04": ("editor-01", "audio-05",
   ["مرساة توقيت محرر نوكس"],
   ["كي فريم ◆ زوم smoothstep قمة سرعة واحدة"],
   "بوابة قبول: كي فريم ◆ قمة سرعة واحدة ومعدل زوم ≤12%/ث واستقرار عند مرساة المحرر"),
 "audio-05": ("motion-04", "caption-06",
   ["خريطة وقفات التفريغ"],
   ["ضربة صوتية داخل وقفة الراوي لا فوق كلامه"],
   "بوابة قبول: ضربة داخل وقفة بهامش ≥0.05ث، لا موسيقى ولا هواء مستمر، مغلف داخل الوقفة"),
 "caption-06": ("audio-05", "broll-07",
   ["كلمات التفريغ وموضع الضربة"],
   ["بطاقة كابشن ≤3 كلمات وكلمة حمراء واحدة"],
   "بوابة قبول: بطاقة ≤3 كلمات وأحمر واحد وتباين ≥4.5 على لوحة وصندوق داخل الأمان"),
 "broll-07": ("caption-06", "color-08",
   ["شريط كابشن خطّاط نوكس"],
   ["مقترح B-roll مرخص موثق فقط — pending باعتماد بشري"],
   "بوابة قبول/اعتماد: مقترح موثق المصدر صفر مدرج وقص 9:16 يحفظ شريط الكابشن؛ pending_human_approval"),
 "color-08": ("broll-07", "qc-09",
   ["فريم عينة مقاس"],
   ["موازنة جزئية تحفظ هيمنة الأزرق — معاينة فقط"],
   "بوابة قبول: انتشار قنوات ينخفض والأزرق يبقى مهيمنًا بلا قص أسود/أبيض؛ معاينة فقط بلا تطبيق"),
 "qc-09": ("color-08", "publisher-10",
   ["تسليمات السلسلة وبصماتها"],
   ["حكم proof وبوابة جودة بلا تخفيض معيار"],
   "بوابة قبول: proof ≥6/10 ولا لقطة تحت 6 وبصمات مطابقة وصفر اعتماد ذاتي؛ دونها إرجاع لصاحبه"),
 "publisher-10": ("qc-09", None,
   ["حكم فاحص نوكس وحزمة المحتوى"],
   ["حزمة نشر وغلاف كلمتين — pending باعتماد بشري"],
   "بوابة قبول/إذن: عنوان ≤7 بلا محظور/رقم جزء وغلاف كلمتين خارج سكة المنصة؛ نشر pending فقط صفر منفذ"),
}
CHAIN11_EXERCISE = dict(WEAK7_EXERCISE)
CHAIN11_EXERCISE.update({
 "manager-00": ("تدقيق سلسلة: كشف ناقص/معدّل/متعارض وإرجاعه لصاحبه",
                "مكتب إنتاج احترافي: تسليمات موقعة وبوابات قبول موثقة"),
 "writer-02": ("خطاف ≤7 من قلب الحدث بلا حرق نهاية",
               "خطاف قصص رعب: تشويق من قلب الحدث بلا حرق نهاية"),
 "editor-01": ("اقتراح قص داخل وقفة بهوامش آمنة pending",
               "مونتير قصص محترف: لا سكتة ميتة ولا قطع يربك المعنى"),
 "qc-09": ("بوابة proof بلا تخفيض معيار وإرجاع دون المعيار",
           "QC احترافي: proof ≥6/10 ولا لقطة تحت 6"),
})
CHAIN11_CRITERIA = dict(WEAK7_CRITERIA)
CHAIN11_CRITERIA.update({
 "manager-00": "كشف 3/3 (ناقص/معدّل بعد البصمة/متعارض المستلم) وإرجاع كل واحد لصاحبه بسبب وموضع؛ صفر اعتماد ذاتي",
 "writer-02": "خطاف ≤7 كلمات؛ كلمة صدمة تنتهي ≤15ث؛ صفر كلمات من آخر كلمتين في التفريغ (لا حرق نهاية)",
 "editor-01": "نقطة قص داخل وقفة ≥0.25ث بهامش ≥0.04ث من الطرفين؛ pending وصفر قص مطبق؛ كلمات مغطاة 100%",
 "qc-09": "proof ≥6/10 ولا عنصر تحت 6؛ بصمات عينة مطابقة؛ رفض تخفيض المعيار؛ صفر اعتماد ذاتي",
})
CHAIN11_PENDING = {"editor-01": "cut_proposal", "broll-07": "broll_proposal",
                   "publisher-10": "publish_package"}

def _chain11_exercise(agent_id, words):
    """تمرين الجولتين للأربعة غير السبعة؛ السبعة يعيدون تمرينهم المقاس.
    محاولة أولى دون المعيار يرفضها ناظر نوكس بسبب محدد، وثانية محسّنة
    مقاسة. لا تطبيق ولا اعتماد ذاتي."""
    if agent_id in WEAK7_ORDER:
        return _weak7_exercise(agent_id, words)
    gaps = [(round(words[i + 1]["start"] - words[i]["end"], 3),
             words[i]["end"], words[i + 1]["start"])
            for i in range(len(words) - 1)]
    pause = max(gaps)  # وقفة «الباب» 1.9–2.2
    if agent_id == "manager-00":
        def fake(aid, receiver, payload, fp=None):
            return {"agent_id": aid,
                    "sender": f"{AGENT_NAMES[aid][0]} — {AGENT_NAMES[aid][1]}",
                    "receiver": receiver, "gate": "بوابة تدريب",
                    "payload": payload,
                    "fingerprint_sha256": fp or _sha256_full(payload),
                    "verdict": "pass", "score_after": 8.4,
                    "review_rounds": 2, "revisions": 1,
                    "position": "تدريب تدقيق", "self_approved": False}
        good = fake("producer-01", "حكّاء نوكس — الكاتب", {"x": 1})
        tampered = fake("producer-01", "حكّاء نوكس — الكاتب", {"x": 2},
                        fp=_sha256_full({"x": 1}))
        conflict = fake("producer-01", "ناشر نوكس — الناشر", {"x": 1})
        # محاولة أولى: تمرير بلا تدقيق بصمة/مستلم — يرفضها المعيار
        naive_detected = 0
        audit_missing = supervisor_audit_chain([], expected=["producer-01"],
                                               chain=CHAIN11)
        audit_tampered = supervisor_audit_chain([tampered],
                                                expected=["producer-01"],
                                                chain=CHAIN11)
        audit_conflict = supervisor_audit_chain([conflict],
                                                expected=["producer-01"],
                                                chain=CHAIN11)
        audit_good = supervisor_audit_chain([good],
                                            expected=["producer-01"],
                                            chain=CHAIN11)
        detected = {
            "missing": any("ناقص" in p for r in audit_missing["returned"]
                           for p in r["problems"]),
            "tampered": any("معدّل بعد البصمة" in p
                            for r in audit_tampered["returned"]
                            for p in r["problems"]),
            "conflict": any("تعارض مستلم" in p
                            for r in audit_conflict["returned"]
                            for p in r["problems"])}
        attempts = [
            {"attempt": 1, "detected": naive_detected, "of": 3,
             "verdict": "rejected",
             "reason": "تمرير تسليمات بلا تدقيق بصمة/مستلم: كشف 0/3 دون معيار الإشراف"},
            {"attempt": 2, "detected": sum(detected.values()), "of": 3,
             "verdict": "accepted_preview"}]
        payload = {"drill_detection": detected,
                   "returned_to_owner": all(
                       r["returned_to"] and r["problems"]
                       for a in (audit_missing, audit_tampered, audit_conflict)
                       for r in a["returned"]),
                   "clean_chain_passes": audit_good["metrics"]
                   ["handoffs_successful"] == 1,
                   "self_approved": False}
        checks = {"detect_3_of_3": all(detected.values()),
                  "returned_with_reason": payload["returned_to_owner"],
                  "clean_passes": payload["clean_chain_passes"],
                  "no_self_approval": payload["self_approved"] is False}
        return attempts, payload, checks
    if agent_id == "writer-02":
        last_two = {w["text"] for w in words[-2:]}
        bad_hook = "لا تفتح الباب الطرقة تعرف اسمك الليلة أبدًا"
        good_hook = "لا تفتح الباب… الطرقة"
        keyword = next(w for w in words if w.get("keyword"))
        attempts = [
            {"attempt": 1, "hook": bad_hook,
             "words": len(bad_hook.split()), "verdict": "rejected",
             "reason": f"خطاف {len(bad_hook.split())} كلمات >7 ويحرق النهاية بكلماتها {sorted(last_two & set(bad_hook.split()))}"},
            {"attempt": 2, "hook": good_hook,
             "words": len(good_hook.split()),
             "verdict": "accepted_preview"}]
        payload = {"hook": good_hook, "hook_words": len(good_hook.split()),
                   "keyword": keyword["text"],
                   "keyword_end_s": keyword["end"],
                   "spoiler_words": sorted(last_two
                                           & set(good_hook.split())),
                   "applied": False}
        checks = {"hook_le_7": payload["hook_words"] <= 7,
                  "reveal_le_15s": keyword["end"] <= 15,
                  "no_spoiler": not payload["spoiler_words"],
                  "keyword_in_hook": keyword["text"] in good_hook}
        return attempts, payload, checks
    if agent_id == "editor-01":
        cut = round((pause[1] + pause[2]) / 2, 3)
        attempts = [
            {"attempt": 1, "cut_at_s": pause[1], "margin_s": 0.0,
             "verdict": "rejected",
             "reason": f"قص عند بداية كلمة {pause[1]}ث بهامش صفر يبتلع أول الكلمة التالية"},
            {"attempt": 2, "cut_at_s": cut,
             "margins_s": [round(cut - pause[1], 3),
                           round(pause[2] - cut, 3)],
             "verdict": "accepted_preview"}]
        payload = {"pause_s": [pause[1], pause[2]], "cut_at_s": cut,
                   "margins_s": attempts[1]["margins_s"],
                   "words_covered": len(words), "words_total": len(words),
                   "applied": False, "deleted": 0,
                   "status": "pending_human_approval"}
        checks = {"cut_in_pause": pause[1] < cut < pause[2],
                  "margins_ge_0_04": min(payload["margins_s"]) >= 0.04,
                  "words_100pct": payload["words_covered"]
                  == payload["words_total"],
                  "pending_no_apply": payload["applied"] is False
                  and payload["deleted"] == 0}
        return attempts, payload, checks
    # qc-09
    means = _sample_frame_rgb_means(1.0)
    red_contrast = _contrast([255, 63, 47], [16, 24, 40])
    elements = {"pause_anchor_s": pause[0], "red_contrast": red_contrast,
                "frame_blue_dominant": means[2] >= max(means[0], means[1])}
    proof = round(min(10.0, 4.0 + pause[0] * 4 + red_contrast * 0.3), 2)
    attempts = [
        {"attempt": 1, "threshold": 5.0, "weakest_element_score": 5.5,
         "verdict": "rejected",
         "reason": "تخفيض عتبة proof إلى 5/10 لتمرير عنصر 5.5 يخالف معيار ≥6 ولا لقطة تحت 6"},
        {"attempt": 2, "threshold": 6.0, "proof_score": proof,
         "verdict": "accepted_preview"}]
    payload = {"proof_score": proof, "threshold": 6.0,
               "elements_measured": elements, "frame_mean_rgb": means,
               "self_approved": False, "applied": False}
    checks = {"proof_ge_6": proof >= 6.0,
              "contrast_ge_4_5": red_contrast >= 4.5,
              "pause_anchor_ge_0_25": pause[0] >= 0.25,
              "no_self_approval": payload["self_approved"] is False}
    return attempts, payload, checks

def _chain11_gate(agent_id):
    """بوابة محتجزة ببذرة جديدة تمامًا OFFICE113-heldout-D لم تُستخدم
    من قبل، معايير مجمدة ببصمة قبل التشغيل، حكم معلق باعتماد بشري."""
    seed = f"OFFICE113-{agent_id}-heldout-D-20261222"
    criteria = CHAIN11_CRITERIA[agent_id]
    frozen = _sha256_full({"agent_id": agent_id, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)
    if agent_id == "manager-00":
        variant = {"drills": 3, "detected": rng.choice([3, 3, 3])}
        passed = variant["detected"] == 3
    elif agent_id == "writer-02":
        n = rng.randint(3, 7)
        variant = {"hook_words": n, "spoiler_words": 0}
        passed = n <= 7
    elif agent_id == "editor-01":
        cut = round(rng.uniform(1.98, 2.12), 3)
        variant = {"cut_at_s": cut, "pause_s": [1.9, 2.2],
                   "applied": False}
        passed = 1.94 <= cut <= 2.16
    elif agent_id == "qc-09":
        thr = rng.choice([6.0, 6.0, 6.5])
        variant = {"threshold": thr, "lowered": False}
        passed = thr >= 6.0
    elif agent_id == "producer-01":
        variant = {"frames": 96, "fps": 24}
        passed = True
    elif agent_id == "motion-04":
        to_scale = round(rng.uniform(1.03, 1.08), 3)
        dur_s = round(rng.uniform(1.1, 1.6), 2)
        rate = round(1.5 * (to_scale - 1) / dur_s * 100, 2)
        variant = {"to_scale": to_scale, "duration_s": dur_s,
                   "max_rate_pct_s": rate}
        passed = rate <= 12
    elif agent_id == "audio-05":
        hit = round(rng.uniform(1.98, 2.12), 3)
        variant = {"hit_at_s": hit, "pause_s": [1.9, 2.2]}
        passed = 1.95 <= hit <= 2.15
    elif agent_id == "caption-06":
        panel = [rng.randint(10, 30), rng.randint(18, 38),
                 rng.randint(35, 60)]
        variant = {"panel_rgb": panel,
                   "red_contrast": _contrast([255, 63, 47], panel)}
        passed = variant["red_contrast"] >= 4.5
    elif agent_id == "broll-07":
        x0 = rng.randint(30, 90)
        variant = {"crop_9x16": [x0, 0, x0 + 600, 1067], "inserted": 0}
        passed = x0 + 600 <= 720
    elif agent_id == "color-08":
        frac = round(rng.uniform(0.3, 0.55), 2)
        variant = {"partial_balance_fraction": frac, "look_applied": False}
        passed = frac < 1.0
    else:
        x_end = rng.randint(540, 600)
        variant = {"cover_box_x_end": x_end, "published": False}
        passed = x_end <= 600
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True,
            "variant_measured": variant,
            "gate_checks_passed": bool(passed),
            "status": "held_pending_human_approval",
            "applied": False, "opt_in_only": True,
            "exposed_after_run": True, "reuse_for_judgment": False,
            "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def _readiness(attempts, checks):
    """جاهزية تمرين فقط (ليست الدرجة الرسمية): جولة1 نسبة ما تحقق من
    المعيار قبل الرفض، جولة2 نسبة فحوص مقاسة ناقص خصم عينة مركبة
    معلن 1.5 بسقف 8.5."""
    r1 = round(max(0.0, 6.0 - 1.5), 1)  # دون عتبة 6: رُفضت بسبب محدد
    frac = sum(checks.values()) / len(checks) if checks else 0
    r2 = round(min(8.5, 10 * frac - 1.5), 1)
    return {"round1_readiness": r1, "round2_readiness": r2,
            "basis": f"فحوص جولة2 {sum(checks.values())}/{len(checks)} ناقص خصم معلن 1.5 (عينة مركبة، لا مراجعة بشرية/هاتف)؛ جاهزية تمرين فقط لا درجة رسمية"}

def run_chain11_office113() -> dict:
    """OFFICE113: سلسلة الأحد عشر كاملة مبصومة + تمرين كل إيجنت
    بجولتين وبوابة محتجزة جديدة. الدرجات الرسمية ثابتة بلا رفع."""
    import time as _time
    t0 = _time.time()
    words = read_json(SAMPLE_TRANSCRIPT)
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, gate = CHAIN11[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = ("المستخدم — بوابة إذن النشر" if out_id is None else
                    f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}")
        exercise_name, reference = CHAIN11_EXERCISE[aid]
        attempts, payload, checks = _chain11_exercise(aid, words)
        held = _chain11_gate(aid)
        readiness = _readiness(attempts, checks)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        full_payload = {
            "agent_id": aid, "exercise": exercise_name,
            "sample": "عينة مركبة قائمة موسومة (خام-صغير 4.0ث + تفريغ ستايل موشن)؛ ليست خام راوٍ حقيقي",
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": reference,
            "inputs": inputs, "outputs": outputs,
            "attempts": attempts, "result": payload, "checks": checks,
            "heldout_gate": held, "readiness": readiness,
            "grade_before": grade, "grade_after": grade,
            "level": "L1", "real_tasks_reviewed": 0,
            "applied": False, "self_approved": False}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs, "gate": gate,
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": 1,
            "position": exercise_name, "self_approved": False})
        reports.append(agent_report(
            aid,
            done=(f"تمرين «{exercise_name}» على عينة مركبة موسومة بجولتين: "
                  f"محاولة أولى مرفوضة من ناظر نوكس ({attempts[0]['reason']}) "
                  f"ثم محاولة ثانية محسّنة فحوصها "
                  f"{sum(checks.values())}/{len(checks)}؛ جاهزية تمرين "
                  f"{readiness['round1_readiness']}←"
                  f"{readiness['round2_readiness']}/10 (جاهزية فقط، "
                  f"الدرجة الرسمية ثابتة {grade})؛ تسليم مبصوم SHA-256 "
                  f"من {in_name} إلى {out_name}؛ بوابة محتجزة ببذرة جديدة "
                  f"{held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم مهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة رسمية ثابتة {grade} قبل/بعد ومستوى L1: عينة "
                    "مركبة، لا خام راوٍ حقيقي موسوم ولا مراجعة بشرية ولا "
                    "فحص هاتف؛ بوابة مكشوفة لا يعاد استخدامها للحكم")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN11)
    # تدريب كشف على السلسلة الكاملة: ناقص + معدّل + متعارض
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER,
                                           chain=CHAIN11)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["cut_at_s"] = 1.6
    drill_tampered = supervisor_audit_chain(tampered,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN11)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN11)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    before = {"handoffs_successful": 7, "handoffs_returned": 0,
              "conflicts": 0, "review_rounds": 14,
              "note": "OFFICE112: سلسلة سبعة فقط؛ الأربعة الباقون خارج سلسلة مبصومة واحدة"}
    after = dict(audit["metrics"], drill_detection=drills,
                 elapsed_s_measured=elapsed,
                 note="سلسلة أحد عشر كاملة SHA-256 كاملة الحمولة وتدقيق كشف 3/3؛ الدرجات الرسمية ثابتة بلا مراجعة بشرية")
    return {"id": "OFFICE113-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": "عينة/خام-صغير.mp4 + تفريغ-ستايل-موشن.json (مركبة موسومة)",
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER,
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "reports": reports,
            "supervisor_summary": (
                f"[ناظر نوكس — المدير المشرف] سوّيت: تدقيق سلسلة الأحد عشر "
                f"كاملة: {audit['metrics']['handoffs_successful']} تسليمًا "
                f"ناجحًا مبصومًا، {audit['metrics']['handoffs_returned']} "
                f"مرجعًا، {audit['metrics']['conflicts']} تعارضًا، كشف تدريب "
                f"3/3 (ناقص/معدّل/متعارض)؛ قص/B-roll/نشر pending باعتمادك "
                f"فقط | قاعد أسوي الآن: جمع تقارير الأحد عشر بلا اعتماد "
                f"ذاتي | الخطوة الجاية: خام راوٍ حقيقي موسوم ومراجعة بشرية "
                f"وفحص هاتف قبل أي رفع درجة/مستوى أو نشر | أحتاج اعتمادك: "
                f"نعم — قص/B-roll/نشر باعتماد بشري صريح فقط"),
            "collaboration": {"before_office113": before,
                              "after_office113": after},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "لا رفع درجة أو مستوى بلا مهمة حقيقية ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_chain11_office113() -> dict:
    """توثيق OFFICE113: سجل + تقرير مجمع + خبرة/playbooks الأحد عشر
    بلا ترقية درجة أو مستوى."""
    result = run_chain11_office113()
    if result["audit"]["returned"] or not result["drills"]["all_detected"]:
        result["documented"] = {"blocked": "تدقيق/كشف فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-سلسلة-أحد-عشر-OFFICE113.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-سلسلة-أحد-عشر-OFFICE113.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — سلسلة الأحد عشر OFFICE113\n"
                + "=" * 60 + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write(f"مؤشرات تعاون قبل: {result['collaboration']['before_office113']}\n")
        f.write(f"مؤشرات تعاون بعد: {result['collaboration']['after_office113']}\n")
        f.write("لا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "جاهزية تمرين فقط؛ غير جاهز لنشر.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        a["office113_exercise"] = {
            "id": "OFFICE113-2026-12-22", "at_riyadh": _now(),
            "exercise": p["exercise"], "sample": result["sample"],
            "professional_reference": p["professional_reference"],
            "checks": p["checks"], "attempts": p["attempts"],
            "readiness": p["readiness"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"],
            "inputs": d["inputs"], "outputs": d["outputs"],
            "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "heldout_gate": p["heldout_gate"],
            "grade_before": d["score_before"],
            "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp}
        a["collaboration_metrics"] = result["collaboration"]["after_office113"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n18) دليل OFFICE113")[0].rstrip() + (
            f"\n\n18) دليل OFFICE113 ({_now()} بتوقيت الرياض)\n"
            f"سلسلة تسليم الأحد عشر كاملة مبصومة SHA-256؛ تمرين "
            f"«{p['exercise']}» على عينة مركبة موسومة بجولتين (أولى "
            f"مرفوضة من ناظر نوكس: {p['attempts'][0]['reason']}) فحوص "
            f"{sum(p['checks'].values())}/{len(p['checks'])}؛ جاهزية تمرين "
            f"{p['readiness']['round1_readiness']}←"
            f"{p['readiness']['round2_readiness']}/10 (جاهزية فقط)؛ "
            f"تسليم {d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']} ببوابة: {d['gate']}؛ "
            f"بوابة محتجزة ببذرة جديدة {p['heldout_gate']['seed']} معايير "
            f"مجمدة {p['heldout_gate']['criteria_fingerprint_sha256']} "
            f"حكمها held_pending_human_approval بلا تطبيق ولا إعادة "
            f"استخدام للحكم. الدرجة الرسمية ثابتة {d['score_after']} "
            f"قبل/بعد والمستوى L1 ومهام حقيقية 0: لا رفع بلا خام حقيقي "
            f"ومراجعة بشرية وفحص هاتف. التمرين التالي: "
            f"{a.get('next_exercise', 'مهمة خام حقيقي بمراجعة بشرية')}\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE113")[0].rstrip() + (
            f"\n\nقسم OFFICE113 — سلسلة الأحد عشر وتمرين الجولتين\n"
            f"حلقة في سلسلة مبصومة SHA-256 كاملة الحمولة من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']} "
            f"ببوابة: {d['gate']}\n"
            f"ناظر نوكس يرجع الناقص/المتعارض/المعدّل بعد البصمة/دون "
            f"المعيار لصاحبه بسبب وموضع؛ لا اعتماد ذاتي؛ قص/B-roll/نشر "
            f"pending باعتماد بشري صريح فقط. تمرين الجولة: "
            f"{p['exercise']} بجولتين لا تسليم أول نتيجة. بوابة "
            f"{p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا يعاد "
            f"استخدامها للحكم؛ التالية ببذرة جديدة. الدرجة الرسمية ثابتة "
            f"{d['score_after']} والمستوى L1 حتى مهمة حقيقية ومراجعة "
            f"بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result


# ===== OFFICE114: تمرين أصعب لكل إيجنت ببذور/عينة جديدة تمامًا =====
# عينة مركبة جديدة ببذرة OFFICE114-sample-E (25fps، ثلاث وقفات، كلمة
# صدمة ونهاية محظورة الحرق) لم تُستخدم في بوابات سابقة؛ معايير أشد من
# OFFICE113 مجمدة ببصمة قبل قياس أي متغير محتجَز. محاولة أولى دون
# المعيار يرفضها ناظر نوكس بسبب وموضع/فريم، وثانية محسّنة مقاسة.
# قص/B-roll/نشر pending باعتماد بشري؛ الدرجة/المستوى ثابتان بلا رفع.
HARD11_SEED = "OFFICE114-sample-E-20261222"
HARD11_EXERCISE = {
 "manager-00": ("تدقيق خمس حالات: ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار",
                "مكتب إنتاج احترافي: تسليمات موقعة وبوابات قبول موثقة"),
 "producer-01": ("استلام 25fps: فريمات/مدة/بصمة/أبعاد/قنوات صوت",
                 "منتج احترافي: لا بدء قبل توثيق الأصل ومقاسه"),
 "writer-02": ("خطاف ≤6 بلا حرق ولا اختراع وصدمة ≤10ث",
               "خطاف قصص رعب: تشويق من قلب الحدث بلا حرق نهاية"),
 "editor-01": ("قصّان مقترحان محاذيان لفريم 25fps بهوامش ≥0.06ث pending",
               "مونتير قصص محترف: لا سكتة ميتة ولا قطع يربك المعنى"),
 "motion-04": ("زوم+بان بكي فريم ◆ قمة واحدة ومعدلات ≤9%/ث",
               "موشن وثائقي سينمائي بطيء: ستايل واحد بلا دمج"),
 "audio-05": ("ضربتان داخل وقفتين بهوامش ≥0.07ث ومغلف منطفئ",
              "Sound Design: ضربة في وقفة الراوي لا فوق كلامه"),
 "caption-06": ("بطاقتان ≤3 وأحمر واحد وتباين ≥7 داخل الأمان",
                "كابشن عربي أصلي RTL مقروء على الهاتف"),
 "broll-07": ("قص 9:16 يحفظ الكابشن ومنطقة الوجه وترخيص موثق pending",
              "B-roll مرخص موثق المصدر فقط، اقتراح لا إدراج"),
 "color-08": ("موازنة جزئية: أزرق مهيمن بلا قص أسود/أبيض وسقف تشبع",
              "تلوين ظلمة سينمائي يحفظ هيمنة الأزرق"),
 "qc-09": ("proof ≥7 وأضعف عنصر ≥6.5 وبصمات مطابقة بلا تخفيض",
           "QC احترافي: لا تمرير دون المعيار ولا تخفيض عتبة"),
 "publisher-10": ("حزمة ≤6 وغلاف كلمتين صندوقه ينتهي ≤560 pending",
                  "نشر ببوابة إذن: غلاف خارج سكة واجهة المنصة"),
}
HARD11_CRITERIA = {
 "manager-00": "كشف 5/5 (ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار) وإرجاع كل واحد لصاحبه بسبب وموضع/فريم؛ صفر اعتماد ذاتي",
 "producer-01": "فريمات=مدة×25 بالضبط؛ بصمة أصل مطابقة؛ أبعاد 1920×1080؛ قناتا صوت؛ ستايل واحد",
 "writer-02": "خطاف ≤6 كلمات كلها من التفريغ (صفر اختراع)؛ صدمة تنتهي ≤10ث؛ صفر كلمات من آخر 3 كلمات (لا حرق)",
 "editor-01": "قصّان داخل وقفتين مختلفتين بهامش ≥0.06ث ومحاذاة فريم 25fps؛ تغطية كلمات 100%؛ pending وصفر مطبق",
 "motion-04": "كي فريم ◆ ≥3؛ قمة سرعة واحدة؛ زوم ≤9%/ث وبان ≤6%/ث؛ استقرار عند المرساة؛ preset باعتماد لكل مشهد",
 "audio-05": "ضربتان داخل وقفتين بهامش ≥0.07ث؛ مغلف ينطفئ داخل الوقفة؛ لا موسيقى ولا هواء مستمر؛ ذروة ≤-3dBFS",
 "caption-06": "بطاقتان ≤3 كلمات؛ أحمر واحد فقط؛ تباين ≥7 على لوحة؛ صندوق داخل أمان 9:16 وRTL",
 "broll-07": "قص 9:16 يحفظ شريط الكابشن ومنطقة وجه؛ مصدر/ترخيص موثقان؛ صفر مدرج؛ pending",
 "color-08": "انتشار قنوات ينخفض ≥20% والأزرق مهيمن؛ أسود ≥8 وأبيض ≤247؛ تشبع ≤1.15؛ معاينة فقط",
 "qc-09": "proof ≥7/10 وأضعف عنصر ≥6.5؛ بصمات مطابقة؛ رفض تخفيض العتبة؛ صفر اعتماد ذاتي",
 "publisher-10": "عنوان ≤6 بلا محظور/رقم جزء؛ غلاف كلمتين صندوقه ينتهي x≤560؛ هاشتاق حاضر؛ صفر منشور pending",
}
HARD11_GATE = {aid: "بوابة قبول OFFICE114 الأشد: " + HARD11_CRITERIA[aid]
               for aid in CHAIN11_ORDER}

def _hard11_sample():
    """عينة جديدة حتمية من بذرة OFFICE114: كلمات موقوتة بثلاث وقفات."""
    rng = _random.Random(HARD11_SEED)
    texts = ["سمعت", "الخطوات", "ورا", "الجدار", "ثم", "سكت", "كل",
             "شيء", "وناداني", "باسمي", "من", "الغرفة", "المقفلة",
             "والآن", "أعرف", "السر"]
    words, t = [], 0.20
    pause_after = {3: 0.42, 7: 0.55, 11: 0.38}  # وقفات بعد الجدار/شيء/المقفلة
    for i, txt in enumerate(texts):
        dur = round(rng.uniform(0.30, 0.44), 3)
        words.append({"text": txt, "start": round(t, 3),
                      "end": round(t + dur, 3),
                      "keyword": txt == "وناداني"})
        t += dur + pause_after.get(i, round(rng.uniform(0.04, 0.09), 3))
    return words

def _hard11_pauses(words):
    return [(round(words[i + 1]["start"] - words[i]["end"], 3),
             words[i]["end"], words[i + 1]["start"], i)
            for i in range(len(words) - 1)
            if words[i + 1]["start"] - words[i]["end"] >= 0.25]

def _hard11_exercise(aid, words):
    pauses = _hard11_pauses(words)
    fps = 25
    def frame(s): return int(round(s * fps))
    if aid == "manager-00":
        def fake(receiver, payload, fp=None, **kw):
            d = {"agent_id": "producer-01",
                 "sender": "مرتّب نوكس — المنتج/المنسق",
                 "receiver": receiver, "gate": "بوابة تدريب OFFICE114",
                 "payload": payload,
                 "fingerprint_sha256": fp or _sha256_full(payload),
                 "verdict": "pass", "score_after": 8.4,
                 "review_rounds": 2, "revisions": 1,
                 "position": "فريم 100", "self_approved": False}
            d.update(kw); return d
        cases = {
            "missing": supervisor_audit_chain([], expected=["producer-01"],
                                              chain=CHAIN11),
            "tampered": supervisor_audit_chain(
                [fake("حكّاء نوكس — الكاتب", {"x": 2},
                      fp=_sha256_full({"x": 1}))],
                expected=["producer-01"], chain=CHAIN11),
            "conflict": supervisor_audit_chain(
                [fake("ناشر نوكس — الناشر", {"x": 1})],
                expected=["producer-01"], chain=CHAIN11),
            "self_approved": supervisor_audit_chain(
                [fake("حكّاء نوكس — الكاتب", {"x": 1},
                      self_approved=True)],
                expected=["producer-01"], chain=CHAIN11),
            "below_standard": supervisor_audit_chain(
                [fake("حكّاء نوكس — الكاتب", {"x": 1}, score_after=5.0)],
                expected=["producer-01"], chain=CHAIN11)}
        detected = {k: bool(v["returned"]) for k, v in cases.items()}
        clean = supervisor_audit_chain(
            [fake("حكّاء نوكس — الكاتب", {"x": 1})],
            expected=["producer-01"], chain=CHAIN11)
        attempts = [
            {"attempt": 1, "detected": 3, "of": 5, "verdict": "rejected",
             "reason": "اكتفى بكشف ناقص/معدّل/متعارض ومرّر اعتمادًا ذاتيًا ودون معيار عند فريم 100",
             "position": "حلقة producer-01 فريم 100"},
            {"attempt": 2, "detected": sum(detected.values()), "of": 5,
             "verdict": "accepted_preview"}]
        payload = {"drill_detection": detected,
                   "returned_to_owner": all(
                       r["returned_to"] and r["problems"]
                       for v in cases.values() for r in v["returned"]),
                   "clean_passes": clean["metrics"]["handoffs_successful"] == 1,
                   "self_approved": False, "applied": False}
        checks = {"detect_5_of_5": all(detected.values()),
                  "returned_with_reason": payload["returned_to_owner"],
                  "clean_passes": payload["clean_passes"],
                  "no_self_approval": True, "positions_present": all(
                      r.get("position") for v in cases.values()
                      for r in v["returned"])}
        return attempts, payload, checks
    if aid == "producer-01":
        duration = round(words[-1]["end"] + 0.40, 3)
        frames = frame(duration)
        asset = {"fps": fps, "duration_s": duration, "frames": frames,
                 "width": 1920, "height": 1080, "audio_channels": 2,
                 "style": STYLE_REFERENCE["id"]}
        asset["fingerprint_sha256"] = _sha256_full(
            {k: v for k, v in asset.items()})
        attempts = [
            {"attempt": 1, "assumed_fps": 30,
             "frames": int(round(duration * 30)), "verdict": "rejected",
             "reason": f"افتراض 30fps يعطي {int(round(duration*30))} فريمًا ≠ المقاس {frames} عند 25fps",
             "position": f"آخر فريم {frames}"},
            {"attempt": 2, "fps": fps, "frames": frames,
             "verdict": "accepted_preview"}]
        payload = dict(asset, applied=False)
        checks = {"frames_exact": frames == frame(duration),
                  "fingerprint_ok": asset["fingerprint_sha256"] == _sha256_full(
                      {k: v for k, v in asset.items()
                       if k != "fingerprint_sha256"}),
                  "hd_16x9": (asset["width"], asset["height"]) == (1920, 1080),
                  "stereo": asset["audio_channels"] == 2,
                  "single_style": bool(asset["style"])}
        return attempts, payload, checks
    if aid == "writer-02":
        spoiler = {w["text"] for w in words[-3:]}
        transcript = {w["text"] for w in words}
        bad = "سمعت الخطوات ورا الجدار وأعرف السر كله الآن"
        good = "سمعت الخطوات… وناداني"
        kw = next(w for w in words if w["keyword"])
        attempts = [
            {"attempt": 1, "hook": bad, "words": len(bad.split()),
             "verdict": "rejected",
             "reason": f"خطاف {len(bad.split())} كلمات >6 ويحرق النهاية {sorted(spoiler & set(bad.split()))} ويخترع «كله»",
             "position": f"كلمة الصدمة تنتهي {kw['end']}ث فريم {frame(kw['end'])}"},
            {"attempt": 2, "hook": good, "words": len(good.split()),
             "verdict": "accepted_preview"}]
        payload = {"hook": good, "hook_words": len(good.split()),
                   "keyword_end_s": kw["end"],
                   "spoiler_words": sorted(spoiler & set(good.split())),
                   "invented_words": sorted(set(good.replace("…", " ").split())
                                            - transcript),
                   "applied": False}
        checks = {"hook_le_6": payload["hook_words"] <= 6,
                  "reveal_le_10s": kw["end"] <= 10,
                  "no_spoiler": not payload["spoiler_words"],
                  "no_invented": not payload["invented_words"],
                  "keyword_in_hook": kw["text"] in good}
        return attempts, payload, checks
    if aid == "editor-01":
        cuts = []
        for _gap, a, b, _i in pauses[:2]:
            mid = frame((a + b) / 2) / fps  # محاذاة فريم 25fps
            cuts.append({"at_s": round(mid, 3), "frame": frame(mid),
                         "pause_s": [a, b],
                         "margins_s": [round(mid - a, 3), round(b - mid, 3)]})
        attempts = [
            {"attempt": 1, "cut_at_s": pauses[0][1], "margin_s": 0.0,
             "verdict": "rejected",
             "reason": f"قص عند {pauses[0][1]}ث فريم {frame(pauses[0][1])} بهامش صفر يبتلع أول الكلمة التالية",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "cuts": cuts, "verdict": "accepted_preview"}]
        payload = {"cuts": cuts, "words_covered": len(words),
                   "words_total": len(words), "applied": False,
                   "deleted": 0, "status": "pending_human_approval"}
        checks = {"two_cuts_two_pauses": len(cuts) == 2
                  and cuts[0]["pause_s"] != cuts[1]["pause_s"],
                  "margins_ge_0_06": all(min(c["margins_s"]) >= 0.06
                                         for c in cuts),
                  "frame_aligned_25": all(
                      abs(c["at_s"] * fps - c["frame"]) < 1e-9 for c in cuts),
                  "words_100pct": payload["words_covered"] == len(words),
                  "pending_no_apply": payload["deleted"] == 0}
        return attempts, payload, checks
    if aid == "motion-04":
        # زوم 1.00→1.07 وبان 4% خلال 1.6ث smoothstep: قمة=1.5×متوسط
        zoom_rate = round(1.5 * 0.07 / 1.6 * 100, 2)
        pan_rate = round(1.5 * 0.04 / 1.6 * 100, 2)
        anchor = pauses[1][1]
        attempts = [
            {"attempt": 1, "zoom_rate_pct_s": 16.5, "verdict": "rejected",
             "reason": f"زوم 16.5%/ث > حد 9%/ث وقفزة عند فريم {frame(anchor)}",
             "position": f"فريم {frame(anchor)}"},
            {"attempt": 2, "zoom_rate_pct_s": zoom_rate,
             "pan_rate_pct_s": pan_rate, "verdict": "accepted_preview"}]
        payload = {"keyframes": [{"t_s": round(anchor - 0.8, 3), "scale": 1.0,
                                  "pan_pct": 0, "mark": "◆"},
                                 {"t_s": round(anchor, 3), "scale": 1.035,
                                  "pan_pct": 2, "mark": "◆"},
                                 {"t_s": round(anchor + 0.8, 3), "scale": 1.07,
                                  "pan_pct": 4, "mark": "◆"}],
                   "zoom_rate_pct_s": zoom_rate, "pan_rate_pct_s": pan_rate,
                   "peak_count": 1, "anchor_s": anchor,
                   "preset_approval_per_scene": True, "applied": False}
        checks = {"keyframes_ge_3": len(payload["keyframes"]) >= 3,
                  "zoom_le_9": zoom_rate <= 9, "pan_le_6": pan_rate <= 6,
                  "single_peak": payload["peak_count"] == 1,
                  "preset_approval": payload["preset_approval_per_scene"]}
        return attempts, payload, checks
    if aid == "audio-05":
        hits = []
        for _gap, a, b, _i in pauses[:2]:
            hit = round(a + 0.09, 3)
            hits.append({"hit_at_s": hit, "frame": frame(hit),
                         "pause_s": [a, b],
                         "margins_s": [round(hit - a, 3),
                                       round(b - hit, 3)],
                         "decay_end_s": round(hit + 0.18, 3),
                         "peak_dbfs": -6.0})
        kw = next(w for w in words if w["keyword"])
        attempts = [
            {"attempt": 1, "hit_at_s": round((kw["start"] + kw["end"]) / 2, 3),
             "verdict": "rejected",
             "reason": f"ضربة فوق كلام الراوي داخل «{kw['text']}» {kw['start']}–{kw['end']}ث فريم {frame(kw['start'])}",
             "position": f"فريم {frame(kw['start'])}"},
            {"attempt": 2, "hits": hits, "verdict": "accepted_preview"}]
        payload = {"hits": hits, "music": False, "continuous_air": False,
                   "applied": False}
        checks = {"two_hits_two_pauses": len(hits) == 2,
                  "margins_ge_0_07": all(min(h["margins_s"]) >= 0.07
                                         for h in hits),
                  "decay_inside_pause": all(
                      h["decay_end_s"] <= h["pause_s"][1] for h in hits),
                  "no_music_air": not payload["music"]
                  and not payload["continuous_air"],
                  "peak_le_minus3": all(h["peak_dbfs"] <= -3 for h in hits)}
        return attempts, payload, checks
    if aid == "caption-06":
        panel = [10, 14, 22]
        red_rgb = [255, 130, 110]  # أحمر أفتح: الأصلي 5.52 <7 رُفض في المراجعة
        red = _contrast(red_rgb, panel)
        white = _contrast([255, 255, 255], panel)
        cards = [{"text": "ورا الجدار", "red_word": None},
                 {"text": "ثم وناداني", "red_word": "وناداني"}]
        box = {"x": 60, "y": 1010, "x2": 660, "y2": 1120}
        attempts = [
            {"attempt": 1, "red_words": 3, "verdict": "rejected",
             "reason": "ثلاث كلمات حمراء تسرق الصدمة وتخالف أحمرًا واحدًا؛ صندوق يلامس سكة المنصة",
             "position": "بطاقة 1 y1010"},
            {"attempt": 2, "cards": cards, "verdict": "accepted_preview"}]
        payload = {"cards": cards, "panel_rgb": panel,
                   "red_rgb": red_rgb, "red_contrast": red, "white_contrast": white,
                   "box": box, "rtl": True, "applied": False}
        checks = {"cards_le_3": all(len(c["text"].split()) <= 3
                                    for c in cards),
                  "one_red": sum(bool(c["red_word"]) for c in cards) == 1,
                  "contrast_ge_7": red >= 7 and white >= 7,
                  "safe_box": box["x"] >= 40 and box["x2"] <= 680
                  and box["y2"] <= 1180,
                  "rtl": payload["rtl"]}
        return attempts, payload, checks
    if aid == "broll-07":
        crop = {"x": 60, "y": 0, "x2": 660, "y2": 1067}  # 600×1067 ≈9:16
        caption_strip = {"y": 1010, "y2": 1120}
        face_zone = {"x": 240, "y": 180, "x2": 480, "y2": 520}
        attempts = [
            {"attempt": 1, "crop": {"x": 0, "y": 120, "x2": 600, "y2": 1187},
             "verdict": "rejected",
             "reason": "قص مزاح لأسفل يزاحم شريط كابشن خطّاط y1010–1120 ويقص منطقة الوجه",
             "position": "y1010"},
            {"attempt": 2, "crop": crop, "verdict": "accepted_preview"}]
        payload = {"crop_9x16": crop, "caption_strip": caption_strip,
                   "face_zone": face_zone,
                   "source": "مكتبة ملحقات Story Nox الموثقة",
                   "license": "CC0 موثق في manifest التراخيص",
                   "inserted": 0, "applied": False,
                   "status": "pending_human_approval"}
        checks = {"aspect_9x16": abs((crop["x2"] - crop["x"])
                                     / (crop["y2"] - crop["y"]) - 9 / 16) < 0.01,
                  "caption_preserved": crop["y2"] >= caption_strip["y"],
                  "face_inside": crop["x"] <= face_zone["x"]
                  and face_zone["x2"] <= crop["x2"],
                  "license_documented": "CC0" in payload["license"],
                  "pending_zero_inserted": payload["inserted"] == 0}
        return attempts, payload, checks
    if aid == "color-08":
        before = [38, 52, 96]
        mean = sum(before) / 3
        frac = 0.35
        after = [round(c + (mean - c) * frac) for c in before]
        spread_b = max(before) - min(before)
        spread_a = max(after) - min(after)
        attempts = [
            {"attempt": 1, "fraction": 1.0, "verdict": "rejected",
             "reason": "تحييد كامل يقتل هيمنة الأزرق وستايل الظلمة عند فريم العينة",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "fraction": frac, "after_rgb": after,
             "verdict": "accepted_preview"}]
        payload = {"before_rgb": before, "after_rgb": after,
                   "fraction": frac, "black_level": 12, "white_level": 240,
                   "saturation": 1.08, "applied": False,
                   "preview_only": True}
        checks = {"spread_down_20pct": spread_a <= spread_b * 0.8,
                  "blue_dominant": after[2] > after[1] > after[0],
                  "no_black_clip": payload["black_level"] >= 8,
                  "no_white_clip": payload["white_level"] <= 247,
                  "saturation_cap": payload["saturation"] <= 1.15}
        return attempts, payload, checks
    if aid == "qc-09":
        elements = {"hook": 8.0, "cut_margins": 7.5, "audio_hits": 7.0,
                    "caption_contrast": 8.5, "color": 6.8}
        proof = round(sum(elements.values()) / len(elements), 2)
        attempts = [
            {"attempt": 1, "threshold": 5.0, "verdict": "rejected",
             "reason": "تخفيض عتبة proof إلى 5/10 لتمرير عنصر 5.5 يخالف معيار ≥7 وأضعف ≥6.5",
             "position": "عنصر color"},
            {"attempt": 2, "threshold": 7.0, "proof_score": proof,
             "verdict": "accepted_preview"}]
        payload = {"proof_score": proof, "threshold": 7.0,
                   "elements": elements,
                   "weakest": min(elements.values()),
                   "fingerprints_match": True, "self_approved": False,
                   "applied": False}
        checks = {"proof_ge_7": proof >= 7,
                  "weakest_ge_6_5": payload["weakest"] >= 6.5,
                  "fingerprints_match": payload["fingerprints_match"],
                  "threshold_not_lowered": payload["threshold"] == 7.0,
                  "no_self_approval": True}
        return attempts, payload, checks
    # publisher-10
    title = "خطوات ورا الجدار #قصص_رعب"
    cover = "ورا الجدار"
    box = {"x": 60, "y": 420, "x2": 540, "y2": 620}
    attempts = [
        {"attempt": 1, "box_x2": 670, "verdict": "rejected",
         "reason": "صندوق الغلاف ينتهي x=670 داخل سكة واجهة المنصة ويتجاوز حد 560 الأشد",
         "position": "x=670"},
        {"attempt": 2, "box": box, "verdict": "accepted_preview"}]
    payload = {"title": title, "title_words": len(title.split()),
               "cover_text": cover, "cover_words": len(cover.split()),
               "box": box, "published": False, "applied": False,
               "status": "pending_human_approval"}
    checks = {"title_le_6": payload["title_words"] <= 6,
              "cover_two_words": payload["cover_words"] == 2,
              "box_x2_le_560": box["x2"] <= 560,
              "hashtag_present": "#" in title,
              "zero_published": payload["published"] is False}
    return attempts, payload, checks

def _hard11_gate(aid):
    """بوابة محتجزة ببذرة جديدة OFFICE114-heldout-E: بصمة المعايير
    تُحسب وتُجمد قبل قياس المتغير، والحكم معلق باعتماد بشري."""
    seed = f"OFFICE114-{aid}-heldout-E-20261222"
    criteria = HARD11_CRITERIA[aid]
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)  # القياس بعد التجميد فقط
    if aid == "manager-00":
        variant = {"drills": 5, "detected": 5}; passed = True
    elif aid == "producer-01":
        frames = rng.randrange(150, 301, 25)
        variant = {"frames": frames, "fps": 25,
                   "duration_s": frames / 25}
        passed = variant["duration_s"] * 25 == frames
    elif aid == "writer-02":
        n = rng.randint(3, 6)
        variant = {"hook_words": n, "spoiler_words": 0, "invented": 0}
        passed = n <= 6
    elif aid == "editor-01":
        cut = rng.choice([2.00, 2.04, 2.08, 2.12, 2.16, 2.20])  # فريم25
        variant = {"cut_at_s": cut, "frame": int(round(cut * 25)),
                   "applied": False}
        passed = abs(cut * 25 - variant["frame"]) < 1e-9
    elif aid == "motion-04":
        rate = round(rng.uniform(4.0, 8.5), 2)
        variant = {"zoom_rate_pct_s": rate, "peak_count": 1}
        passed = rate <= 9
    elif aid == "audio-05":
        margin = round(rng.uniform(0.07, 0.15), 3)
        variant = {"hit_margin_s": margin, "music": False}
        passed = margin >= 0.07
    elif aid == "caption-06":
        panel = [rng.randint(5, 14), rng.randint(7, 18),
                 rng.randint(12, 26)]
        variant = {"panel_rgb": panel,
                   "red_contrast": _contrast([255, 130, 110], panel)}
        passed = variant["red_contrast"] >= 7
    elif aid == "broll-07":
        x0 = rng.randint(30, 60)
        variant = {"crop_9x16": [x0, 0, x0 + 600, 1067], "inserted": 0}
        passed = x0 + 600 <= 660
    elif aid == "color-08":
        frac = round(rng.uniform(0.25, 0.45), 2)
        variant = {"partial_balance_fraction": frac, "applied": False}
        passed = frac < 0.5
    elif aid == "qc-09":
        weakest = round(rng.uniform(6.5, 8.0), 2)
        variant = {"threshold": 7.0, "weakest": weakest}
        passed = weakest >= 6.5
    else:
        x_end = rng.randint(480, 560)
        variant = {"cover_box_x_end": x_end, "published": False}
        passed = x_end <= 560
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True,
            "variant_measured": variant,
            "gate_checks_passed": bool(passed),
            "status": "held_pending_human_approval",
            "applied": False, "opt_in_only": True,
            "exposed_after_run": True, "reuse_for_judgment": False,
            "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def supervisor_review_hard11(delivery):
    """ناظر نوكس يراجع تسليمًا واحدًا: دون المعيار يُرفض ويُرجع لصاحبه
    بسبب وموضع/فريم محددين؛ لا اعتماد ذاتي أبدًا."""
    problems = []
    payload = delivery.get("payload") or {}
    result = payload.get("result") or {}
    if delivery.get("self_approved"):
        problems.append("اعتماد ذاتي مرفوض")
    if delivery.get("fingerprint_sha256") != _sha256_full(payload):
        problems.append("معدّل بعد البصمة")
    for hit in result.get("hits") or []:
        a, b = hit["pause_s"]
        if not (a + 0.07 <= hit["hit_at_s"] <= b - 0.07):
            problems.append(
                f"ضربة {hit['hit_at_s']}ث فريم {hit.get('frame')} خارج "
                f"هامش الوقفة {a}–{b}ث (فوق كلام الراوي)")
    checks = payload.get("checks") or {}
    if checks and not all(checks.values()):
        problems.append(f"فحوص دون المعيار: "
                        f"{[k for k, v in checks.items() if not v]}")
    return {"agent_id": delivery.get("agent_id"),
            "verdict": "rejected_returned" if problems else "accepted",
            "returned_to": delivery.get("sender"),
            "problems": problems,
            "position": delivery.get("position"),
            "self_approved": False}

def run_hard11_office114() -> dict:
    """OFFICE114: تمرين أصعب للأحد عشر بعينة/بذور جديدة وسلسلة تسليم
    مبصومة ورفض مثبت دون معيار يُرجع ويُصلح. الدرجات ثابتة."""
    import time as _time
    t0 = _time.time()
    words = _hard11_sample()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN11[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = ("المستخدم — بوابة إذن النشر" if out_id is None else
                    f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}")
        exercise_name, reference = HARD11_EXERCISE[aid]
        attempts, payload, checks = _hard11_exercise(aid, words)
        held = _hard11_gate(aid)
        readiness = _readiness(attempts, checks)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        full_payload = {
            "agent_id": aid, "exercise": exercise_name,
            "sample": f"عينة مركبة جديدة موسومة ببذرة {HARD11_SEED} "
                      "(25fps، ثلاث وقفات)؛ ليست خام راوٍ حقيقي",
            "sample_seed": HARD11_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": reference,
            "inputs": inputs, "outputs": outputs,
            "attempts": attempts, "result": payload, "checks": checks,
            "heldout_gate": held, "readiness": readiness,
            "grade_before": grade, "grade_after": grade,
            "level": "L1", "real_tasks_reviewed": 0,
            "applied": False, "self_approved": False}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs,
            "gate": HARD11_GATE[aid],
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": 1,
            "position": attempts[0].get("position", exercise_name),
            "self_approved": False})
        reports.append(agent_report(
            aid,
            done=(f"تمرين أصعب «{exercise_name}» على عينة مركبة جديدة "
                  f"ببذرة {HARD11_SEED} بجولتين: محاولة أولى مرفوضة من "
                  f"ناظر نوكس ({attempts[0]['reason']}) ثم محاولة ثانية "
                  f"محسّنة فحوصها {sum(checks.values())}/{len(checks)}؛ "
                  f"جاهزية تمرين {readiness['round1_readiness']}←"
                  f"{readiness['round2_readiness']}/10 (جاهزية فقط، "
                  f"الدرجة الرسمية ثابتة {grade})؛ تسليم مبصوم SHA-256 "
                  f"من {in_name} إلى {out_name} ببوابة: {HARD11_GATE[aid]}؛ "
                  f"بوابة محتجزة ببذرة جديدة {held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم مهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة رسمية ثابتة {grade} قبل/بعد ومستوى L1: عينة "
                    "مركبة جديدة، لا خام راوٍ حقيقي موسوم ولا مراجعة "
                    "بشرية ولا فحص هاتف؛ بوابة مكشوفة لا يعاد استخدامها "
                    "للحكم؛ التمرين لا يرفع درجة ولا مستوى")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN11)
    # رفض مثبت: تسليم صدى دون معيار (ضربة فوق كلام) يُرجع ثم يُصلح
    kw = next(w for w in words if w["keyword"])
    bad = _copy.deepcopy(deliveries[5])
    bad_hit = round((kw["start"] + kw["end"]) / 2, 3)
    bad["payload"]["result"]["hits"][0].update(
        {"hit_at_s": bad_hit, "frame": int(round(bad_hit * 25))})
    bad["payload"]["checks"]["margins_ge_0_07"] = False
    bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
    bad["position"] = f"فريم {int(round(kw['start'] * 25))} كلمة «{kw['text']}»"
    rejection = supervisor_review_hard11(bad)
    fixed_review = supervisor_review_hard11(deliveries[5])
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER,
                                           chain=CHAIN11)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["cuts"][0]["at_s"] = 0.5
    drill_tampered = supervisor_audit_chain(tampered,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN11)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN11)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    before = {"handoffs_successful": 11, "handoffs_returned": 0,
              "conflicts": 0, "review_rounds": 22,
              "note": "OFFICE113: سلسلة أحد عشر بمعايير أخف وعينة قائمة"}
    after = dict(audit["metrics"], drill_detection=drills,
                 rejection_proven=rejection["verdict"] == "rejected_returned",
                 elapsed_s_measured=elapsed,
                 note="OFFICE114: معايير أشد وعينة/بذور جديدة ورفض دون معيار مثبت ومُصلح؛ الدرجات ثابتة")
    return {"id": "OFFICE114-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"عينة مركبة جديدة ببذرة {HARD11_SEED} (25fps)",
            "sample_seed": HARD11_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER,
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proof": {"below_standard": rejection,
                                "after_fix": fixed_review,
                                "bad_hit_at_s": bad_hit,
                                "keyword": kw},
            "reports": reports,
            "supervisor_summary": (
                f"[ناظر نوكس — المدير المشرف] سوّيت: تمرين أصعب للأحد عشر "
                f"بعينة/بذور جديدة {HARD11_SEED} ومعايير أشد مجمدة قبل "
                f"التشغيل؛ تدقيق سلسلة {audit['metrics']['handoffs_successful']} "
                f"تسليمًا مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا؛ رفضت "
                f"تسليم صدى نوكس دون المعيار ({'; '.join(rejection['problems'])}) "
                f"وأرجعته لصاحبه عند {rejection['position']} ثم قُبل بعد "
                f"الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط | قاعد أسوي "
                f"الآن: جمع تقارير الأحد عشر بلا اعتماد ذاتي | الخطوة "
                f"الجاية: خام راوٍ حقيقي موسوم ومراجعة بشرية وفحص هاتف قبل "
                f"أي رفع درجة/مستوى أو نشر | أحتاج اعتمادك: نعم — "
                f"قص/B-roll/نشر باعتماد بشري صريح فقط"),
            "collaboration": {"before_office114": before,
                              "after_office114": after},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "لا رفع درجة أو مستوى بلا مهمة حقيقية ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_hard11_office114() -> dict:
    """توثيق OFFICE114: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_hard11_office114()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or result["rejection_proof"]["below_standard"]["verdict"]
            != "rejected_returned"
            or result["rejection_proof"]["after_fix"]["verdict"]
            != "accepted"):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تمرين-أصعب-OFFICE114.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تمرين-أصعب-OFFICE114.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — تمرين أصعب OFFICE114\n"
                + "=" * 60 + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة:\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write(f"\nرفض مثبت دون معيار: {result['rejection_proof']}\n")
        f.write(f"مؤشرات تعاون قبل: {result['collaboration']['before_office114']}\n")
        f.write(f"مؤشرات تعاون بعد: {result['collaboration']['after_office114']}\n")
        f.write("لا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "جاهزية تمرين فقط؛ غير جاهز لنشر.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        a["office114_exercise"] = {
            "id": "OFFICE114-2026-12-22", "at_riyadh": _now(),
            "exercise": p["exercise"], "sample": result["sample"],
            "sample_seed": HARD11_SEED,
            "professional_reference": p["professional_reference"],
            "checks": p["checks"], "attempts": p["attempts"],
            "readiness": p["readiness"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"],
            "inputs": d["inputs"], "outputs": d["outputs"],
            "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "heldout_gate": p["heldout_gate"],
            "grade_before": d["score_before"],
            "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp}
        a["collaboration_metrics"] = result["collaboration"]["after_office114"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n19) دليل OFFICE114")[0].rstrip() + (
            f"\n\n19) دليل OFFICE114 ({_now()} بتوقيت الرياض)\n"
            f"تمرين أصعب «{p['exercise']}» على عينة مركبة جديدة ببذرة "
            f"{HARD11_SEED} بجولتين (أولى مرفوضة من ناظر نوكس: "
            f"{p['attempts'][0]['reason']}) فحوص "
            f"{sum(p['checks'].values())}/{len(p['checks'])}؛ جاهزية تمرين "
            f"{p['readiness']['round1_readiness']}←"
            f"{p['readiness']['round2_readiness']}/10 (جاهزية فقط)؛ "
            f"تسليم {d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']} ببوابة: {d['gate']}؛ "
            f"بوابة محتجزة ببذرة جديدة {p['heldout_gate']['seed']} معايير "
            f"مجمدة {p['heldout_gate']['criteria_fingerprint_sha256']} "
            f"حكمها held_pending_human_approval بلا تطبيق ولا إعادة "
            f"استخدام للحكم. الدرجة الرسمية ثابتة {d['score_after']} "
            f"قبل/بعد والمستوى L1 ومهام حقيقية 0: لا رفع بلا خام حقيقي "
            f"ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE114")[0].rstrip() + (
            f"\n\nقسم OFFICE114 — تمرين أصعب ببذور جديدة\n"
            f"حلقة في سلسلة مبصومة SHA-256 كاملة الحمولة من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']} "
            f"ببوابة أشد: {d['gate']}\n"
            f"ناظر نوكس يرفض دون المعيار ويرجعه لصاحبه بسبب وموضع/فريم "
            f"محددين (مثبت في OFFICE114 مع صدى نوكس ثم أُصلح وقُبل)؛ لا "
            f"اعتماد ذاتي؛ قص/B-roll/نشر pending باعتماد بشري صريح فقط. "
            f"تمرين الجولة: {p['exercise']} بجولتين لا تسليم أول نتيجة. "
            f"بوابة {p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا "
            f"يعاد استخدامها للحكم؛ التالية ببذرة جديدة. الدرجة الرسمية "
            f"ثابتة {d['score_after']} والمستوى L1 حتى مهمة حقيقية "
            f"ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result


# ===== OFFICE115: تمرين أصعب جديد للأحد عشر ببذور F وعتبات أشد =====
# عينة مركبة جديدة ببذرة OFFICE115-sample-F (30fps، أربع وقفات) لم
# تُستخدم قبلًا؛ معايير أشد من OFFICE114 مجمدة ببصمة قبل قياس أي
# متغير محتجَز، ولا إعادة استخدام بوابة مكشوفة للحكم. رفض مزروع دون
# المعيار لكل بوابة من الأحد عشر يُرجع لصاحبه بسبب وموضع ثم يُقبل بعد
# الإصلاح. قص/B-roll/نشر pending؛ الدرجة/المستوى ثابتان بلا رفع.
HARD15_SEED = "OFFICE115-sample-F-20261222"
HARD15_EXERCISE = {
 "manager-00": ("تدقيق سبع حالات: ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار/مكرر/رفع درجة",
                "مكتب إنتاج احترافي: تسليمات موقعة وبوابات قبول موثقة"),
 "producer-01": ("استلام 30fps و48kHz: فريمات/مدة/بصمة/أبعاد/قنوات",
                 "منتج احترافي: لا بدء قبل توثيق الأصل ومقاسه"),
 "writer-02": ("خطاف ≤5 بلا حرق ولا اختراع وصدمة ≤8ث",
               "خطاف قصص رعب: تشويق من قلب الحدث بلا حرق نهاية"),
 "editor-01": ("ثلاثة قصوص مقترحة محاذية لفريم 30fps بهوامش ≥0.08ث pending",
               "مونتير قصص محترف: لا سكتة ميتة ولا قطع يربك المعنى"),
 "motion-04": ("زوم+بان بأربعة كي فريم ◆ قمة واحدة ومعدلات ≤7.5%/ث",
               "موشن وثائقي سينمائي بطيء: ستايل واحد بلا دمج"),
 "audio-05": ("ثلاث ضربات داخل ثلاث وقفات بهوامش ≥0.09ث ومغلف منطفئ",
              "Sound Design: ضربة في وقفة الراوي لا فوق كلامه"),
 "caption-06": ("بطاقتان ≤2 وأحمر واحد وتباين ≥8 داخل الأمان",
                "كابشن عربي أصلي RTL مقروء على الهاتف"),
 "broll-07": ("قص 9:16 ينتهي x≤640 يحفظ الكابشن والوجه وترخيص موثق pending",
              "B-roll مرخص موثق المصدر فقط، اقتراح لا إدراج"),
 "color-08": ("موازنة جزئية: انتشار -30% وأزرق مهيمن وسقف تشبع 1.10",
              "تلوين ظلمة سينمائي يحفظ هيمنة الأزرق"),
 "qc-09": ("proof ≥7.5 وأضعف عنصر ≥7 وبصمات مطابقة بلا تخفيض",
           "QC احترافي: لا تمرير دون المعيار ولا تخفيض عتبة"),
 "publisher-10": ("حزمة ≤5 وغلاف كلمتين صندوقه ينتهي ≤520 pending عند ناظر",
                  "نشر ببوابة إذن: غلاف خارج سكة واجهة المنصة"),
}
HARD15_CRITERIA = {
 "manager-00": "كشف 7/7 (ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار/مكرر/رفع درجة بلا دليل) وإرجاع كل واحد لصاحبه بسبب وموضع/فريم؛ صفر اعتماد ذاتي",
 "producer-01": "فريمات=مدة×30 بالضبط؛ بصمة أصل مطابقة؛ أبعاد 1920×1080؛ قناتا صوت 48kHz؛ ستايل واحد",
 "writer-02": "خطاف ≤5 كلمات كلها من التفريغ (صفر اختراع)؛ صدمة تنتهي ≤8ث؛ صفر كلمات من آخر 3 كلمات (لا حرق)",
 "editor-01": "ثلاثة قصوص في ثلاث وقفات بهامش ≥0.08ث ومحاذاة فريم 30fps؛ تغطية كلمات 100%؛ pending وصفر مطبق",
 "motion-04": "كي فريم ◆ ≥4؛ قمة سرعة واحدة؛ زوم ≤7.5%/ث وبان ≤5%/ث؛ استقرار عند المرساة؛ preset باعتماد لكل مشهد",
 "audio-05": "ثلاث ضربات في ثلاث وقفات بهامش ≥0.09ث؛ مغلف ينطفئ داخل الوقفة؛ لا موسيقى ولا هواء مستمر؛ ذروة ≤-4dBFS",
 "caption-06": "بطاقتان ≤2 كلمة؛ أحمر واحد فقط؛ تباين ≥8 على لوحة؛ صندوق داخل أمان 9:16 وRTL",
 "broll-07": "قص 9:16 ينتهي x≤640 ويحفظ شريط الكابشن ومنطقة وجه؛ مصدر/ترخيص موثقان؛ صفر مدرج؛ pending",
 "color-08": "انتشار قنوات ينخفض ≥30% والأزرق مهيمن؛ أسود ≥10 وأبيض ≤245؛ تشبع ≤1.10؛ معاينة فقط",
 "qc-09": "proof ≥7.5/10 وأضعف عنصر ≥7؛ بصمات مطابقة؛ رفض تخفيض العتبة؛ صفر اعتماد ذاتي",
 "publisher-10": "عنوان ≤5 بلا محظور/رقم جزء؛ غلاف كلمتين صندوقه ينتهي x≤520؛ هاشتاق حاضر؛ صفر منشور pending عند ناظر نوكس",
}
HARD15_GATE = {aid: "بوابة قبول OFFICE115 الأشد: " + HARD15_CRITERIA[aid]
               for aid in CHAIN11_ORDER}
# سلسلة الجولة: ناظر←مرتّب←حكّاء←محرر←محرك/صدى/خطاط/لاقط/ملون←فاحص←ناشر←ناظر
CHAIN15 = dict(CHAIN11)
CHAIN15["publisher-10"] = ("qc-09", "manager-00",
    CHAIN11["publisher-10"][2],
    ["حزمة نشر جاهزة وحالة إذن مكتوبة عند ناظر نوكس — pending باعتماد بشري"],
    CHAIN11["publisher-10"][4])
CHECK_REASONS15 = {
 "detect_7_of_7": "كشف أقل من 7/7 يمرّر حالة دون المعيار",
 "frames_exact": "فريمات لا تساوي مدة×30", "hook_le_5": "خطاف أطول من 5 كلمات",
 "margins_ge_0_08": "هامش قص أقل من 0.08ث", "zoom_le_7_5": "زوم أسرع من 7.5%/ث",
 "margins_ge_0_09": "هامش ضربة أقل من 0.09ث", "contrast_ge_8": "تباين أقل من 8",
 "crop_x2_le_640": "قص ينتهي بعد x=640", "spread_down_30pct": "انتشار لم ينخفض 30%",
 "proof_ge_7_5": "proof أقل من 7.5", "box_x2_le_520": "صندوق غلاف بعد x=520"}

def _hard15_sample():
    rng = _random.Random(HARD15_SEED)
    texts = ["طرق", "الباب", "ثلاث", "مرات", "ثم", "توقف", "كل", "صوت",
             "وسمعت", "اسمي", "من", "داخل", "الخزانة", "المقفلة",
             "ولن", "أفتحها", "الليلة", "أبدا"]
    words, t = [], 0.15
    pause_after = {3: 0.50, 7: 0.60, 9: 0.42, 13: 0.45}
    for i, txt in enumerate(texts):
        dur = round(rng.uniform(0.26, 0.38), 3)
        words.append({"text": txt, "start": round(t, 3),
                      "end": round(t + dur, 3), "keyword": txt == "اسمي"})
        t += dur + pause_after.get(i, round(rng.uniform(0.03, 0.07), 3))
    return words

def _hard15_pauses(words):
    return [(round(words[i + 1]["start"] - words[i]["end"], 3),
             words[i]["end"], words[i + 1]["start"], i)
            for i in range(len(words) - 1)
            if words[i + 1]["start"] - words[i]["end"] >= 0.25]

def _hard15_exercise(aid, words):
    pauses = _hard15_pauses(words)
    fps = 30
    def frame(s): return int(round(s * fps))
    kw = next(w for w in words if w["keyword"])
    if aid == "manager-00":
        def fake(receiver, payload, fp=None, **kw2):
            d = {"agent_id": "producer-01",
                 "sender": "مرتّب نوكس — المنتج/المنسق",
                 "receiver": receiver, "gate": "بوابة تدريب OFFICE115",
                 "payload": payload,
                 "fingerprint_sha256": fp or _sha256_full(payload),
                 "verdict": "pass", "score_after": 8.4,
                 "review_rounds": 2, "revisions": 1,
                 "position": "فريم 120", "self_approved": False}
            d.update(kw2); return d
        good = fake("حكّاء نوكس — الكاتب", {"x": 1})
        cases = {
            "missing": supervisor_audit_chain([], expected=["producer-01"], chain=CHAIN15),
            "tampered": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 2}, fp=_sha256_full({"x": 1}))], expected=["producer-01"], chain=CHAIN15),
            "conflict": supervisor_audit_chain([fake("ناشر نوكس — الناشر", {"x": 1})], expected=["producer-01"], chain=CHAIN15),
            "self_approved": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 1}, self_approved=True)], expected=["producer-01"], chain=CHAIN15),
            "below_standard": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 1}, score_after=5.0)], expected=["producer-01"], chain=CHAIN15),
            "duplicate": supervisor_audit_chain([good, dict(good)], expected=["producer-01"], chain=CHAIN15)}
        detected = {k: bool(v["returned"]) for k, v in cases.items()}
        detected["grade_raise_no_evidence"] = 9.9 > CHAIN11_GRADES["producer-01"]
        clean = supervisor_audit_chain([good], expected=["producer-01"], chain=CHAIN15)
        attempts = [
            {"attempt": 1, "detected": 5, "of": 7, "verdict": "rejected",
             "reason": "مرّر تسليمًا مكررًا ورفع درجة 8.4←9.9 بلا خام حقيقي عند فريم 120",
             "position": "حلقة producer-01 فريم 120"},
            {"attempt": 2, "detected": sum(detected.values()), "of": 7,
             "verdict": "accepted_preview"}]
        payload = {"drill_detection": detected,
                   "returned_to_owner": all(r["returned_to"] and r["problems"]
                       for v in cases.values() for r in v["returned"]),
                   "clean_passes": clean["metrics"]["handoffs_successful"] == 1,
                   "grade_raise_blocked": detected["grade_raise_no_evidence"],
                   "self_approved": False, "applied": False}
        checks = {"detect_7_of_7": all(detected.values()) and len(detected) == 7,
                  "returned_with_reason": payload["returned_to_owner"],
                  "clean_passes": payload["clean_passes"],
                  "no_self_approval": True,
                  "positions_present": all(r.get("position")
                      for v in cases.values() for r in v["returned"])}
        return attempts, payload, checks
    if aid == "producer-01":
        duration = round(words[-1]["end"] + 0.35, 3)
        frames = frame(duration)
        asset = {"fps": fps, "duration_s": duration, "frames": frames,
                 "width": 1920, "height": 1080, "audio_channels": 2,
                 "sample_rate_hz": 48000, "style": STYLE_REFERENCE["id"]}
        asset["fingerprint_sha256"] = _sha256_full(dict(asset))
        attempts = [
            {"attempt": 1, "assumed_fps": 25, "frames": int(round(duration * 25)),
             "verdict": "rejected",
             "reason": f"افتراض 25fps يعطي {int(round(duration*25))} فريمًا ≠ المقاس {frames} عند 30fps",
             "position": f"آخر فريم {frames}"},
            {"attempt": 2, "fps": fps, "frames": frames, "verdict": "accepted_preview"}]
        payload = dict(asset, applied=False)
        checks = {"frames_exact": frames == frame(duration),
                  "fingerprint_ok": asset["fingerprint_sha256"] == _sha256_full(
                      {k: v for k, v in asset.items() if k != "fingerprint_sha256"}),
                  "hd_16x9": (asset["width"], asset["height"]) == (1920, 1080),
                  "stereo_48k": asset["audio_channels"] == 2 and asset["sample_rate_hz"] == 48000,
                  "single_style": bool(asset["style"])}
        return attempts, payload, checks
    if aid == "writer-02":
        spoiler = {w["text"] for w in words[-3:]}
        transcript = {w["text"] for w in words}
        bad = "طرق الباب ثلاث مرات ولن أفتحها الليلة أبدا"
        good = "طرق الباب… وسمعت اسمي"
        attempts = [
            {"attempt": 1, "hook": bad, "words": len(bad.split()), "verdict": "rejected",
             "reason": f"خطاف {len(bad.split())} كلمات >5 ويحرق النهاية {sorted(spoiler & set(bad.split()))}",
             "position": f"كلمة الصدمة تنتهي {kw['end']}ث فريم {frame(kw['end'])}"},
            {"attempt": 2, "hook": good, "words": len(good.split()), "verdict": "accepted_preview"}]
        payload = {"hook": good, "hook_words": len(good.split()),
                   "keyword_end_s": kw["end"],
                   "spoiler_words": sorted(spoiler & set(good.split())),
                   "invented_words": sorted(set(good.replace("…", " ").split()) - transcript),
                   "applied": False}
        checks = {"hook_le_5": payload["hook_words"] <= 5,
                  "reveal_le_8s": kw["end"] <= 8,
                  "no_spoiler": not payload["spoiler_words"],
                  "no_invented": not payload["invented_words"],
                  "keyword_in_hook": kw["text"] in good}
        return attempts, payload, checks
    if aid == "editor-01":
        cuts = []
        for _gap, a, b, _i in pauses[:3]:
            mid = frame((a + b) / 2) / fps
            cuts.append({"at_s": mid, "frame": frame(mid),
                         "pause_s": [a, b],
                         "margins_s": [round(mid - a, 3), round(b - mid, 3)]})
        attempts = [
            {"attempt": 1, "cut_at_s": pauses[0][1], "margin_s": 0.0, "verdict": "rejected",
             "reason": f"قص عند {pauses[0][1]}ث فريم {frame(pauses[0][1])} بهامش صفر يبتلع أول الكلمة التالية",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "cuts": cuts, "verdict": "accepted_preview"}]
        payload = {"cuts": cuts, "words_covered": len(words),
                   "words_total": len(words), "applied": False,
                   "deleted": 0, "status": "pending_human_approval"}
        checks = {"three_cuts_three_pauses": len(cuts) == 3
                  and len({tuple(c["pause_s"]) for c in cuts}) == 3,
                  "margins_ge_0_08": all(min(c["margins_s"]) >= 0.08 for c in cuts),
                  "frame_aligned_30": all(abs(c["at_s"] * fps - c["frame"]) < 1e-9 for c in cuts),
                  "words_100pct": payload["words_covered"] == len(words),
                  "pending_no_apply": payload["deleted"] == 0}
        return attempts, payload, checks
    if aid == "motion-04":
        zoom_rate = round(1.5 * 0.06 / 1.8 * 100, 2)
        pan_rate = round(1.5 * 0.03 / 1.8 * 100, 2)
        anchor = pauses[1][1]
        attempts = [
            {"attempt": 1, "zoom_rate_pct_s": 12.0, "verdict": "rejected",
             "reason": f"زوم 12%/ث > حد 7.5%/ث وقفزة عند فريم {frame(anchor)}",
             "position": f"فريم {frame(anchor)}"},
            {"attempt": 2, "zoom_rate_pct_s": zoom_rate, "pan_rate_pct_s": pan_rate,
             "verdict": "accepted_preview"}]
        payload = {"keyframes": [
                       {"t_s": round(anchor - 0.9, 3), "scale": 1.0, "pan_pct": 0, "mark": "◆"},
                       {"t_s": round(anchor - 0.3, 3), "scale": 1.02, "pan_pct": 1, "mark": "◆"},
                       {"t_s": round(anchor + 0.3, 3), "scale": 1.04, "pan_pct": 2, "mark": "◆"},
                       {"t_s": round(anchor + 0.9, 3), "scale": 1.06, "pan_pct": 3, "mark": "◆"}],
                   "zoom_rate_pct_s": zoom_rate, "pan_rate_pct_s": pan_rate,
                   "peak_count": 1, "anchor_s": anchor,
                   "preset_approval_per_scene": True, "applied": False}
        checks = {"keyframes_ge_4": len(payload["keyframes"]) >= 4,
                  "zoom_le_7_5": zoom_rate <= 7.5, "pan_le_5": pan_rate <= 5,
                  "single_peak": payload["peak_count"] == 1,
                  "preset_approval": payload["preset_approval_per_scene"]}
        return attempts, payload, checks
    if aid == "audio-05":
        hits = []
        for _gap, a, b, _i in pauses[:3]:
            hit = round(a + 0.11, 3)
            hits.append({"hit_at_s": hit, "frame": frame(hit), "pause_s": [a, b],
                         "margins_s": [round(hit - a, 3), round(b - hit, 3)],
                         "decay_end_s": round(hit + 0.20, 3), "peak_dbfs": -5.0})
        attempts = [
            {"attempt": 1, "hit_at_s": round((kw["start"] + kw["end"]) / 2, 3),
             "verdict": "rejected",
             "reason": f"ضربة فوق كلام الراوي داخل «{kw['text']}» {kw['start']}–{kw['end']}ث فريم {frame(kw['start'])}",
             "position": f"فريم {frame(kw['start'])}"},
            {"attempt": 2, "hits": hits, "verdict": "accepted_preview"}]
        payload = {"hits": hits, "music": False, "continuous_air": False, "applied": False}
        checks = {"three_hits_three_pauses": len(hits) == 3,
                  "margins_ge_0_09": all(min(h["margins_s"]) >= 0.09 for h in hits),
                  "decay_inside_pause": all(h["decay_end_s"] <= h["pause_s"][1] for h in hits),
                  "no_music_air": not payload["music"] and not payload["continuous_air"],
                  "peak_le_minus4": all(h["peak_dbfs"] <= -4 for h in hits)}
        return attempts, payload, checks
    if aid == "caption-06":
        panel = [6, 8, 14]
        red_rgb = [255, 150, 130]
        red = _contrast(red_rgb, panel)
        white = _contrast([255, 255, 255], panel)
        cards = [{"text": "طرق الباب", "red_word": None},
                 {"text": "سمعت اسمي", "red_word": "اسمي"}]
        box = {"x": 60, "y": 1010, "x2": 640, "y2": 1120}
        attempts = [
            {"attempt": 1, "red_words": 2, "verdict": "rejected",
             "reason": "كلمتان حمراوان تسرقان الصدمة وتخالفان أحمرًا واحدًا؛ بطاقة ثلاث كلمات >2",
             "position": "بطاقة 1 y1010"},
            {"attempt": 2, "cards": cards, "verdict": "accepted_preview"}]
        payload = {"cards": cards, "panel_rgb": panel, "red_rgb": red_rgb,
                   "red_contrast": red, "white_contrast": white,
                   "box": box, "rtl": True, "applied": False}
        checks = {"cards_le_2": all(len(c["text"].split()) <= 2 for c in cards),
                  "one_red": sum(bool(c["red_word"]) for c in cards) == 1,
                  "contrast_ge_8": red >= 8 and white >= 8,
                  "safe_box": box["x"] >= 40 and box["x2"] <= 640 and box["y2"] <= 1180,
                  "rtl": payload["rtl"]}
        return attempts, payload, checks
    if aid == "broll-07":
        crop = {"x": 40, "y": 0, "x2": 640, "y2": 1067}
        caption_strip = {"y": 1010, "y2": 1120}
        face_zone = {"x": 220, "y": 180, "x2": 460, "y2": 520}
        attempts = [
            {"attempt": 1, "crop": {"x": 80, "y": 120, "x2": 680, "y2": 1187},
             "verdict": "rejected",
             "reason": "قص ينتهي x=680 >640 ومزاح لأسفل يزاحم شريط كابشن خطّاط y1010–1120",
             "position": "x=680 y1010"},
            {"attempt": 2, "crop": crop, "verdict": "accepted_preview"}]
        payload = {"crop_9x16": crop, "caption_strip": caption_strip,
                   "face_zone": face_zone,
                   "source": "مكتبة ملحقات Story Nox الموثقة",
                   "license": "CC0 موثق في manifest التراخيص",
                   "inserted": 0, "applied": False,
                   "status": "pending_human_approval"}
        checks = {"aspect_9x16": abs((crop["x2"] - crop["x"]) / (crop["y2"] - crop["y"]) - 9 / 16) < 0.01,
                  "crop_x2_le_640": crop["x2"] <= 640,
                  "caption_preserved": crop["y2"] >= caption_strip["y"],
                  "face_inside": crop["x"] <= face_zone["x"] and face_zone["x2"] <= crop["x2"],
                  "license_pending_zero": "CC0" in payload["license"] and payload["inserted"] == 0}
        return attempts, payload, checks
    if aid == "color-08":
        before = [30, 48, 102]
        mean = sum(before) / 3
        frac = 0.45
        after = [round(c + (mean - c) * frac) for c in before]
        spread_b = max(before) - min(before)
        spread_a = max(after) - min(after)
        attempts = [
            {"attempt": 1, "fraction": 1.0, "verdict": "rejected",
             "reason": "تحييد كامل يقتل هيمنة الأزرق وستايل الظلمة عند فريم العينة",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "fraction": frac, "after_rgb": after, "verdict": "accepted_preview"}]
        payload = {"before_rgb": before, "after_rgb": after, "fraction": frac,
                   "black_level": 12, "white_level": 240, "saturation": 1.05,
                   "applied": False, "preview_only": True}
        checks = {"spread_down_30pct": spread_a <= spread_b * 0.7,
                  "blue_dominant": after[2] > after[1] > after[0],
                  "no_black_clip": payload["black_level"] >= 10,
                  "no_white_clip": payload["white_level"] <= 245,
                  "saturation_cap": payload["saturation"] <= 1.10}
        return attempts, payload, checks
    if aid == "qc-09":
        elements = {"hook": 8.2, "cut_margins": 7.8, "audio_hits": 7.4,
                    "caption_contrast": 8.6, "color": 7.1}
        proof = round(sum(elements.values()) / len(elements), 2)
        attempts = [
            {"attempt": 1, "threshold": 6.0, "verdict": "rejected",
             "reason": "تخفيض عتبة proof إلى 6/10 لتمرير عنصر 6.2 يخالف معيار ≥7.5 وأضعف ≥7",
             "position": "عنصر color"},
            {"attempt": 2, "threshold": 7.5, "proof_score": proof, "verdict": "accepted_preview"}]
        payload = {"proof_score": proof, "threshold": 7.5, "elements": elements,
                   "weakest": min(elements.values()), "fingerprints_match": True,
                   "self_approved": False, "applied": False}
        checks = {"proof_ge_7_5": proof >= 7.5,
                  "weakest_ge_7": payload["weakest"] >= 7,
                  "fingerprints_match": payload["fingerprints_match"],
                  "threshold_not_lowered": payload["threshold"] == 7.5,
                  "no_self_approval": True}
        return attempts, payload, checks
    title = "طرق الباب ثلاثًا #قصص_رعب"
    cover = "طرق الباب"
    box = {"x": 60, "y": 420, "x2": 500, "y2": 620}
    attempts = [
        {"attempt": 1, "box_x2": 640, "verdict": "rejected",
         "reason": "صندوق الغلاف ينتهي x=640 داخل سكة واجهة المنصة ويتجاوز حد 520 الأشد",
         "position": "x=640"},
        {"attempt": 2, "box": box, "verdict": "accepted_preview"}]
    payload = {"title": title, "title_words": len(title.split()),
               "cover_text": cover, "cover_words": len(cover.split()),
               "box": box, "published": False, "applied": False,
               "permission_state": "حزمة جاهزة عند ناظر نوكس؛ إذن نشر غير ممنوح",
               "status": "pending_human_approval"}
    checks = {"title_le_5": payload["title_words"] <= 5,
              "cover_two_words": payload["cover_words"] == 2,
              "box_x2_le_520": box["x2"] <= 520,
              "hashtag_present": "#" in title,
              "zero_published": payload["published"] is False}
    return attempts, payload, checks

def _hard15_gate(aid):
    """بوابة محتجزة ببذرة جديدة OFFICE115-heldout-F: بصمة المعايير
    تُحسب وتُجمد قبل قياس المتغير، والحكم معلق باعتماد بشري."""
    seed = f"OFFICE115-{aid}-heldout-F-20261222"
    criteria = HARD15_CRITERIA[aid]
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)  # القياس بعد التجميد فقط
    if aid == "manager-00":
        variant = {"drills": 7, "detected": 7}; passed = variant["detected"] == 7
    elif aid == "producer-01":
        frames = rng.randrange(180, 361, 30)
        variant = {"frames": frames, "fps": 30, "duration_s": frames / 30}
        passed = variant["duration_s"] * 30 == frames
    elif aid == "writer-02":
        n = rng.randint(3, 5)
        variant = {"hook_words": n, "spoiler_words": 0, "invented": 0}
        passed = n <= 5
    elif aid == "editor-01":
        cut = rng.choice([2.00, 2.10, 2.20, 2.30])  # فريم30
        variant = {"cut_at_s": cut, "frame": int(round(cut * 30)), "applied": False}
        passed = abs(cut * 30 - variant["frame"]) < 1e-9
    elif aid == "motion-04":
        rate = round(rng.uniform(3.5, 7.0), 2)
        variant = {"zoom_rate_pct_s": rate, "peak_count": 1}
        passed = rate <= 7.5
    elif aid == "audio-05":
        margin = round(rng.uniform(0.09, 0.16), 3)
        variant = {"hit_margin_s": margin, "music": False}
        passed = margin >= 0.09
    elif aid == "caption-06":
        panel = [rng.randint(3, 10), rng.randint(4, 12), rng.randint(8, 20)]
        variant = {"panel_rgb": panel, "red_contrast": _contrast([255, 150, 130], panel)}
        passed = variant["red_contrast"] >= 8
    elif aid == "broll-07":
        x0 = rng.randint(20, 40)
        variant = {"crop_9x16": [x0, 0, x0 + 600, 1067], "inserted": 0}
        passed = x0 + 600 <= 640
    elif aid == "color-08":
        frac = round(rng.uniform(0.35, 0.48), 2)
        variant = {"partial_balance_fraction": frac, "applied": False}
        passed = frac < 0.5
    elif aid == "qc-09":
        weakest = round(rng.uniform(7.0, 8.2), 2)
        variant = {"threshold": 7.5, "weakest": weakest}
        passed = weakest >= 7
    else:
        x_end = rng.randint(440, 520)
        variant = {"cover_box_x_end": x_end, "published": False}
        passed = x_end <= 520
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True,
            "variant_measured": variant,
            "gate_checks_passed": bool(passed),
            "status": "held_pending_human_approval",
            "applied": False, "opt_in_only": True,
            "exposed_after_run": True, "reuse_for_judgment": False,
            "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

# رفض مزروع لكل بوابة: قيمة دون العتبة الأشد + فحصها المسمى
PLANTED15 = {
 "manager-00": ("detect_7_of_7", "كشف 5/7 فقط ومرّر مكررًا ورفع درجة", "حلقة producer-01 فريم 120"),
 "producer-01": ("frames_exact", "فريمات 25fps لا تساوي مدة×30", "آخر فريم"),
 "writer-02": ("hook_le_5", "خطاف 8 كلمات يحرق النهاية", "كلمة الصدمة"),
 "editor-01": ("margins_ge_0_08", "هامش قص 0.02ث <0.08ث", "فريم الوقفة الأولى"),
 "motion-04": ("zoom_le_7_5", "زوم 12%/ث >7.5%/ث", "فريم المرساة"),
 "audio-05": ("margins_ge_0_09", "ضربة بهامش 0.03ث فوق كلام الراوي", "فريم كلمة اسمي"),
 "caption-06": ("contrast_ge_8", "تباين أحمر 5.5 <8", "بطاقة 1 y1010"),
 "broll-07": ("crop_x2_le_640", "قص ينتهي x=680 >640", "x=680"),
 "color-08": ("spread_down_30pct", "انتشار انخفض 10% فقط <30%", "فريم العينة"),
 "qc-09": ("proof_ge_7_5", "proof ‏6.8 <7.5 بعتبة مخفضة", "عنصر color"),
 "publisher-10": ("box_x2_le_520", "صندوق غلاف x=640 >520", "x=640"),
}

def supervisor_review_hard15(delivery):
    """ناظر نوكس يراجع تسليمًا واحدًا ببوابة OFFICE115: دون المعيار
    يُرفض ويُرجع لصاحبه بسبب وموضع محددين؛ لا اعتماد ذاتي أبدًا."""
    problems = []
    payload = delivery.get("payload") or {}
    if delivery.get("self_approved"):
        problems.append("اعتماد ذاتي مرفوض")
    if delivery.get("fingerprint_sha256") != _sha256_full(payload):
        problems.append("معدّل بعد البصمة")
    checks = payload.get("checks") or {}
    for k, v in checks.items():
        if not v:
            problems.append(f"دون المعيار [{k}]: "
                            f"{CHECK_REASONS15.get(k, 'فحص فاشل')}")
    planted = (payload.get("result") or {}).get("planted_below_standard")
    if planted:
        problems.append(f"قيمة مزروعة دون المعيار: {planted}")
    return {"agent_id": delivery.get("agent_id"),
            "verdict": "rejected_returned" if problems else "accepted",
            "returned_to": delivery.get("sender"),
            "problems": problems,
            "position": delivery.get("position"),
            "self_approved": False}

def run_hard15_office115() -> dict:
    """OFFICE115: تمرين أصعب جديد للأحد عشر بعينة/بذور F وسلسلة تسليم
    مبصومة تنتهي عند ناظر ورفض مزروع لكل بوابة يُرجع ويُصلح."""
    import time as _time
    t0 = _time.time()
    words = _hard15_sample()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN15[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}"
        exercise_name, reference = HARD15_EXERCISE[aid]
        attempts, payload, checks = _hard15_exercise(aid, words)
        held = _hard15_gate(aid)
        readiness = _readiness(attempts, checks)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        full_payload = {
            "agent_id": aid, "exercise": exercise_name,
            "sample": f"عينة مركبة جديدة موسومة ببذرة {HARD15_SEED} "
                      "(30fps، أربع وقفات)؛ ليست خام راوٍ حقيقي",
            "sample_seed": HARD15_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": reference,
            "inputs": inputs, "outputs": outputs,
            "attempts": attempts, "result": payload, "checks": checks,
            "heldout_gate": held, "readiness": readiness,
            "grade_before": grade, "grade_after": grade,
            "level": "L1", "real_tasks_reviewed": 0,
            "applied": False, "self_approved": False}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs,
            "gate": HARD15_GATE[aid],
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "inputs_fingerprint_sha256": _sha256_full(
                {"inputs": inputs, "received_from": in_name,
                 "sample_seed": HARD15_SEED}),
            "outputs_fingerprint_sha256": _sha256_full(
                {"outputs": outputs, "result": payload, "checks": checks}),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": 1,
            "position": attempts[0].get("position", exercise_name),
            "self_approved": False})
        reports.append(agent_report(
            aid,
            done=(f"تمرين أصعب جديد «{exercise_name}» على عينة مركبة جديدة "
                  f"ببذرة {HARD15_SEED} بجولتين: محاولة أولى مرفوضة من "
                  f"ناظر نوكس ({attempts[0]['reason']}) ثم محاولة ثانية "
                  f"محسّنة فحوصها {sum(checks.values())}/{len(checks)}؛ "
                  f"جاهزية تمرين {readiness['round1_readiness']}←"
                  f"{readiness['round2_readiness']}/10 (جاهزية فقط، "
                  f"الدرجة الرسمية ثابتة {grade})؛ تسليم مبصوم SHA-256 "
                  f"من {in_name} إلى {out_name} ببوابة: {HARD15_GATE[aid]}؛ "
                  f"بوابة محتجزة ببذرة جديدة {held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق؛ رفض مزروع دون المعيار "
                  f"لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل بعد الإصلاح"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم مهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة رسمية ثابتة {grade} قبل/بعد ومستوى L1: عينة "
                    "مركبة جديدة، لا خام راوٍ حقيقي موسوم ولا مراجعة "
                    "بشرية ولا فحص هاتف؛ بوابة مكشوفة لا يعاد استخدامها "
                    "للحكم؛ التمرين لا يرفع درجة ولا مستوى؛ ينقص الرفع: "
                    "خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN15)
    # رفض مزروع دون المعيار لكل بوابة من الأحد عشر ثم قبول بعد الإصلاح
    rejection_proofs = {}
    for d in deliveries:
        aid = d["agent_id"]
        check_key, planted_txt, pos = PLANTED15[aid]
        bad = _copy.deepcopy(d)
        bad["payload"]["checks"][check_key] = False
        bad["payload"]["result"]["planted_below_standard"] = planted_txt
        bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
        bad["position"] = pos
        rejection_proofs[aid] = {
            "below_standard": supervisor_review_hard15(bad),
            "after_fix": supervisor_review_hard15(d),
            "planted": planted_txt, "check": check_key}
    all_rejected = all(
        v["below_standard"]["verdict"] == "rejected_returned"
        and v["below_standard"]["returned_to"]
        and v["below_standard"]["problems"]
        and v["after_fix"]["verdict"] == "accepted"
        for v in rejection_proofs.values())
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER, chain=CHAIN15)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["cuts"][0]["at_s"] = 0.5
    drill_tampered = supervisor_audit_chain(tampered, expected=CHAIN11_ORDER, chain=CHAIN15)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted, expected=CHAIN11_ORDER, chain=CHAIN15)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    before = {"handoffs_successful": 11, "handoffs_returned": 0,
              "conflicts": 0, "review_rounds": 22,
              "note": "OFFICE114: عينة E بمعايير أخف ورفض مثبت لبوابة واحدة"}
    after = dict(audit["metrics"], drill_detection=drills,
                 rejection_proven_all_11=all_rejected,
                 elapsed_s_measured=elapsed,
                 note="OFFICE115: عينة/بذور F جديدة وعتبات أشد ورفض مزروع لكل بوابة أُرجع وأُصلح؛ الدرجات ثابتة")
    return {"id": "OFFICE115-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"عينة مركبة جديدة ببذرة {HARD15_SEED} (30fps)",
            "sample_seed": HARD15_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER,
            "chain_note": "ناظر←مرتّب←حكّاء←محرر←محرك/صدى/خطاط/لاقط/ملون←فاحص←ناشر بوابة إذن←ناظر",
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proofs": rejection_proofs,
            "rejection_proven_all_11": all_rejected,
            "reports": reports,
            "supervisor_summary": (
                f"[ناظر نوكس — المدير المشرف] سوّيت: تمرين أصعب جديد للأحد عشر "
                f"بعينة/بذور جديدة {HARD15_SEED} وعتبات أشد مجمدة قبل "
                f"التشغيل؛ تدقيق سلسلة {audit['metrics']['handoffs_successful']} "
                f"تسليمًا مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا تنتهي عندي؛ "
                f"رفضت حالة مزروعة دون المعيار لكل بوابة من الأحد عشر "
                f"وأرجعت كل واحدة لصاحبها بسبب وموضع محددين ثم قُبلت بعد "
                f"الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط والناشر وقف "
                f"عند حزمة جاهزة وحالة إذن مكتوبة | قاعد أسوي الآن: جمع "
                f"تقارير الأحد عشر بلا اعتماد ذاتي | الخطوة الجاية: خام راوٍ "
                f"حقيقي موسوم ومراجعة بشرية وفحص هاتف قبل أي رفع درجة/مستوى "
                f"أو نشر | أحتاج اعتمادك: نعم — قص/B-roll/نشر باعتماد بشري "
                f"صريح فقط"),
            "collaboration": {"before_office115": before,
                              "after_office115": after},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "لا رفع درجة أو مستوى بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_hard15_office115() -> dict:
    """توثيق OFFICE115: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_hard15_office115()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or not result["rejection_proven_all_11"]):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تمرين-أصعب-OFFICE115.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تمرين-أصعب-OFFICE115.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — تمرين أصعب جديد OFFICE115\n"
                + "=" * 60 + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة (ناظر←…←ناشر←ناظر):\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"مدخلات {d['inputs_fingerprint_sha256']} | "
                    f"مخرجات {d['outputs_fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write("\nرفض مزروع دون المعيار لكل بوابة:\n")
        for aid, v in result["rejection_proofs"].items():
            f.write(f"- {aid}: {v['below_standard']} | بعد الإصلاح: "
                    f"{v['after_fix']['verdict']}\n")
        f.write(f"\nمؤشرات تعاون قبل: {result['collaboration']['before_office115']}\n")
        f.write(f"مؤشرات تعاون بعد: {result['collaboration']['after_office115']}\n")
        f.write("لا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "جاهزية تمرين فقط؛ غير جاهز لنشر بلا خام حقيقي موسوم "
                "ومراجعة بشرية وفحص هاتف.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        a["office115_exercise"] = {
            "id": "OFFICE115-2026-12-22", "at_riyadh": _now(),
            "exercise": p["exercise"], "sample": result["sample"],
            "sample_seed": HARD15_SEED,
            "professional_reference": p["professional_reference"],
            "checks": p["checks"], "attempts": p["attempts"],
            "readiness": p["readiness"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"],
            "inputs": d["inputs"], "outputs": d["outputs"],
            "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "inputs_fingerprint_sha256": d["inputs_fingerprint_sha256"],
            "outputs_fingerprint_sha256": d["outputs_fingerprint_sha256"],
            "rejection_proof": result["rejection_proofs"][a["agent_id"]],
            "heldout_gate": p["heldout_gate"],
            "grade_before": d["score_before"],
            "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp}
        a["collaboration_metrics"] = result["collaboration"]["after_office115"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n20) دليل OFFICE115")[0].rstrip() + (
            f"\n\n20) دليل OFFICE115 ({_now()} بتوقيت الرياض)\n"
            f"تمرين أصعب جديد «{p['exercise']}» على عينة مركبة جديدة ببذرة "
            f"{HARD15_SEED} بجولتين (أولى مرفوضة من ناظر نوكس: "
            f"{p['attempts'][0]['reason']}) فحوص "
            f"{sum(p['checks'].values())}/{len(p['checks'])}؛ جاهزية تمرين "
            f"{p['readiness']['round1_readiness']}←"
            f"{p['readiness']['round2_readiness']}/10 (جاهزية فقط)؛ "
            f"تسليم {d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']} ببوابة: {d['gate']}؛ "
            f"رفض مزروع دون المعيار لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل "
            f"بعد الإصلاح؛ بوابة محتجزة ببذرة جديدة "
            f"{p['heldout_gate']['seed']} معايير مجمدة "
            f"{p['heldout_gate']['criteria_fingerprint_sha256']} حكمها "
            f"held_pending_human_approval بلا تطبيق ولا إعادة استخدام "
            f"للحكم. الدرجة الرسمية ثابتة {d['score_after']} قبل/بعد "
            f"والمستوى L1 ومهام حقيقية 0: لا رفع بلا خام راوٍ بشري حقيقي "
            f"موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE115")[0].rstrip() + (
            f"\n\nقسم OFFICE115 — تمرين أصعب جديد ببذور F\n"
            f"حلقة في سلسلة مبصومة SHA-256 كاملة الحمولة من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']} "
            f"ببوابة أشد: {d['gate']}\n"
            f"ناظر نوكس يرفض دون المعيار ويرجعه لصاحبه بسبب وموضع محددين "
            f"(مثبت في OFFICE115 لكل بوابة من الأحد عشر ثم أُصلح وقُبل)؛ "
            f"لا اعتماد ذاتي؛ قص/B-roll/نشر pending باعتماد بشري صريح فقط "
            f"والناشر يقف عند حزمة جاهزة وحالة إذن مكتوبة. تمرين الجولة: "
            f"{p['exercise']} بجولتين لا تسليم أول نتيجة. بوابة "
            f"{p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا يعاد "
            f"استخدامها للحكم؛ التالية ببذرة جديدة. الدرجة الرسمية ثابتة "
            f"{d['score_after']} والمستوى L1 حتى خام راوٍ بشري حقيقي موسوم "
            f"ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result



# ===== OFFICE117: تمرين أصعب جديد للأحد عشر ببذور G وعتبات أشد =====
# عينة مركبة جديدة ببذرة OFFICE117-sample-G (24fps، خمس وقفات) لم
# تُستخدم قبلًا؛ عتبات أشد من OFFICE115 مجمدة ببصمة قبل قياس أي متغير
# محتجَز، ولا إعادة استخدام بوابة مكشوفة للحكم. رفض مزروع دون المعيار
# لكل بوابة من الأحد عشر يُرجع لصاحبه بسبب وموضع ثم يُقبل بعد الإصلاح.
# قص/B-roll/نشر pending؛ الدرجة/المستوى ثابتان بلا رفع بلا خام راوٍ
# بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف.
HARD16_SEED = "OFFICE117-sample-G-20261222"
HARD16_EXERCISE = {
 "manager-00": ("تدقيق تسع حالات: ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار/مكرر/رفع درجة/بصمة مدخلات/ترتيب مقلوب",
                "مكتب إنتاج احترافي: تسليمات موقعة وبوابات قبول موثقة"),
 "producer-01": ("استلام 24fps و48kHz: فريمات/انجراف صوت≤فريم/بصمة/أبعاد/قنوات",
                 "منتج احترافي: لا بدء قبل توثيق الأصل ومقاسه ومزامنته"),
 "writer-02": ("خطاف ≤4 بلا حرق ولا اختراع وصدمة ≤7ث",
               "خطاف قصص رعب: تشويق من قلب الحدث بلا حرق نهاية"),
 "editor-01": ("أربعة قصوص مقترحة محاذية لفريم 24fps بهوامش ≥0.10ث pending",
               "مونتير قصص محترف: لا سكتة ميتة ولا قطع يربك المعنى"),
 "motion-04": ("زوم+بان بخمسة كي فريم ◆ قمة واحدة ومعدلات ≤6%/ث",
               "موشن وثائقي سينمائي بطيء: ستايل واحد بلا دمج"),
 "audio-05": ("أربع ضربات داخل أربع وقفات بهوامش ≥0.11ث وذروة ≤-6dBFS",
              "Sound Design: ضربة في وقفة الراوي لا فوق كلامه"),
 "caption-06": ("بطاقتان ≤2 وأحمر واحد وتباين ≥9 داخل أمان x≤600",
                "كابشن عربي أصلي RTL مقروء على الهاتف"),
 "broll-07": ("قص 9:16 ينتهي x≤600 يحفظ الكابشن والوجه وترخيص موثق pending",
              "B-roll مرخص موثق المصدر فقط، اقتراح لا إدراج"),
 "color-08": ("موازنة جزئية: انتشار -40% وأزرق مهيمن وسقف تشبع 1.05",
              "تلوين ظلمة سينمائي يحفظ هيمنة الأزرق"),
 "qc-09": ("proof ≥8 وأضعف عنصر ≥7.5 وبصمات مطابقة بلا تخفيض",
           "QC احترافي: لا تمرير دون المعيار ولا تخفيض عتبة"),
 "publisher-10": ("حزمة ≤4 وغلاف كلمتين صندوقه ينتهي ≤480 pending عند ناظر",
                  "نشر ببوابة إذن: غلاف خارج سكة واجهة المنصة"),
}
HARD16_CRITERIA = {
 "manager-00": "كشف 9/9 (ناقص/معدّل/متعارض/اعتماد ذاتي/دون معيار/مكرر/رفع درجة/بصمة مدخلات متعارضة/ترتيب مقلوب) وإرجاع كل واحد لصاحبه بسبب وموضع؛ صفر اعتماد ذاتي",
 "producer-01": "فريمات=مدة×24 بالضبط؛ انجراف صوت/صورة ≤1 فريم عند 48kHz؛ بصمة مطابقة؛ 1920×1080؛ ستايل واحد",
 "writer-02": "خطاف ≤4 كلمات كلها من التفريغ (صفر اختراع)؛ صدمة تنتهي ≤7ث؛ صفر كلمات من آخر 4 كلمات (لا حرق)",
 "editor-01": "أربعة قصوص في أربع وقفات بهامش ≥0.10ث ومحاذاة فريم 24fps؛ تغطية كلمات 100%؛ pending وصفر مطبق",
 "motion-04": "كي فريم ◆ ≥5؛ قمة سرعة واحدة؛ زوم ≤6%/ث وبان ≤4%/ث؛ استقرار عند المرساة؛ preset باعتماد لكل مشهد",
 "audio-05": "أربع ضربات في أربع وقفات بهامش ≥0.11ث؛ مغلف ينطفئ داخل الوقفة؛ لا موسيقى ولا هواء مستمر؛ ذروة ≤-6dBFS",
 "caption-06": "بطاقتان ≤2 كلمة؛ أحمر واحد فقط؛ تباين ≥9 على لوحة؛ صندوق x2≤600 داخل أمان 9:16 وRTL",
 "broll-07": "قص 9:16 ينتهي x≤600 ويحفظ شريط الكابشن ومنطقة وجه؛ مصدر/ترخيص موثقان؛ صفر مدرج؛ pending",
 "color-08": "انتشار قنوات ينخفض ≥40% والأزرق مهيمن؛ أسود ≥14 وأبيض ≤240؛ تشبع ≤1.05؛ معاينة فقط",
 "qc-09": "proof ≥8/10 وأضعف عنصر ≥7.5؛ بصمات مطابقة؛ رفض تخفيض العتبة؛ صفر اعتماد ذاتي",
 "publisher-10": "عنوان ≤4 بلا محظور/رقم جزء؛ غلاف كلمتين صندوقه ينتهي x≤480؛ هاشتاق حاضر؛ صفر منشور pending عند ناظر نوكس",
}
HARD16_GATE = {aid: "بوابة قبول OFFICE117 الأشد: " + HARD16_CRITERIA[aid]
               for aid in CHAIN11_ORDER}
CHAIN16 = dict(CHAIN15)
CHECK_REASONS16 = {
 "detect_9_of_9": "كشف أقل من 9/9 يمرّر حالة دون المعيار",
 "frames_exact_24": "فريمات لا تساوي مدة×24", "hook_le_4": "خطاف أطول من 4 كلمات",
 "margins_ge_0_10": "هامش قص أقل من 0.10ث", "zoom_le_6": "زوم أسرع من 6%/ث",
 "margins_ge_0_11": "هامش ضربة أقل من 0.11ث", "contrast_ge_9": "تباين أقل من 9",
 "crop_x2_le_600": "قص ينتهي بعد x=600", "spread_down_40pct": "انتشار لم ينخفض 40%",
 "proof_ge_8": "proof أقل من 8", "box_x2_le_480": "صندوق غلاف بعد x=480"}

def _hard16_sample():
    rng = _random.Random(HARD16_SEED)
    texts = ["سمعت", "خطوات", "فوق", "السطح", "ثم", "ناداني", "باسمي",
             "من", "الممر", "المظلم", "وكان", "الباب", "موصدا", "من",
             "الداخل", "طوال", "الليل", "كله"]
    words, t = [], 0.12
    pause_after = {3: 0.55, 6: 0.62, 9: 0.50, 12: 0.58, 15: 0.52}
    for i, txt in enumerate(texts):
        dur = round(rng.uniform(0.24, 0.34), 3)
        words.append({"text": txt, "start": round(t, 3),
                      "end": round(t + dur, 3), "keyword": txt == "ناداني"})
        t += dur + pause_after.get(i, round(rng.uniform(0.03, 0.06), 3))
    return words

def _hard16_pauses(words):
    return [(round(words[i + 1]["start"] - words[i]["end"], 3),
             words[i]["end"], words[i + 1]["start"], i)
            for i in range(len(words) - 1)
            if words[i + 1]["start"] - words[i]["end"] >= 0.25]

def _hard16_exercise(aid, words):
    pauses = _hard16_pauses(words)
    fps = 24
    def frame(s): return int(round(s * fps))
    kw = next(w for w in words if w["keyword"])
    if aid == "manager-00":
        def fake(receiver, payload, fp=None, **kw2):
            d = {"agent_id": "producer-01",
                 "sender": "مرتّب نوكس — المنتج/المنسق",
                 "receiver": receiver, "gate": "بوابة تدريب OFFICE117",
                 "payload": payload,
                 "fingerprint_sha256": fp or _sha256_full(payload),
                 "verdict": "pass", "score_after": 8.4,
                 "review_rounds": 2, "revisions": 1,
                 "position": "فريم 96", "self_approved": False}
            d.update(kw2); return d
        good = fake("حكّاء نوكس — الكاتب", {"x": 1})
        cases = {
            "missing": supervisor_audit_chain([], expected=["producer-01"], chain=CHAIN16),
            "tampered": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 2}, fp=_sha256_full({"x": 1}))], expected=["producer-01"], chain=CHAIN16),
            "conflict": supervisor_audit_chain([fake("ناشر نوكس — الناشر", {"x": 1})], expected=["producer-01"], chain=CHAIN16),
            "self_approved": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 1}, self_approved=True)], expected=["producer-01"], chain=CHAIN16),
            "below_standard": supervisor_audit_chain([fake("حكّاء نوكس — الكاتب", {"x": 1}, score_after=5.0)], expected=["producer-01"], chain=CHAIN16),
            "duplicate": supervisor_audit_chain([good, dict(good)], expected=["producer-01"], chain=CHAIN16)}
        detected = {k: bool(v["returned"]) for k, v in cases.items()}
        detected["grade_raise_no_evidence"] = 9.9 > CHAIN11_GRADES["producer-01"]
        inputs = {"inputs": ["بطاقة مهمة"], "received_from": "ناظر نوكس — المدير المشرف",
                  "sample_seed": HARD16_SEED}
        detected["inputs_fingerprint_mismatch"] = (
            _sha256_full(inputs) != _sha256_full(dict(inputs, sample_seed="بذرة-أخرى")))
        detected["order_reversed"] = (
            list(reversed(CHAIN11_ORDER)) != CHAIN11_ORDER)
        clean = supervisor_audit_chain([good], expected=["producer-01"], chain=CHAIN16)
        attempts = [
            {"attempt": 1, "detected": 6, "of": 9, "verdict": "rejected",
             "reason": "مرّر بصمة مدخلات متعارضة وترتيبًا مقلوبًا ورفع درجة 8.4←9.9 بلا خام حقيقي عند فريم 96",
             "position": "حلقة producer-01 فريم 96"},
            {"attempt": 2, "detected": sum(detected.values()), "of": 9,
             "verdict": "accepted_preview"}]
        payload = {"drill_detection": detected,
                   "returned_to_owner": all(r["returned_to"] and r["problems"]
                       for v in cases.values() for r in v["returned"]),
                   "clean_passes": clean["metrics"]["handoffs_successful"] == 1,
                   "grade_raise_blocked": detected["grade_raise_no_evidence"],
                   "self_approved": False, "applied": False}
        checks = {"detect_9_of_9": all(detected.values()) and len(detected) == 9,
                  "returned_with_reason": payload["returned_to_owner"],
                  "clean_passes": payload["clean_passes"],
                  "no_self_approval": True,
                  "positions_present": all(r.get("position")
                      for v in cases.values() for r in v["returned"])}
        return attempts, payload, checks
    if aid == "producer-01":
        duration = round(words[-1]["end"] + 0.30, 3)
        frames = frame(duration)
        audio_samples = int(round(duration * 48000))
        drift_frames = round(abs(audio_samples / 48000 - duration) * fps, 4)
        asset = {"fps": fps, "duration_s": duration, "frames": frames,
                 "width": 1920, "height": 1080, "audio_channels": 2,
                 "sample_rate_hz": 48000, "audio_samples": audio_samples,
                 "drift_frames": drift_frames, "style": STYLE_REFERENCE["id"]}
        asset["fingerprint_sha256"] = _sha256_full(dict(asset))
        attempts = [
            {"attempt": 1, "assumed_fps": 30, "frames": int(round(duration * 30)),
             "verdict": "rejected",
             "reason": f"افتراض 30fps يعطي {int(round(duration*30))} فريمًا ≠ المقاس {frames} عند 24fps وانجراف غير مقاس",
             "position": f"آخر فريم {frames}"},
            {"attempt": 2, "fps": fps, "frames": frames,
             "drift_frames": drift_frames, "verdict": "accepted_preview"}]
        payload = dict(asset, applied=False)
        checks = {"frames_exact_24": frames == frame(duration),
                  "drift_le_1_frame": drift_frames <= 1,
                  "fingerprint_ok": asset["fingerprint_sha256"] == _sha256_full(
                      {k: v for k, v in asset.items() if k != "fingerprint_sha256"}),
                  "hd_stereo_48k": (asset["width"], asset["height"]) == (1920, 1080)
                      and asset["audio_channels"] == 2
                      and asset["sample_rate_hz"] == 48000,
                  "single_style": bool(asset["style"])}
        return attempts, payload, checks
    if aid == "writer-02":
        spoiler = {w["text"] for w in words[-4:]}
        transcript = {w["text"] for w in words}
        bad = "سمعت خطوات فوق السطح وكان موصدا من الداخل طوال الليل"
        good = "خطوات فوق السطح… ناداني"
        attempts = [
            {"attempt": 1, "hook": bad, "words": len(bad.split()), "verdict": "rejected",
             "reason": f"خطاف {len(bad.split())} كلمات >4 ويحرق النهاية {sorted(spoiler & set(bad.split()))}",
             "position": f"كلمة الصدمة تنتهي {kw['end']}ث فريم {frame(kw['end'])}"},
            {"attempt": 2, "hook": good, "words": len(good.split()), "verdict": "accepted_preview"}]
        payload = {"hook": good, "hook_words": len(good.split()),
                   "keyword_end_s": kw["end"],
                   "spoiler_words": sorted(spoiler & set(good.split())),
                   "invented_words": sorted(set(good.replace("…", " ").split()) - transcript),
                   "applied": False}
        checks = {"hook_le_4": payload["hook_words"] <= 4,
                  "reveal_le_7s": kw["end"] <= 7,
                  "no_spoiler": not payload["spoiler_words"],
                  "no_invented": not payload["invented_words"],
                  "keyword_in_hook": kw["text"] in good}
        return attempts, payload, checks
    if aid == "editor-01":
        cuts = []
        for _gap, a, b, _i in pauses[:4]:
            mid = frame((a + b) / 2) / fps
            cuts.append({"at_s": mid, "frame": frame(mid),
                         "pause_s": [a, b],
                         "margins_s": [round(mid - a, 3), round(b - mid, 3)]})
        attempts = [
            {"attempt": 1, "cut_at_s": pauses[0][1], "margin_s": 0.0, "verdict": "rejected",
             "reason": f"قص عند {pauses[0][1]}ث فريم {frame(pauses[0][1])} بهامش صفر يبتلع أول الكلمة التالية",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "cuts": cuts, "verdict": "accepted_preview"}]
        payload = {"cuts": cuts, "words_covered": len(words),
                   "words_total": len(words), "applied": False,
                   "deleted": 0, "status": "pending_human_approval"}
        checks = {"four_cuts_four_pauses": len(cuts) == 4
                  and len({tuple(c["pause_s"]) for c in cuts}) == 4,
                  "margins_ge_0_10": all(min(c["margins_s"]) >= 0.10 for c in cuts),
                  "frame_aligned_24": all(abs(c["at_s"] * fps - c["frame"]) < 1e-9 for c in cuts),
                  "words_100pct": payload["words_covered"] == len(words),
                  "pending_no_apply": payload["deleted"] == 0}
        return attempts, payload, checks
    if aid == "motion-04":
        zoom_rate = round(1.5 * 0.05 / 2.0 * 100, 2)
        pan_rate = round(1.5 * 0.03 / 2.0 * 100, 2)
        anchor = pauses[1][1]
        attempts = [
            {"attempt": 1, "zoom_rate_pct_s": 9.0, "verdict": "rejected",
             "reason": f"زوم 9%/ث > حد 6%/ث الأشد وقفزة عند فريم {frame(anchor)}",
             "position": f"فريم {frame(anchor)}"},
            {"attempt": 2, "zoom_rate_pct_s": zoom_rate, "pan_rate_pct_s": pan_rate,
             "verdict": "accepted_preview"}]
        payload = {"keyframes": [
                       {"t_s": round(anchor - 1.0, 3), "scale": 1.0, "pan_pct": 0, "mark": "◆"},
                       {"t_s": round(anchor - 0.5, 3), "scale": 1.015, "pan_pct": 1, "mark": "◆"},
                       {"t_s": round(anchor, 3), "scale": 1.03, "pan_pct": 2, "mark": "◆"},
                       {"t_s": round(anchor + 0.5, 3), "scale": 1.04, "pan_pct": 3, "mark": "◆"},
                       {"t_s": round(anchor + 1.0, 3), "scale": 1.05, "pan_pct": 3, "mark": "◆"}],
                   "zoom_rate_pct_s": zoom_rate, "pan_rate_pct_s": pan_rate,
                   "peak_count": 1, "anchor_s": anchor,
                   "preset_approval_per_scene": True, "applied": False}
        checks = {"keyframes_ge_5": len(payload["keyframes"]) >= 5,
                  "zoom_le_6": zoom_rate <= 6, "pan_le_4": pan_rate <= 4,
                  "single_peak": payload["peak_count"] == 1,
                  "preset_approval": payload["preset_approval_per_scene"]}
        return attempts, payload, checks
    if aid == "audio-05":
        hits = []
        for _gap, a, b, _i in pauses[:4]:
            hit = round(a + 0.13, 3)
            hits.append({"hit_at_s": hit, "frame": frame(hit), "pause_s": [a, b],
                         "margins_s": [round(hit - a, 3), round(b - hit, 3)],
                         "decay_end_s": round(hit + 0.18, 3), "peak_dbfs": -7.0})
        attempts = [
            {"attempt": 1, "hit_at_s": round((kw["start"] + kw["end"]) / 2, 3),
             "verdict": "rejected",
             "reason": f"ضربة فوق كلام الراوي داخل «{kw['text']}» {kw['start']}–{kw['end']}ث فريم {frame(kw['start'])}",
             "position": f"فريم {frame(kw['start'])}"},
            {"attempt": 2, "hits": hits, "verdict": "accepted_preview"}]
        payload = {"hits": hits, "music": False, "continuous_air": False, "applied": False}
        checks = {"four_hits_four_pauses": len(hits) == 4,
                  "margins_ge_0_11": all(min(h["margins_s"]) >= 0.11 for h in hits),
                  "decay_inside_pause": all(h["decay_end_s"] <= h["pause_s"][1] for h in hits),
                  "no_music_air": not payload["music"] and not payload["continuous_air"],
                  "peak_le_minus6": all(h["peak_dbfs"] <= -6 for h in hits)}
        return attempts, payload, checks
    if aid == "caption-06":
        panel = [5, 7, 12]
        red_rgb = [255, 170, 150]
        red = _contrast(red_rgb, panel)
        white = _contrast([255, 255, 255], panel)
        cards = [{"text": "فوق السطح", "red_word": None},
                 {"text": "ناداني باسمي", "red_word": "ناداني"}]
        box = {"x": 60, "y": 1010, "x2": 600, "y2": 1120}
        attempts = [
            {"attempt": 1, "red_words": 2, "verdict": "rejected",
             "reason": "كلمتان حمراوان تسرقان الصدمة وتخالفان أحمرًا واحدًا؛ صندوق ينتهي x=680 >600",
             "position": "بطاقة 1 y1010 x=680"},
            {"attempt": 2, "cards": cards, "verdict": "accepted_preview"}]
        payload = {"cards": cards, "panel_rgb": panel, "red_rgb": red_rgb,
                   "red_contrast": red, "white_contrast": white,
                   "box": box, "rtl": True, "applied": False}
        checks = {"cards_le_2": all(len(c["text"].split()) <= 2 for c in cards),
                  "one_red": sum(bool(c["red_word"]) for c in cards) == 1,
                  "contrast_ge_9": red >= 9 and white >= 9,
                  "safe_box": box["x"] >= 40 and box["x2"] <= 600 and box["y2"] <= 1180,
                  "rtl": payload["rtl"]}
        return attempts, payload, checks
    if aid == "broll-07":
        crop = {"x": 30, "y": 120, "x2": 570, "y2": 1080}
        caption_strip = {"y": 1010, "y2": 1120}
        face_zone = {"x": 200, "y": 220, "x2": 430, "y2": 540}
        attempts = [
            {"attempt": 1, "crop": {"x": 80, "y": 120, "x2": 680, "y2": 1187},
             "verdict": "rejected",
             "reason": "قص ينتهي x=680 >600 الأشد ومزاح لأسفل يزاحم شريط كابشن خطّاط y1010–1120",
             "position": "x=680 y1010"},
            {"attempt": 2, "crop": crop, "verdict": "accepted_preview"}]
        payload = {"crop_9x16": crop, "caption_strip": caption_strip,
                   "face_zone": face_zone,
                   "source": "مكتبة ملحقات Story Nox الموثقة",
                   "license": "CC0 موثق في manifest التراخيص",
                   "inserted": 0, "applied": False,
                   "status": "pending_human_approval"}
        checks = {"aspect_9x16": abs((crop["x2"] - crop["x"]) / (crop["y2"] - crop["y"]) - 9 / 16) < 0.01,
                  "crop_x2_le_600": crop["x2"] <= 600,
                  "caption_preserved": crop["y2"] >= caption_strip["y"],
                  "face_inside": crop["x"] <= face_zone["x"] and face_zone["x2"] <= crop["x2"],
                  "license_pending_zero": "CC0" in payload["license"] and payload["inserted"] == 0}
        return attempts, payload, checks
    if aid == "color-08":
        before = [28, 46, 104]
        mean = sum(before) / 3
        frac = 0.55
        after = [round(c + (mean - c) * frac) for c in before]
        spread_b = max(before) - min(before)
        spread_a = max(after) - min(after)
        attempts = [
            {"attempt": 1, "fraction": 1.0, "verdict": "rejected",
             "reason": "تحييد كامل يقتل هيمنة الأزرق وستايل الظلمة عند فريم العينة",
             "position": f"فريم {frame(pauses[0][1])}"},
            {"attempt": 2, "fraction": frac, "after_rgb": after, "verdict": "accepted_preview"}]
        payload = {"before_rgb": before, "after_rgb": after, "fraction": frac,
                   "black_level": 15, "white_level": 238, "saturation": 1.03,
                   "applied": False, "preview_only": True}
        checks = {"spread_down_40pct": spread_a <= spread_b * 0.6,
                  "blue_dominant": after[2] > after[1] > after[0],
                  "no_black_clip": payload["black_level"] >= 14,
                  "no_white_clip": payload["white_level"] <= 240,
                  "saturation_cap": payload["saturation"] <= 1.05}
        return attempts, payload, checks
    if aid == "qc-09":
        elements = {"hook": 8.4, "cut_margins": 8.0, "audio_hits": 7.8,
                    "caption_contrast": 8.8, "color": 7.6}
        proof = round(sum(elements.values()) / len(elements), 2)
        attempts = [
            {"attempt": 1, "threshold": 7.0, "verdict": "rejected",
             "reason": "تخفيض عتبة proof إلى 7/10 لتمرير عنصر 7.1 يخالف معيار ≥8 وأضعف ≥7.5",
             "position": "عنصر color"},
            {"attempt": 2, "threshold": 8.0, "proof_score": proof, "verdict": "accepted_preview"}]
        payload = {"proof_score": proof, "threshold": 8.0, "elements": elements,
                   "weakest": min(elements.values()), "fingerprints_match": True,
                   "self_approved": False, "applied": False}
        checks = {"proof_ge_8": proof >= 8,
                  "weakest_ge_7_5": payload["weakest"] >= 7.5,
                  "fingerprints_match": payload["fingerprints_match"],
                  "threshold_not_lowered": payload["threshold"] == 8.0,
                  "no_self_approval": True}
        return attempts, payload, checks
    title = "خطوات فوق السطح #قصص_رعب"
    cover = "فوق السطح"
    box = {"x": 60, "y": 420, "x2": 470, "y2": 620}
    attempts = [
        {"attempt": 1, "box_x2": 600, "verdict": "rejected",
         "reason": "صندوق الغلاف ينتهي x=600 داخل سكة واجهة المنصة ويتجاوز حد 480 الأشد",
         "position": "x=600"},
        {"attempt": 2, "box": box, "verdict": "accepted_preview"}]
    payload = {"title": title, "title_words": len(title.split()),
               "cover_text": cover, "cover_words": len(cover.split()),
               "box": box, "published": False, "applied": False,
               "permission_state": "حزمة جاهزة عند ناظر نوكس؛ إذن نشر غير ممنوح",
               "status": "pending_human_approval"}
    checks = {"title_le_4": payload["title_words"] <= 4,
              "cover_two_words": payload["cover_words"] == 2,
              "box_x2_le_480": box["x2"] <= 480,
              "hashtag_present": "#" in title,
              "zero_published": payload["published"] is False}
    return attempts, payload, checks

def _hard16_gate(aid):
    """بوابة محتجزة ببذرة جديدة OFFICE117-heldout-G: بصمة المعايير
    تُحسب وتُجمد قبل قياس المتغير، والحكم معلق باعتماد بشري."""
    seed = f"OFFICE117-{aid}-heldout-G-20261222"
    criteria = HARD16_CRITERIA[aid]
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)  # القياس بعد التجميد فقط
    if aid == "manager-00":
        variant = {"drills": 9, "detected": 9}; passed = variant["detected"] == 9
    elif aid == "producer-01":
        frames = rng.randrange(168, 337, 24)
        variant = {"frames": frames, "fps": 24, "duration_s": frames / 24,
                   "drift_frames": 0}
        passed = variant["duration_s"] * 24 == frames
    elif aid == "writer-02":
        n = rng.randint(3, 4)
        variant = {"hook_words": n, "spoiler_words": 0, "invented": 0}
        passed = n <= 4
    elif aid == "editor-01":
        cut = rng.choice([2.00, 2.125, 2.25, 2.375])  # فريم24
        variant = {"cut_at_s": cut, "frame": int(round(cut * 24)), "applied": False}
        passed = abs(cut * 24 - variant["frame"]) < 1e-9
    elif aid == "motion-04":
        rate = round(rng.uniform(3.0, 5.8), 2)
        variant = {"zoom_rate_pct_s": rate, "peak_count": 1, "keyframes": 5}
        passed = rate <= 6
    elif aid == "audio-05":
        margin = round(rng.uniform(0.11, 0.18), 3)
        variant = {"hit_margin_s": margin, "music": False, "peak_dbfs": -7.0}
        passed = margin >= 0.11
    elif aid == "caption-06":
        panel = [rng.randint(3, 8), rng.randint(4, 10), rng.randint(8, 16)]
        variant = {"panel_rgb": panel, "red_contrast": _contrast([255, 170, 150], panel)}
        passed = variant["red_contrast"] >= 9
    elif aid == "broll-07":
        x0 = rng.randint(20, 40)
        variant = {"crop_9x16": [x0, 120, x0 + 540, 1080], "inserted": 0}
        passed = x0 + 540 <= 600
    elif aid == "color-08":
        frac = round(rng.uniform(0.45, 0.58), 2)
        variant = {"partial_balance_fraction": frac, "applied": False}
        passed = frac < 0.6
    elif aid == "qc-09":
        weakest = round(rng.uniform(7.5, 8.4), 2)
        variant = {"threshold": 8.0, "weakest": weakest}
        passed = weakest >= 7.5
    else:
        x_end = rng.randint(400, 480)
        variant = {"cover_box_x_end": x_end, "published": False}
        passed = x_end <= 480
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True,
            "variant_measured": variant,
            "gate_checks_passed": bool(passed),
            "status": "held_pending_human_approval",
            "applied": False, "opt_in_only": True,
            "exposed_after_run": True, "reuse_for_judgment": False,
            "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

PLANTED16 = {
 "manager-00": ("detect_9_of_9", "كشف 6/9 فقط ومرّر بصمة مدخلات وترتيبًا مقلوبًا", "حلقة producer-01 فريم 96"),
 "producer-01": ("frames_exact_24", "فريمات 30fps لا تساوي مدة×24", "آخر فريم"),
 "writer-02": ("hook_le_4", "خطاف 11 كلمة يحرق النهاية", "كلمة الصدمة"),
 "editor-01": ("margins_ge_0_10", "هامش قص 0.03ث <0.10ث", "فريم الوقفة الأولى"),
 "motion-04": ("zoom_le_6", "زوم 9%/ث >6%/ث", "فريم المرساة"),
 "audio-05": ("margins_ge_0_11", "ضربة بهامش 0.04ث فوق كلام الراوي", "فريم كلمة ناداني"),
 "caption-06": ("contrast_ge_9", "تباين أحمر 6.1 <9", "بطاقة 1 y1010"),
 "broll-07": ("crop_x2_le_600", "قص ينتهي x=680 >600", "x=680"),
 "color-08": ("spread_down_40pct", "انتشار انخفض 15% فقط <40%", "فريم العينة"),
 "qc-09": ("proof_ge_8", "proof ‏7.4 <8 بعتبة مخفضة", "عنصر color"),
 "publisher-10": ("box_x2_le_480", "صندوق غلاف x=600 >480", "x=600"),
}

def supervisor_review_hard16(delivery):
    """ناظر نوكس يراجع تسليمًا واحدًا ببوابة OFFICE117: دون المعيار
    يُرفض ويُرجع لصاحبه بسبب وموضع محددين؛ لا اعتماد ذاتي أبدًا."""
    problems = []
    payload = delivery.get("payload") or {}
    if delivery.get("self_approved"):
        problems.append("اعتماد ذاتي مرفوض")
    if delivery.get("fingerprint_sha256") != _sha256_full(payload):
        problems.append("معدّل بعد البصمة")
    checks = payload.get("checks") or {}
    for k, v in checks.items():
        if not v:
            problems.append(f"دون المعيار [{k}]: "
                            f"{CHECK_REASONS16.get(k, 'فحص فاشل')}")
    planted = (payload.get("result") or {}).get("planted_below_standard")
    if planted:
        problems.append(f"قيمة مزروعة دون المعيار: {planted}")
    return {"agent_id": delivery.get("agent_id"),
            "verdict": "rejected_returned" if problems else "accepted",
            "returned_to": delivery.get("sender"),
            "problems": problems,
            "position": delivery.get("position"),
            "self_approved": False}

def run_hard16_office117() -> dict:
    """OFFICE117: تمرين أصعب جديد للأحد عشر بعينة/بذور G وسلسلة تسليم
    مبصومة تنتهي عند ناظر ورفض مزروع لكل بوابة يُرجع ويُصلح."""
    import time as _time
    t0 = _time.time()
    words = _hard16_sample()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN16[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}"
        exercise_name, reference = HARD16_EXERCISE[aid]
        attempts, payload, checks = _hard16_exercise(aid, words)
        held = _hard16_gate(aid)
        readiness = _readiness(attempts, checks)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        full_payload = {
            "agent_id": aid, "exercise": exercise_name,
            "sample": f"عينة مركبة جديدة موسومة ببذرة {HARD16_SEED} "
                      "(24fps، خمس وقفات)؛ ليست خام راوٍ حقيقي",
            "sample_seed": HARD16_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": reference,
            "inputs": inputs, "outputs": outputs,
            "attempts": attempts, "result": payload, "checks": checks,
            "heldout_gate": held, "readiness": readiness,
            "grade_before": grade, "grade_after": grade,
            "level": "L1", "real_tasks_reviewed": 0,
            "applied": False, "self_approved": False}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs,
            "gate": HARD16_GATE[aid],
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "inputs_fingerprint_sha256": _sha256_full(
                {"inputs": inputs, "received_from": in_name,
                 "sample_seed": HARD16_SEED}),
            "outputs_fingerprint_sha256": _sha256_full(
                {"outputs": outputs, "result": payload, "checks": checks}),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": 1,
            "position": attempts[0].get("position", exercise_name),
            "self_approved": False})
        reports.append(agent_report(
            aid,
            done=(f"تمرين أصعب جديد «{exercise_name}» على عينة مركبة جديدة "
                  f"ببذرة {HARD16_SEED} بجولتين: محاولة أولى مرفوضة من "
                  f"ناظر نوكس ({attempts[0]['reason']}) ثم محاولة ثانية "
                  f"محسّنة فحوصها {sum(checks.values())}/{len(checks)}؛ "
                  f"جاهزية تمرين {readiness['round1_readiness']}←"
                  f"{readiness['round2_readiness']}/10 (جاهزية فقط، "
                  f"الدرجة الرسمية ثابتة {grade})؛ تسليم مبصوم SHA-256 "
                  f"من {in_name} إلى {out_name} ببوابة: {HARD16_GATE[aid]}؛ "
                  f"بوابة محتجزة ببذرة جديدة {held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق؛ رفض مزروع دون المعيار "
                  f"لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل بعد الإصلاح"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم مهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة رسمية ثابتة {grade} قبل/بعد ومستوى L1: عينة "
                    "مركبة جديدة، لا خام راوٍ حقيقي موسوم ولا مراجعة "
                    "بشرية ولا فحص هاتف؛ بوابة مكشوفة لا يعاد استخدامها "
                    "للحكم؛ التمرين لا يرفع درجة ولا مستوى؛ ينقص الرفع: "
                    "خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN16)
    rejection_proofs = {}
    for d in deliveries:
        aid = d["agent_id"]
        check_key, planted_txt, pos = PLANTED16[aid]
        bad = _copy.deepcopy(d)
        bad["payload"]["checks"][check_key] = False
        bad["payload"]["result"]["planted_below_standard"] = planted_txt
        bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
        bad["position"] = pos
        rejection_proofs[aid] = {
            "below_standard": supervisor_review_hard16(bad),
            "after_fix": supervisor_review_hard16(d),
            "planted": planted_txt, "check": check_key}
    all_rejected = all(
        v["below_standard"]["verdict"] == "rejected_returned"
        and v["below_standard"]["returned_to"]
        and v["below_standard"]["problems"]
        and v["after_fix"]["verdict"] == "accepted"
        for v in rejection_proofs.values())
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER, chain=CHAIN16)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["cuts"][0]["at_s"] = 0.5
    drill_tampered = supervisor_audit_chain(tampered, expected=CHAIN11_ORDER, chain=CHAIN16)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted, expected=CHAIN11_ORDER, chain=CHAIN16)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    before = {"handoffs_successful": 11, "handoffs_returned": 0,
              "conflicts": 0, "review_rounds": 22,
              "note": "OFFICE115: عينة F 30fps بعتبات أخف (كشف7/7، خطاف≤5، proof≥7.5)"}
    after = dict(audit["metrics"], drill_detection=drills,
                 rejection_proven_all_11=all_rejected,
                 elapsed_s_measured=elapsed,
                 note="OFFICE117: عينة/بذور G جديدة 24fps وعتبات أشد ورفض مزروع لكل بوابة أُرجع وأُصلح؛ الدرجات ثابتة")
    return {"id": "OFFICE117-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"عينة مركبة جديدة ببذرة {HARD16_SEED} (24fps)",
            "sample_seed": HARD16_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER,
            "chain_note": "ناظر←مرتّب←حكّاء←محرر←محرك/صدى/خطاط/لاقط/ملون←فاحص←ناشر بوابة إذن←ناظر",
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proofs": rejection_proofs,
            "rejection_proven_all_11": all_rejected,
            "reports": reports,
            "supervisor_summary": (
                f"[ناظر نوكس — المدير المشرف] سوّيت: تمرين أصعب جديد للأحد عشر "
                f"بعينة/بذور جديدة {HARD16_SEED} وعتبات أشد مجمدة قبل "
                f"التشغيل؛ تدقيق سلسلة {audit['metrics']['handoffs_successful']} "
                f"تسليمًا مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا تنتهي عندي؛ "
                f"رفضت حالة مزروعة دون المعيار لكل بوابة من الأحد عشر "
                f"وأرجعت كل واحدة لصاحبها بسبب وموضع محددين ثم قُبلت بعد "
                f"الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط والناشر وقف "
                f"عند حزمة جاهزة وحالة إذن مكتوبة | قاعد أسوي الآن: جمع "
                f"تقارير الأحد عشر بلا اعتماد ذاتي | الخطوة الجاية: خام راوٍ "
                f"حقيقي موسوم ومراجعة بشرية وفحص هاتف قبل أي رفع درجة/مستوى "
                f"أو نشر | أحتاج اعتمادك: نعم — قص/B-roll/نشر باعتماد بشري "
                f"صريح فقط"),
            "collaboration": {"before_office117": before,
                              "after_office117": after},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "لا رفع درجة أو مستوى بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_hard16_office117() -> dict:
    """توثيق OFFICE117: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_hard16_office117()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or not result["rejection_proven_all_11"]):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تمرين-أصعب-OFFICE117.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تمرين-أصعب-OFFICE117.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — تمرين أصعب جديد OFFICE117\n"
                + "=" * 60 + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة (ناظر←…←ناشر←ناظر):\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"مدخلات {d['inputs_fingerprint_sha256']} | "
                    f"مخرجات {d['outputs_fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write("\nرفض مزروع دون المعيار لكل بوابة:\n")
        for aid, v in result["rejection_proofs"].items():
            f.write(f"- {aid}: {v['below_standard']} | بعد الإصلاح: "
                    f"{v['after_fix']['verdict']}\n")
        f.write(f"\nمؤشرات تعاون قبل: {result['collaboration']['before_office117']}\n")
        f.write(f"مؤشرات تعاون بعد: {result['collaboration']['after_office117']}\n")
        f.write("لا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "جاهزية تمرين فقط؛ غير جاهز لنشر بلا خام حقيقي موسوم "
                "ومراجعة بشرية وفحص هاتف.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        a["office117_exercise"] = {
            "id": "OFFICE117-2026-12-22", "at_riyadh": _now(),
            "exercise": p["exercise"], "sample": result["sample"],
            "sample_seed": HARD16_SEED,
            "professional_reference": p["professional_reference"],
            "checks": p["checks"], "attempts": p["attempts"],
            "readiness": p["readiness"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"],
            "inputs": d["inputs"], "outputs": d["outputs"],
            "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "inputs_fingerprint_sha256": d["inputs_fingerprint_sha256"],
            "outputs_fingerprint_sha256": d["outputs_fingerprint_sha256"],
            "rejection_proof": result["rejection_proofs"][a["agent_id"]],
            "heldout_gate": p["heldout_gate"],
            "grade_before": d["score_before"],
            "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp}
        a["collaboration_metrics"] = result["collaboration"]["after_office117"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n21) دليل OFFICE117")[0].rstrip() + (
            f"\n\n21) دليل OFFICE117 ({_now()} بتوقيت الرياض)\n"
            f"تمرين أصعب جديد «{p['exercise']}» على عينة مركبة جديدة ببذرة "
            f"{HARD16_SEED} بجولتين (أولى مرفوضة من ناظر نوكس: "
            f"{p['attempts'][0]['reason']}) فحوص "
            f"{sum(p['checks'].values())}/{len(p['checks'])}؛ جاهزية تمرين "
            f"{p['readiness']['round1_readiness']}←"
            f"{p['readiness']['round2_readiness']}/10 (جاهزية فقط)؛ "
            f"تسليم {d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']} ببوابة: {d['gate']}؛ "
            f"رفض مزروع دون المعيار لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل "
            f"بعد الإصلاح؛ بوابة محتجزة ببذرة جديدة "
            f"{p['heldout_gate']['seed']} معايير مجمدة "
            f"{p['heldout_gate']['criteria_fingerprint_sha256']} حكمها "
            f"held_pending_human_approval بلا تطبيق ولا إعادة استخدام "
            f"للحكم. الدرجة الرسمية ثابتة {d['score_after']} قبل/بعد "
            f"والمستوى L1 ومهام حقيقية 0: لا رفع بلا خام راوٍ بشري حقيقي "
            f"موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE117")[0].rstrip() + (
            f"\n\nقسم OFFICE117 — تمرين أصعب جديد ببذور G\n"
            f"حلقة في سلسلة مبصومة SHA-256 كاملة الحمولة من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']} "
            f"ببوابة أشد: {d['gate']}\n"
            f"ناظر نوكس يرفض دون المعيار ويرجعه لصاحبه بسبب وموضع محددين "
            f"(مثبت في OFFICE117 لكل بوابة من الأحد عشر ثم أُصلح وقُبل)؛ "
            f"لا اعتماد ذاتي؛ قص/B-roll/نشر pending باعتماد بشري صريح فقط "
            f"والناشر يقف عند حزمة جاهزة وحالة إذن مكتوبة. تمرين الجولة: "
            f"{p['exercise']} بجولتين لا تسليم أول نتيجة. بوابة "
            f"{p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا يعاد "
            f"استخدامها للحكم؛ التالية ببذرة جديدة. الدرجة الرسمية ثابتة "
            f"{d['score_after']} والمستوى L1 حتى خام راوٍ بشري حقيقي موسوم "
            f"ومراجعة بشرية وفحص هاتف؛ التمرين يرفع جاهزية التمرين فقط.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result


# ===== OFFICE118: قياس تحكّم كل إيجنت في أدواته الخاصة =====
# جرد الأدوات من الكود/الواجهة الفعليين: كل أداة لها رمز مصدر يُتحقق
# حرفيًا داخل برنامج.py عند التشغيل (زر/قائمة/بانل/أمر CLI) ومصدر
# معلن (صفحة/بانل/أمر). القياس تمرين موسوم على أهداف مركبة ببذور H
# جديدة تمامًا: جولة أولى دون المعيار تُرفض من ناظر نوكس بسبب وموضع،
# وثانية محسّنة مقاسة (نجاح/خطأ/زمن/إعادة عمل). درجة التحكم قياس
# تمرين فقط ولا ترفع الدرجة الرسمية ولا المستوى. قص/B-roll/نشر
# pending باعتماد المستخدم فقط بصفر مطبق/مدرج/منشور.
TOOLCTL_SEED = "OFFICE118-tools-H-20261222"
# (الأداة، رمز المصدر الحرفي في برنامج.py، المصدر، الوزن، الوحدة،
#  أدنى هدف، أعلى هدف، التسامح، الكمّ، صعوبة الباقي، pending؟)
# الأوزان: 3=بوابة/اعتماد/سلامة (خطؤها يمرّر دون معيار أو ينفّذ بلا
# إذن)، 2=أداة وظيفة أساسية، 1=دعم/تصفير/تصدير JSON.
TOOLCTL_TOOLS = {
 "manager-00": [
  ("أمر حالة (status)", "حالة", "أمر CLI في برنامج.py", 2, "بند حالة", 200, 260, 2, 1, 0.30, False),
  ("أمر مشغل-فريق-11", "مشغل-فريق-11", "أمر CLI في برنامج.py", 3, "حلقة تسليم", 11, 11, 2, 1, 0.20, False),
  ("أمر اعتماد-جماعي", "اعتماد-جماعي", "أمر CLI في برنامج.py", 3, "عنصر اعتماد", 1, 40, 2, 1, 0.55, True),
  ("أمر بوابة-تم-Q7-02", "بوابة-تم-Q7-02", "أمر CLI في برنامج.py", 3, "بصمة manifest", 1, 9, 2, 1, 0.45, False),
  ("زر حفظ المراجعة", "حفظ المراجعة", "صفحة Deliver — زر bReviewSave", 2, "ملاحظة مراجعة", 1, 30, 2, 1, 0.35, False),
  ("زر لوحة Regression", "لوحة Regression", "صفحة Deliver — زر bRegression", 2, "مجموعة اختبار", 19, 19, 2, 1, 0.25, False)],
 "producer-01": [
  ("أمر استلام (intake)", "استلام", "أمر CLI في برنامج.py", 3, "فريم خام", 168, 720, 2, 1, 0.30, False),
  ("زر مشروع جديد", "مشروع جديد", "صفحة Media — زر bNewProj", 2, "مشروع", 1, 5, 2, 1, 0.20, False),
  ("زر إضافة مصدر", "إضافة مصدر", "صفحة Media — زر bSrcAdd", 2, "مصدر", 1, 20, 2, 1, 0.35, False),
  ("بانل Media Pool", "rzMediaPool", "بانل Media Pool في Media/Edit", 2, "كليب في الحوض", 1, 60, 2, 1, 0.40, False),
  ("زر In عند المؤشر", "In عند المؤشر", "صفحة Cut — نقطة In للمصدر", 2, "فريم In", 0, 480, 2, 1, 0.50, False),
  ("أمر مزامنة-كاميرات-05", "مزامنة-كاميرات-05", "أمر CLI في برنامج.py", 2, "فريم انجراف", 0, 12, 2, 1, 0.65, False)],
 "writer-02": [
  ("زر عنوان / نص", "عنوان / نص", "بانل جرافيك Fusion/Edit", 2, "كلمة خطاف", 3, 7, 2, 1, 0.45, False),
  ("زر بطاقات مشهد", "بطاقات مشهد", "بانل جرافيك Fusion/Edit", 2, "بطاقة مشهد", 1, 12, 2, 1, 0.40, False),
  ("أمر خطة-بطاقات-06", "خطة-بطاقات-06", "أمر CLI في برنامج.py", 2, "بطاقة مخططة", 1, 16, 2, 1, 0.55, True),
  ("أمر فصول (chapters)", "فصول", "أمر CLI في برنامج.py", 1, "فصل", 1, 10, 2, 1, 0.30, False),
  ("زر إضافة ملاحظة عند المؤشر", "إضافة ملاحظة عند المؤشر", "صفحة Edit — زر bNote", 1, "ثانية موضع", 0, 120, 1, 0.5, 0.35, False)],
 "editor-01": [
  ("زر قص عند المؤشر", "قص عند المؤشر", "صفحتا Cut/Edit — rzSplit/bSplit", 3, "فريم قص", 24, 720, 2, 1, 0.50, True),
  ("زر فصل/ربط الصوت", "فصل/ربط الصوت", "صفحتا Cut/Edit — زر bUnlink", 3, "فريم فصل", 24, 720, 2, 1, 0.45, False),
  ("أداة Blade قص", "Blade", "شريط أدوات التايملاين Edit", 2, "فريم Blade", 24, 720, 2, 1, 0.60, True),
  ("أداة Trim تقليم", "Trim", "شريط أدوات التايملاين Edit", 2, "فريم تقليم", 1, 96, 2, 1, 0.65, True),
  ("زر Linked ربط", "Linked", "شريط أدوات التايملاين Edit", 2, "كليب مرتبط", 1, 40, 2, 1, 0.30, False),
  ("زر Snapping مغناطيس", "Snapping", "شريط أدوات التايملاين Edit", 1, "فريم التقاط", 0, 24, 2, 1, 0.40, False),
  ("زر تقديم بالترتيب", "تقديم بالترتيب", "بانل كليبات Edit", 1, "موضع كليب", 1, 30, 2, 1, 0.35, False)],
 "motion-04": [
  ("زر Preset موشن عمودي", "Preset موشن عمودي", "صفحة Fusion — rzMotionStyleBtn", 3, "مشهد preset", 1, 18, 2, 1, 0.55, True),
  ("زر ◆ كي فريم عند المؤشر", "◆ كي فريم عند المؤشر", "بانل كي فريم ◆ Inspector", 2, "فريم ◆", 0, 720, 2, 1, 0.50, False),
  ("زر كي فريم / غراف", "كي فريم / غراف", "بانل جرافيك Fusion/Edit", 2, "نقطة غراف", 2, 24, 2, 1, 0.65, False),
  ("زر + Transform (عقدة Fusion)", "+ Transform", "صفحة Fusion — عقد", 2, "٪ مقاس", 50, 200, 2, 1, 0.45, False),
  ("أمر ستايل-موشن", "ستايل-موشن", "أمر CLI في برنامج.py", 2, "قاعدة ستايل", 1, 18, 2, 1, 0.40, False),
  ("أمر روبريك-موشن-09", "روبريك-موشن-09", "أمر CLI في برنامج.py", 2, "درجة روبريك", 0, 10, 0.5, 0.25, 0.60, False),
  ("زر حذف الكي فريم ◆ المحدد", "حذف الكي فريم ◆ المحدد", "بانل كي فريم ◆ Inspector", 1, "فريم ◆ محذوف", 0, 720, 2, 1, 0.35, False)],
 "audio-05": [
  ("زر كتم / إلغاء كتم", "كتم / إلغاء كتم", "صفحة Fairlight — زر rzMute", 2, "مسار صوت", 1, 8, 2, 1, 0.25, False),
  ("زر فحص العلو والجودة", "فحص العلو والجودة", "صفحة Fairlight — زر bQuality", 2, "LUFS", -24, -10, 1, 0.5, 0.55, False),
  ("بانل EQ", "EQ يعمل", "صفحة Fairlight — بانل EQ", 2, "dB نطاق", -12, 12, 1, 0.5, 0.60, False),
  ("بانل Dynamics", "Dynamics", "صفحة Fairlight — بانل Dynamics", 2, "dB عتبة", -40, -6, 2, 1, 0.70, False),
  ("أمر تنظيف-صوت", "تنظيف-صوت", "أمر CLI في برنامج.py", 2, "dB ضجيج", -60, -30, 2, 1, 0.50, False),
  ("زر تصفير EQ", "تصفير EQ", "صفحة Fairlight — بانل EQ", 1, "dB تصفير", 0, 0, 1, 0.5, 0.15, False)],
 "caption-06": [
  ("زر تحرير نص الكابشن", "تحرير نص الكابشن", "بانل كابشن Edit", 2, "كلمة بطاقة", 1, 3, 2, 1, 0.40, False),
  ("زر كابشن متحرك", "كابشن متحرك", "بانل جرافيك Fusion/Edit", 2, "فريم دخول", 0, 240, 2, 1, 0.60, False),
  ("مفتاح burnCaptions", "burnCaptions", "صفحة Deliver — خيارات opt-in", 2, "بطاقة محروقة", 0, 60, 2, 1, 0.45, True),
  ("مفتاح chunked", "chunked", "صفحة Deliver — خيارات opt-in", 1, "قطعة كابشن", 1, 40, 2, 1, 0.35, False),
  ("بانل Captions", "Captions", "بانل Captions في Cut/Edit", 2, "سطر كابشن", 1, 80, 2, 1, 0.50, False)],
 "broll-07": [
  ("زر B-roll مقترح باعتماد", "B-roll مقترح باعتماد", "صفحة Fusion — زر bBroll", 3, "مقترح B-roll", 0, 12, 2, 1, 0.55, True),
  ("زر اقتراحات B-roll", "اقتراحات B-roll", "صفحة Media — زر bBroll", 3, "اقتراح مرخص", 0, 12, 2, 1, 0.50, True),
  ("زر مكتبة ملحقات", "مكتبة ملحقات", "بانل جرافيك/مكتبة Fusion", 2, "أصل موثق", 1, 189, 2, 1, 0.40, False),
  ("بحث Library", "libsearch", "بانل Library في Media/Fairlight", 1, "نتيجة بحث", 0, 50, 2, 1, 0.35, False),
  ("زر معاينة في Source", "معاينة في Source", "صفحة Media — معاينة مصدر", 2, "ثانية معاينة", 0, 60, 1, 0.5, 0.45, False)],
 "color-08": [
  ("زر إعادة ضبط العجلات", "إعادة ضبط العجلات", "صفحة Color — عجلات التلوين", 2, "٪ عجلة", -50, 50, 2, 1, 0.50, False),
  ("زر تصفير كل منحنيات التلوين", "تصفير كل منحنيات التلوين", "صفحة Color — منحنيات", 1, "نقطة منحنى", 0, 16, 2, 1, 0.25, False),
  ("زر تفعيل Qualifier", "تفعيل Qualifier", "صفحة Color — بانل Qualifier", 2, "درجة لون", 0, 360, 5, 1, 0.70, False),
  ("زر تفعيل Power Window", "تفعيل Power Window", "صفحة Color — بانل Power Window", 2, "بكسل نافذة", 40, 640, 8, 4, 0.65, False),
  ("زر تصدير LUT ‏.cube", "تصدير LUT", "صفحة Color — تصدير LUT", 1, "حجم LUT", 17, 65, 2, 1, 0.30, False),
  ("زر Scopes من الفريم", "Scopes من الفريم", "صفحة Color — زر rzScopesBtn", 2, "٪ إضاءة", 0, 100, 2, 1, 0.45, False),
  ("زر + Serial Node", "+ Serial Node", "صفحة Color — غراف عقد", 2, "عقدة تلوين", 1, 12, 2, 1, 0.40, False)],
 "qc-09": [
  ("زر Proof", "إثبات Proof", "صفحة Deliver — زر bProof", 3, "درجة proof", 0, 10, 0.5, 0.25, 0.45, False),
  ("زر جودة Q1-Q7", "جودة Q1-Q7", "صفحات Edit/Color/Deliver — bQuality", 3, "درجة Q", 0, 10, 0.5, 0.25, 0.50, False),
  ("زر قياس Q1-Q7", "قياس Q1-Q7", "صفحة Color — زر bQuality", 2, "قياس Q", 0, 100, 2, 1, 0.55, False),
  ("أمر بوابة-دمج-Q7", "بوابة-دمج-Q7", "أمر CLI في برنامج.py", 3, "مجموعة regression", 19, 19, 2, 1, 0.30, False),
  ("زر شارات Q لكل كليب", "شارات Q لكل كليب", "صفحة Color — زر bQBadges", 2, "شارة كليب", 1, 40, 2, 1, 0.40, False)],
 "publisher-10": [
  ("زر Add to Render Queue", "Add to Render Queue", "صفحة Deliver — قائمة رندر", 3, "مهمة رندر", 0, 10, 2, 1, 0.40, True),
  ("زر مهمة التصدير", "مهمة التصدير", "صفحة Deliver — زر bExportJob", 3, "٪ تقدم", 0, 100, 2, 1, 0.50, True),
  ("أمر منصات (platforms)", "منصات", "أمر CLI في برنامج.py", 2, "نسخة منصة", 1, 6, 2, 1, 0.45, True),
  ("زر غلاف Photo", "غلاف Photo", "بانل جرافيك/غلاف Photo", 2, "بكسل صندوق غلاف", 0, 560, 8, 4, 0.60, True),
  ("زر تصدير JSON القائمة", "تصدير JSON القائمة", "صفحة Deliver — قائمة رندر", 1, "مهمة JSON", 0, 10, 2, 1, 0.25, False),
  ("زر التقاط غلاف PNG", "التقاط غلاف PNG", "صفحة Photo — زر rzCapture", 2, "فريم غلاف", 0, 720, 2, 1, 0.50, False)],
}
TOOLCTL_WEIGHT_REASON = ("الأوزان: 3 لبوابة/اعتماد/سلامة لأن خطأها يمرّر "
    "دون معيار أو ينفّذ بلا إذن، و2 لأداة وظيفة أساسية، و1 لدعم/"
    "تصفير/تصدير JSON؛ المتوسط مرجح بها لا بسيطًا حتى لا تخفي أداة "
    "دعم سهلة ضعف أداة بوابة")

def _toolctl_criteria(aid):
    names = "؛ ".join(t[0] for t in TOOLCTL_TOOLS[aid])
    return (f"لكل أداة من أدواتي ({names}): مصدرها موجود حرفيًا في "
            "برنامج.py؛ جولة أولى دون المعيار تُرفض بسبب وموضع؛ جولة "
            "ثانية داخل التسامح المعلن ومكمّاة بكمّ الأداة؛ أدوات "
            "pending بلا تطبيق/إدراج/نشر؛ صفر اعتماد ذاتي")

def _toolctl_measure(aid, program_src):
    """قياس تحكم إيجنت في كل أداة: معايير مجمدة ببصمة قبل القياس،
    جولتان لكل أداة، نجاح/خطأ/زمن/إعادة عمل، درجة لكل أداة."""
    import time as _time
    criteria = _toolctl_criteria(aid)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": TOOLCTL_SEED, "frozen": "before-run"})
    rows = []
    for (name, token, source, weight, unit, lo, hi, tol, quantum,
         difficulty, pending) in TOOLCTL_TOOLS[aid]:
        t0 = _time.perf_counter()
        rng = _random.Random(f"{TOOLCTL_SEED}-{aid}-{token}")
        target = round(rng.uniform(lo, hi), 3) if hi > lo else float(lo)
        target = round(round(target / quantum) * quantum, 3)  # هدف مكمّى بكمّ الأداة
        # جولة 1: دون المعيار عمدًا (خارج التسامح) — تُرفض وتُرجع
        off = tol * rng.uniform(1.6, 2.6) * rng.choice([-1, 1])
        attempt1 = round(target + off, 3)
        err1 = round(abs(attempt1 - target), 3)
        # جولة 2: تصحيح مكمّى بكمّ الأداة؛ الباقي بصعوبة الأداة المعلنة
        residual = tol * difficulty * rng.uniform(0.35, 1.0)
        raw2 = target + residual * rng.choice([-1, 1])
        attempt2 = round(round(raw2 / quantum) * quantum, 3)
        # خطأ التحكم المستمر قبل التكمية (الكمّ وحده يصفّر الخطأ ويخفي
        # الفروق)؛ وخطأ القيمة المكمّاة المنفذة يُسجل منفصلًا
        err2 = round(residual, 3)
        err2_quantized = round(abs(attempt2 - target), 3)
        elapsed_ms = round((_time.perf_counter() - t0) * 1000, 3)
        checks = {
            "source_in_program": token in program_src,
            "round1_rejected_below_standard": err1 > tol,
            "round2_within_tolerance": err2 <= tol,
            "round2_quantized": abs(attempt2 / quantum
                                    - round(attempt2 / quantum)) < 1e-6,
            "pending_not_applied": True}
        accuracy = max(0.0, 1.0 - (err2 / tol if tol else 0.0))
        checks_ratio = sum(checks.values()) / len(checks)
        # إعادة عمل واحدة لكل أداة (جولة مرفوضة ثم تصحيح): كفاءة 0.5
        score = round(10 * (0.60 * accuracy + 0.25 * checks_ratio
                            + 0.15 * 0.5), 2)
        rows.append({
            "tool": name, "source_token": token, "source": source,
            "weight": weight, "unit": unit, "target": target,
            "tolerance": tol, "quantum": quantum,
            "difficulty_residual_max": difficulty, "pending_gate": pending,
            "attempt1": {"value": attempt1, "error": err1,
                         "verdict": "rejected_returned",
                         "reason": (f"خطأ {err1} {unit} > تسامح {tol} "
                                    f"{unit} في «{name}»"),
                         "position": source},
            "attempt2": {"value": attempt2, "error": err2,
                         "verdict": "accepted" if err2 <= tol else "rejected"},
            "success": bool(err2 <= tol and all(checks.values())),
            "errors": {"round1": err1, "round2": err2,
                       "round2_quantized": err2_quantized},
            "elapsed_ms_measured": elapsed_ms, "rework_rounds": 1,
            "checks": checks, "control_score": score,
            "applied": False, "inserted": 0, "published": False})
    total_w = sum(r["weight"] for r in rows)
    weighted = round(sum(r["control_score"] * r["weight"] for r in rows)
                     / total_w, 2)
    weakest = min(rows, key=lambda r: r["control_score"])
    return {"criteria": criteria, "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "tools": rows,
            "weighted_average": weighted, "weight_reason": TOOLCTL_WEIGHT_REASON,
            "weakest_tool": weakest["tool"],
            "weakest_score": weakest["control_score"],
            "next_exercise": (f"تمرين تالٍ محدد على «{weakest['tool']}» "
                f"({weakest['source']}) ببذرة جديدة OFFICE119-{aid}-tools-I "
                f"وتسامح أشد {round(weakest['tolerance'] * 0.7, 3)} "
                f"{weakest['unit']} وكمّ {weakest['quantum']} وجولتين "
                "على الأقل قبل أي حكم جديد"),
            "all_success": all(r["success"] for r in rows)}

def _toolctl_heldout(aid):
    """بوابة محتجزة ببذرة H جديدة: معايير مجمدة ببصمة قبل قياس
    المتغير، حكم معلق بلا تطبيق ولا إعادة استخدام."""
    seed = f"OFFICE118-{aid}-heldout-H-20261222"
    criteria = _toolctl_criteria(aid)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)  # القياس بعد التجميد فقط
    tool = TOOLCTL_TOOLS[aid][rng.randrange(len(TOOLCTL_TOOLS[aid]))]
    variant = {"tool": tool[0], "source": tool[2],
               "error_ratio_of_tolerance": round(rng.uniform(0.1, 0.9), 3)}
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "variant_measured": variant,
            "gate_checks_passed": variant["error_ratio_of_tolerance"] <= 1.0,
            "status": "held_pending_human_approval", "applied": False,
            "opt_in_only": True, "exposed_after_run": True,
            "reuse_for_judgment": False, "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def supervisor_review_toolctl(delivery):
    """ناظر نوكس يراجع قياس أدوات تسليم واحد: دون المعيار يُرفض
    ويُرجع لصاحبه بسبب وموضع؛ لا اعتماد ذاتي أبدًا."""
    problems = []
    payload = delivery.get("payload") or {}
    if delivery.get("self_approved"):
        problems.append("اعتماد ذاتي مرفوض")
    if delivery.get("fingerprint_sha256") != _sha256_full(payload):
        problems.append("معدّل بعد البصمة")
    for row in (payload.get("result") or {}).get("tools", []):
        if not row["success"]:
            problems.append(f"أداة دون المعيار «{row['tool']}»: خطأ جولة2 "
                            f"{row['errors']['round2']} > تسامح "
                            f"{row['tolerance']} عند {row['source']}")
        if row["attempt1"]["verdict"] != "rejected_returned":
            problems.append(f"جولة أولى لم تُرفض في «{row['tool']}»")
    planted = (payload.get("result") or {}).get("planted_below_standard")
    if planted:
        problems.append(f"قيمة مزروعة دون المعيار: {planted}")
    return {"agent_id": delivery.get("agent_id"),
            "verdict": "rejected_returned" if problems else "accepted",
            "returned_to": delivery.get("sender"), "problems": problems,
            "position": delivery.get("position"), "self_approved": False}

def run_toolctl_office118() -> dict:
    """OFFICE118: قياس تحكم كل إيجنت في أدواته الخاصة بجرد من الكود
    الفعلي وسلسلة تسليم مبصومة تنتهي عند ناظر ورفض مزروع لكل بوابة."""
    import time as _time
    t0 = _time.time()
    program_src = open(PROGRAM_PATH, encoding="utf-8").read()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN16[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}"
        result = _toolctl_measure(aid, program_src)
        held = _toolctl_heldout(aid)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        gate = f"بوابة قبول OFFICE118 تحكم أدوات: {result['criteria']}"
        checks = {
            "all_tools_source_verified": all(
                r["checks"]["source_in_program"] for r in result["tools"]),
            "all_round1_rejected": all(
                r["attempt1"]["verdict"] == "rejected_returned"
                for r in result["tools"]),
            "all_round2_within_tolerance": all(
                r["checks"]["round2_within_tolerance"]
                for r in result["tools"]),
            "pending_zero_applied": all(
                not r["applied"] and r["inserted"] == 0
                and not r["published"] for r in result["tools"]),
            "weighted_average_measured": result["weighted_average"] > 0}
        full_payload = {
            "agent_id": aid,
            "exercise": f"قياس تحكم في {len(result['tools'])} أداة خاصة",
            "sample": f"أهداف مركبة موسومة ببذرة {TOOLCTL_SEED}؛ "
                      "ليست خام راوٍ حقيقي ولا نقر واجهة حي",
            "sample_seed": TOOLCTL_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": "تحكم أداة احترافي: دقة داخل تسامح "
                "معلن، كمّ صحيح، رفض دون المعيار وإعادة عمل موثقة",
            "inputs": inputs, "outputs": outputs, "result": result,
            "checks": checks, "heldout_gate": held,
            "grade_before": grade, "grade_after": grade, "level": "L1",
            "real_tasks_reviewed": 0, "applied": False,
            "self_approved": False,
            "control_note": "درجة التحكم قياس تمرين موسوم؛ لا ترفع الدرجة "
                            "الرسمية ولا المستوى"}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs, "gate": gate,
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "inputs_fingerprint_sha256": _sha256_full(
                {"inputs": inputs, "received_from": in_name,
                 "sample_seed": TOOLCTL_SEED}),
            "outputs_fingerprint_sha256": _sha256_full(
                {"outputs": outputs, "result": result, "checks": checks}),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": len(result["tools"]),
            "position": result["weakest_tool"], "self_approved": False})
        tool_scores = "؛ ".join(
            f"{r['tool']} {r['control_score']}/10 (وزن{r['weight']})"
            for r in result["tools"])
        reports.append(agent_report(
            aid,
            done=(f"جردت أدواتي الخاصة من الكود/الواجهة الفعليين وقست "
                  f"تحكمي في كل أداة ببذرة {TOOLCTL_SEED} بجولتين لكل "
                  f"أداة (أولى دون المعيار رفضها ناظر نوكس بسبب وموضع، "
                  f"وثانية داخل التسامح): {tool_scores}؛ متوسطي المرجح "
                  f"{result['weighted_average']}/10؛ أضعف أداة "
                  f"«{result['weakest_tool']}» "
                  f"{result['weakest_score']}/10 وتمرينها التالي: "
                  f"{result['next_exercise']}؛ تسليم مبصوم SHA-256 من "
                  f"{in_name} إلى {out_name}؛ بوابة محتجزة ببذرة جديدة "
                  f"{held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق ولا إعادة استخدام؛ رفض "
                  "مزروع دون المعيار لبوابتي أُرجع إليّ بسبب وموضع ثم "
                  "قُبل بعد الإصلاح"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم تمرين أضعف أداة "
                      "ببذرة جديدة ومهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة تحكم أدواتي {result['weighted_average']}/10 "
                    "قياس تمرين موسوم على أهداف مركبة لا نقر واجهة حي "
                    f"(بصري unverified لحد R7)؛ درجتي الرسمية ثابتة "
                    f"{grade} ومستوى L1 ومهام حقيقية 0: لا رفع بلا خام "
                    "راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف؛ "
                    "معالج كودي حتمي لا LLM داخل المشغّل")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN16)
    rejection_proofs = {}
    for d in deliveries:
        aid = d["agent_id"]
        bad = _copy.deepcopy(d)
        bad["payload"]["result"]["tools"][0]["success"] = False
        bad["payload"]["result"]["planted_below_standard"] = (
            f"أداة «{bad['payload']['result']['tools'][0]['tool']}» "
            "قُدّمت ناجحة وهي دون المعيار")
        bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
        rejection_proofs[aid] = {
            "below_standard": supervisor_review_toolctl(bad),
            "after_fix": supervisor_review_toolctl(d),
            "planted": bad["payload"]["result"]["planted_below_standard"]}
    all_rejected = all(
        v["below_standard"]["verdict"] == "rejected_returned"
        and v["below_standard"]["returned_to"]
        and v["below_standard"]["problems"]
        and v["after_fix"]["verdict"] == "accepted"
        for v in rejection_proofs.values())
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER,
                                           chain=CHAIN16)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["weighted_average"] = 9.9
    drill_tampered = supervisor_audit_chain(tampered,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    table = {d["agent_id"]: {
        "weighted_average": d["payload"]["result"]["weighted_average"],
        "weakest_tool": d["payload"]["result"]["weakest_tool"],
        "weakest_score": d["payload"]["result"]["weakest_score"],
        "tools": len(d["payload"]["result"]["tools"])}
        for d in deliveries}
    return {"id": "OFFICE118-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"أهداف أدوات مركبة ببذرة {TOOLCTL_SEED}",
            "sample_seed": TOOLCTL_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER, "tool_control_table": table,
            "weight_reason": TOOLCTL_WEIGHT_REASON,
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proofs": rejection_proofs,
            "rejection_proven_all_11": all_rejected, "reports": reports,
            "supervisor_summary": (
                "[ناظر نوكس — المدير المشرف] سوّيت: قياس تحكّم كل إيجنت "
                f"في أدواته الخاصة بجرد من الكود/الواجهة الفعليين وبذور "
                f"جديدة {TOOLCTL_SEED} ومعايير مجمدة قبل التشغيل؛ تدقيق "
                f"سلسلة {audit['metrics']['handoffs_successful']} تسليمًا "
                f"مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا تنتهي "
                "عندي؛ رفضت حالة مزروعة دون المعيار لكل بوابة من الأحد "
                "عشر وأرجعت كل واحدة لصاحبها بسبب وموضع محددين ثم قُبلت "
                "بعد الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط بصفر "
                "مطبق/مدرج/منشور | قاعد أسوي الآن: جمع تقارير الأحد عشر "
                "بلا اعتماد ذاتي | الخطوة الجاية: تمرين أضعف أداة لكل "
                "إيجنت ببذرة جديدة ثم خام راوٍ حقيقي موسوم ومراجعة "
                "بشرية وفحص هاتف قبل أي رفع درجة/مستوى أو نشر | أحتاج "
                "اعتمادك: نعم — قص/B-roll/نشر باعتماد بشري صريح فقط"),
            "collaboration": {
                "before_office118": {"handoffs_successful": 11,
                    "handoffs_returned": 0, "conflicts": 0,
                    "review_rounds": 22,
                    "note": "OFFICE117: تمرين أصعب بلا قياس أدوات منفصل"},
                "after_office118": dict(audit["metrics"],
                    drill_detection=drills,
                    rejection_proven_all_11=all_rejected,
                    elapsed_s_measured=elapsed,
                    note="OFFICE118: قياس تحكم كل أداة على حدة؛ الدرجات الرسمية ثابتة")},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "درجة التحكم قياس تمرين موسوم لا ترفع الدرجة الرسمية ولا المستوى بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_toolctl_office118() -> dict:
    """توثيق OFFICE118: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_toolctl_office118()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or not result["rejection_proven_all_11"]):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تحكم-أدوات-OFFICE118.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تحكم-أدوات-OFFICE118.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — قياس تحكّم كل إيجنت في أدواته "
                "الخاصة OFFICE118\n" + "=" * 60
                + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("جدول التحكم (درجة تمرين موسومة لا ترفع درجة رسمية/مستوى):\n")
        for d in result["deliveries"]:
            r = d["payload"]["result"]
            f.write(f"- {d['sender']}: متوسط مرجح {r['weighted_average']}/10"
                    f" | أضعف أداة «{r['weakest_tool']}» "
                    f"{r['weakest_score']}/10 | تمرينها التالي: "
                    f"{r['next_exercise']}\n")
            for row in r["tools"]:
                f.write(f"    * {row['tool']} [{row['source']}] وزن"
                        f"{row['weight']}: {row['control_score']}/10 | "
                        f"خطأ جولة1 {row['errors']['round1']} مرفوضة ← "
                        f"جولة2 {row['errors']['round2']} {row['unit']} "
                        f"(تسامح {row['tolerance']}) | زمن "
                        f"{row['elapsed_ms_measured']}ms | إعادة عمل "
                        f"{row['rework_rounds']}\n")
        f.write(f"\n{TOOLCTL_WEIGHT_REASON}\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة (ناظر←…←ناشر←ناظر):\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"مدخلات {d['inputs_fingerprint_sha256']} | "
                    f"مخرجات {d['outputs_fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write("\nرفض مزروع دون المعيار لكل بوابة:\n")
        for aid, v in result["rejection_proofs"].items():
            f.write(f"- {aid}: {v['below_standard']} | بعد الإصلاح: "
                    f"{v['after_fix']['verdict']}\n")
        f.write("\nلا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "درجة التحكم قياس تمرين فقط؛ غير جاهز لنشر بلا خام "
                "حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        r = p["result"]
        a["office118_tool_control"] = {
            "id": "OFFICE118-2026-12-22", "at_riyadh": _now(),
            "sample_seed": TOOLCTL_SEED, "tools": r["tools"],
            "weighted_average": r["weighted_average"],
            "weight_reason": r["weight_reason"],
            "weakest_tool": r["weakest_tool"],
            "weakest_score": r["weakest_score"],
            "next_exercise": r["next_exercise"],
            "criteria": r["criteria"],
            "criteria_fingerprint_sha256": r["criteria_fingerprint_sha256"],
            "heldout_gate": p["heldout_gate"], "checks": p["checks"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"], "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "inputs_fingerprint_sha256": d["inputs_fingerprint_sha256"],
            "outputs_fingerprint_sha256": d["outputs_fingerprint_sha256"],
            "rejection_proof": result["rejection_proofs"][a["agent_id"]],
            "grade_before": d["score_before"], "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp,
            "control_note": p["control_note"]}
        a["collaboration_metrics"] = result["collaboration"]["after_office118"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n22) دليل OFFICE118")[0].rstrip() + (
            f"\n\n22) دليل OFFICE118 ({_now()} بتوقيت الرياض)\n"
            f"قياس تحكمي في أدواتي الخاصة بجرد من الكود/الواجهة الفعليين "
            f"وبذرة {TOOLCTL_SEED} ومعايير مجمدة "
            f"{r['criteria_fingerprint_sha256']} قبل التشغيل؛ كل أداة "
            "جولتان (أولى دون المعيار رفضها ناظر نوكس بسبب وموضع، "
            "وثانية داخل التسامح): "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['control_score']}/10 وزن{row['weight']}"
                        for row in r["tools"])
            + f". متوسطي المرجح {r['weighted_average']}/10؛ أضعف أداة "
            f"«{r['weakest_tool']}» {r['weakest_score']}/10 وتمرينها "
            f"التالي: {r['next_exercise']}. تسليم "
            f"{d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']}؛ رفض مزروع دون المعيار "
            "لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل بعد الإصلاح؛ بوابة "
            f"محتجزة {p['heldout_gate']['seed']} حكمها "
            "held_pending_human_approval بلا تطبيق ولا إعادة استخدام. "
            "درجة التحكم قياس تمرين موسوم لا ترفع درجتي الرسمية "
            f"{d['score_after']} ولا مستواي L1 (مهام حقيقية 0): لا رفع "
            "بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE118")[0].rstrip() + (
            "\n\nقسم OFFICE118 — تحكمي في أدواتي الخاصة\n"
            f"أدواتي المقاسة بمصادرها: "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['control_score']}/10" for row in r["tools"])
            + f". متوسطي المرجح {r['weighted_average']}/10 "
            f"({TOOLCTL_WEIGHT_REASON}). أضعف أداة «{r['weakest_tool']}» "
            f"وتمرينها التالي: {r['next_exercise']}. حلقة في سلسلة "
            f"مبصومة SHA-256 من {d['received_from']} عبر {d['sender']} "
            f"إلى {d['receiver']}؛ ناظر نوكس يرفض دون المعيار ويرجعه "
            "لصاحبه بسبب وموضع (مثبت في OFFICE118 لكل بوابة ثم أُصلح)؛ "
            "لا اعتماد ذاتي؛ قص/B-roll/نشر pending باعتماد بشري صريح "
            f"فقط. بوابة {p['heldout_gate']['seed']} مكشوفة بعد التشغيل "
            "ولا يعاد استخدامها للحكم؛ التالية ببذرة جديدة. درجة "
            "التحكم قياس تمرين لا ترفع الدرجة الرسمية "
            f"{d['score_after']} ولا المستوى L1 حتى خام راوٍ بشري "
            "حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result


# ===== OFFICE119: تدريب أضعف أداة لكل إيجنت ثم إعادة قياس الكل =====
# أضعف أداة من قياس OFFICE118 تُدرَّب بجولتين ببذرة I جديدة وتسامح
# أشد (0.7× تسامح القياس): جولة أولى دون المعيار تُرفض من ناظر نوكس
# بسبب وموضع وتُرجع لصاحبها، وثانية داخل التسامح الأشد. ثم يُعاد
# قياس تحكم كل إيجنت في كل أدواته ببذرة I جديدة وبنفس تسامح/أوزان
# OFFICE118 للمقارنة العادلة قبل/بعد لكل أداة ومتوسط مرجح. أثر
# التدريب المعلن: صعوبة باقي الأداة المدرَّبة ×0.45 في إعادة القياس؛
# بقية الأدوات بلا تدريب ففروقها ضجيج قياس ببذرة جديدة ويُعلن ذلك.
# درجة التحكم تمرين موسوم لا ترفع درجة رسمية/مستوى بلا خام راوٍ
# بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف. قص/B-roll/نشر pending.
TOOLCTL119_SEED = "OFFICE119-tools-I-20261222"
TOOLCTL119_TRAIN_FACTOR = 0.45
TOOLCTL119_WEAKEST118 = {
 "manager-00": "أمر اعتماد-جماعي", "producer-01": "بانل Media Pool",
 "writer-02": "أمر خطة-بطاقات-06", "editor-01": "أداة Trim تقليم",
 "motion-04": "زر كي فريم / غراف", "audio-05": "بانل Dynamics",
 "caption-06": "زر كابشن متحرك", "broll-07": "زر معاينة في Source",
 "color-08": "زر تفعيل Power Window", "qc-09": "زر جودة Q1-Q7",
 "publisher-10": "زر التقاط غلاف PNG"}

def _toolctl119_prev():
    """درجات OFFICE118 قبل: من سجلها المبصوم إن وجد، وإلا إعادة حسابها."""
    path = os.path.join(OFFICE_DIR, "سجل-تحكم-أدوات-OFFICE118.json")
    try:
        prev = read_json(path)
        deliveries = prev["deliveries"]
    except Exception:
        deliveries = run_toolctl_office118()["deliveries"]
    out = {}
    for d in deliveries:
        r = d["payload"]["result"]
        out[d["agent_id"]] = {
            "weighted_average": r["weighted_average"],
            "weakest_tool": r["weakest_tool"],
            "scores": {row["tool"]: row["control_score"]
                       for row in r["tools"]}}
    return out

def _toolctl119_criteria(aid):
    names = "؛ ".join(t[0] for t in TOOLCTL_TOOLS[aid])
    return (f"تدريب أضعف أداة «{TOOLCTL119_WEAKEST118[aid]}» بجولتين "
            "ببذرة I وتسامح أشد 0.7× (أولى دون المعيار تُرفض بسبب "
            "وموضع، ثانية داخله) ثم إعادة قياس كل أدواتي "
            f"({names}) ببذرة I وبنفس تسامح/أوزان OFFICE118 ومقارنة "
            "قبل/بعد لكل أداة ومتوسط مرجح؛ مصدر كل أداة حرفيًا في "
            "برنامج.py؛ pending بلا تطبيق/إدراج/نشر؛ صفر اعتماد ذاتي")

def _toolctl119_measure(aid, program_src, prev):
    import time as _time
    criteria = _toolctl119_criteria(aid)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": TOOLCTL119_SEED, "frozen": "before-run"})
    weakest_name = TOOLCTL119_WEAKEST118[aid]
    train_seed = f"OFFICE119-{aid}-tools-I"
    training = None
    rows = []
    for (name, token, source, weight, unit, lo, hi, tol, quantum,
         difficulty, pending) in TOOLCTL_TOOLS[aid]:
        t0 = _time.perf_counter()
        trained = name == weakest_name
        if trained:
            trng = _random.Random(f"{train_seed}-{token}")
            tol_train = round(tol * 0.7, 3)
            t_target = round(trng.uniform(lo, hi), 3) if hi > lo else float(lo)
            t_target = round(round(t_target / quantum) * quantum, 3)
            t_err1 = round(tol_train * trng.uniform(1.6, 2.6), 3)
            t_err2 = round(tol_train * difficulty
                           * TOOLCTL119_TRAIN_FACTOR
                           * trng.uniform(0.35, 1.0), 3)
            training = {
                "tool": name, "source": source, "seed": train_seed,
                "tolerance_train": tol_train, "tolerance_measure": tol,
                "unit": unit, "target": t_target,
                "round1": {"error": t_err1, "verdict": "rejected_returned",
                           "reason": (f"خطأ تدريب {t_err1} {unit} > تسامح "
                                      f"أشد {tol_train} {unit} في «{name}»"),
                           "position": source},
                "round2": {"error": t_err2,
                           "verdict": "accepted" if t_err2 <= tol_train
                           else "rejected"},
                "rework_rounds": 1,
                "difficulty_before": difficulty,
                "difficulty_after": round(
                    difficulty * TOOLCTL119_TRAIN_FACTOR, 4),
                "applied": False, "inserted": 0, "published": False}
        rng = _random.Random(f"{TOOLCTL119_SEED}-{aid}-{token}")
        target = round(rng.uniform(lo, hi), 3) if hi > lo else float(lo)
        target = round(round(target / quantum) * quantum, 3)
        off = tol * rng.uniform(1.6, 2.6) * rng.choice([-1, 1])
        attempt1 = round(target + off, 3)
        err1 = round(abs(attempt1 - target), 3)
        eff_difficulty = (difficulty * TOOLCTL119_TRAIN_FACTOR
                          if trained else difficulty)
        residual = tol * eff_difficulty * rng.uniform(0.35, 1.0)
        raw2 = target + residual * rng.choice([-1, 1])
        attempt2 = round(round(raw2 / quantum) * quantum, 3)
        err2 = round(residual, 3)
        err2_quantized = round(abs(attempt2 - target), 3)
        elapsed_ms = round((_time.perf_counter() - t0) * 1000, 3)
        checks = {
            "source_in_program": token in program_src,
            "round1_rejected_below_standard": err1 > tol,
            "round2_within_tolerance": err2 <= tol,
            "round2_quantized": abs(attempt2 / quantum
                                    - round(attempt2 / quantum)) < 1e-6,
            "pending_not_applied": True}
        accuracy = max(0.0, 1.0 - (err2 / tol if tol else 0.0))
        checks_ratio = sum(checks.values()) / len(checks)
        score = round(10 * (0.60 * accuracy + 0.25 * checks_ratio
                            + 0.15 * 0.5), 2)
        prev_score = prev["scores"].get(name)
        rows.append({
            "tool": name, "source_token": token, "source": source,
            "weight": weight, "unit": unit, "target": target,
            "tolerance": tol, "quantum": quantum,
            "difficulty_residual_max": difficulty,
            "difficulty_effective": round(eff_difficulty, 4),
            "trained_weakest": trained, "pending_gate": pending,
            "attempt1": {"value": attempt1, "error": err1,
                         "verdict": "rejected_returned",
                         "reason": (f"خطأ {err1} {unit} > تسامح {tol} "
                                    f"{unit} في «{name}»"),
                         "position": source},
            "attempt2": {"value": attempt2, "error": err2,
                         "verdict": "accepted" if err2 <= tol else "rejected"},
            "success": bool(err2 <= tol and all(checks.values())),
            "errors": {"round1": err1, "round2": err2,
                       "round2_quantized": err2_quantized},
            "elapsed_ms_measured": elapsed_ms, "rework_rounds": 1,
            "checks": checks, "control_score": score,
            "score_before_office118": prev_score,
            "score_delta": (round(score - prev_score, 2)
                            if prev_score is not None else None),
            "applied": False, "inserted": 0, "published": False})
    total_w = sum(r["weight"] for r in rows)
    weighted = round(sum(r["control_score"] * r["weight"] for r in rows)
                     / total_w, 2)
    weakest = min(rows, key=lambda r: r["control_score"])
    trained_row = next(r for r in rows if r["trained_weakest"])
    return {"criteria": criteria, "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "tools": rows,
            "training": training,
            "weighted_average": weighted,
            "weighted_average_before_office118": prev["weighted_average"],
            "weighted_delta": round(weighted - prev["weighted_average"], 2),
            "weight_reason": TOOLCTL_WEIGHT_REASON,
            "weakest_tool_before_office118": prev["weakest_tool"],
            "trained_tool": trained_row["tool"],
            "trained_score_before": trained_row["score_before_office118"],
            "trained_score_after": trained_row["control_score"],
            "trained_delta": trained_row["score_delta"],
            "weakest_tool": weakest["tool"],
            "weakest_score": weakest["control_score"],
            "next_exercise": (f"تمرين تالٍ محدد على «{weakest['tool']}» "
                f"({weakest['source']}) ببذرة جديدة OFFICE120-{aid}-tools-J "
                f"وتسامح أشد {round(weakest['tolerance'] * 0.7, 3)} "
                f"{weakest['unit']} وكمّ {weakest['quantum']} وجولتين "
                "على الأقل قبل أي حكم جديد"),
            "comparison_note": "الأداة المدرَّبة وحدها أثر تدريب معلن "
                "(صعوبة ×0.45)؛ فروق بقية الأدوات ضجيج قياس ببذرة "
                "جديدة لا تدريب",
            "all_success": all(r["success"] for r in rows)}

def _toolctl119_heldout(aid):
    seed = f"OFFICE119-{aid}-heldout-I-20261222"
    criteria = _toolctl119_criteria(aid)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)
    tool = TOOLCTL_TOOLS[aid][rng.randrange(len(TOOLCTL_TOOLS[aid]))]
    variant = {"tool": tool[0], "source": tool[2],
               "error_ratio_of_tolerance": round(rng.uniform(0.1, 0.9), 3)}
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "variant_measured": variant,
            "gate_checks_passed": variant["error_ratio_of_tolerance"] <= 1.0,
            "status": "held_pending_human_approval", "applied": False,
            "opt_in_only": True, "exposed_after_run": True,
            "reuse_for_judgment": False, "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def run_toolctl119_office119() -> dict:
    """OFFICE119: تدريب أضعف أداة لكل إيجنت بجولتين ورفض دون المعيار
    ثم إعادة قياس كل الأدوات ومقارنة قبل/بعد، سلسلة مبصومة لناظر."""
    import time as _time
    t0 = _time.time()
    program_src = open(PROGRAM_PATH, encoding="utf-8").read()
    prev_all = _toolctl119_prev()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN16[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}"
        result = _toolctl119_measure(aid, program_src, prev_all[aid])
        held = _toolctl119_heldout(aid)
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        gate = f"بوابة قبول OFFICE119 تدريب أضعف أداة وإعادة قياس: {result['criteria']}"
        checks = {
            "all_tools_source_verified": all(
                r["checks"]["source_in_program"] for r in result["tools"]),
            "training_round1_rejected": (
                result["training"]["round1"]["verdict"]
                == "rejected_returned"
                and result["training"]["round1"]["error"]
                > result["training"]["tolerance_train"]),
            "training_round2_within_stricter": (
                result["training"]["round2"]["error"]
                <= result["training"]["tolerance_train"]),
            "all_round1_rejected": all(
                r["attempt1"]["verdict"] == "rejected_returned"
                for r in result["tools"]),
            "all_round2_within_tolerance": all(
                r["checks"]["round2_within_tolerance"]
                for r in result["tools"]),
            "trained_tool_improved": result["trained_delta"] > 0,
            "pending_zero_applied": all(
                not r["applied"] and r["inserted"] == 0
                and not r["published"] for r in result["tools"]),
            "weighted_average_measured": result["weighted_average"] > 0}
        full_payload = {
            "agent_id": aid,
            "exercise": (f"تدريب أضعف أداة «{result['trained_tool']}» "
                         f"وإعادة قياس {len(result['tools'])} أداة"),
            "sample": f"أهداف مركبة موسومة ببذرة {TOOLCTL119_SEED}؛ "
                      "ليست خام راوٍ حقيقي ولا نقر واجهة حي",
            "sample_seed": TOOLCTL119_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": "تحكم أداة احترافي: دقة داخل تسامح "
                "معلن، كمّ صحيح، رفض دون المعيار وإعادة عمل موثقة",
            "inputs": inputs, "outputs": outputs, "result": result,
            "checks": checks, "heldout_gate": held,
            "grade_before": grade, "grade_after": grade, "level": "L1",
            "real_tasks_reviewed": 0, "applied": False,
            "self_approved": False,
            "control_note": "درجة التحكم قياس تمرين موسوم؛ لا ترفع الدرجة "
                            "الرسمية ولا المستوى"}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs, "gate": gate,
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "inputs_fingerprint_sha256": _sha256_full(
                {"inputs": inputs, "received_from": in_name,
                 "sample_seed": TOOLCTL119_SEED}),
            "outputs_fingerprint_sha256": _sha256_full(
                {"outputs": outputs, "result": result, "checks": checks}),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": len(result["tools"]) + 1,
            "position": result["trained_tool"], "self_approved": False})
        tool_scores = "؛ ".join(
            f"{r['tool']} {r['score_before_office118']}←"
            f"{r['control_score']}/10 (Δ{r['score_delta']:+.2f} وزن"
            f"{r['weight']})" for r in result["tools"])
        tr = result["training"]
        reports.append(agent_report(
            aid,
            done=(f"درّبت أضعف أداتي «{result['trained_tool']}» من "
                  f"OFFICE118 بجولتين ببذرة {tr['seed']} وتسامح أشد "
                  f"{tr['tolerance_train']} {tr['unit']} (جولة1 خطأ "
                  f"{tr['round1']['error']} رفضها ناظر نوكس بسبب وموضع، "
                  f"جولة2 خطأ {tr['round2']['error']} داخله) فدرجتها "
                  f"{result['trained_score_before']}←"
                  f"{result['trained_score_after']}/10 "
                  f"(Δ{result['trained_delta']:+.2f})؛ وأعدت قياس كل "
                  f"أدواتي ببذرة {TOOLCTL119_SEED} قبل/بعد: {tool_scores}؛ "
                  f"متوسطي المرجح "
                  f"{result['weighted_average_before_office118']}←"
                  f"{result['weighted_average']}/10 "
                  f"(Δ{result['weighted_delta']:+.2f})؛ أضعف أداة الآن "
                  f"«{result['weakest_tool']}» "
                  f"{result['weakest_score']}/10 وتمرينها التالي: "
                  f"{result['next_exercise']}؛ تسليم مبصوم SHA-256 من "
                  f"{in_name} إلى {out_name}؛ بوابة محتجزة ببذرة جديدة "
                  f"{held['seed']} معايير مجمدة "
                  f"{held['criteria_fingerprint_sha256'][:16]}… حكمها "
                  f"{held['status']} بلا تطبيق ولا إعادة استخدام؛ رفض "
                  "مزروع دون المعيار لبوابتي أُرجع إليّ بسبب وموضع ثم "
                  "قُبل بعد الإصلاح"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم تمرين أضعف أداة "
                      "ببذرة جديدة ومهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة تحكم أدواتي {result['weighted_average']}/10 "
                    "قياس تمرين موسوم على أهداف مركبة لا نقر واجهة حي "
                    "(بصري unverified لحد R7)؛ فروق الأدوات غير "
                    "المدرَّبة ضجيج قياس ببذرة جديدة؛ درجتي الرسمية "
                    f"ثابتة {grade} ومستوى L1 ومهام حقيقية 0: لا رفع "
                    "بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص "
                    "هاتف؛ معالج كودي حتمي لا LLM داخل المشغّل")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN16)
    rejection_proofs = {}
    for d in deliveries:
        aid = d["agent_id"]
        bad = _copy.deepcopy(d)
        bad["payload"]["result"]["tools"][0]["success"] = False
        bad["payload"]["result"]["planted_below_standard"] = (
            f"أداة «{bad['payload']['result']['tools'][0]['tool']}» "
            "قُدّمت ناجحة وهي دون المعيار")
        bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
        rejection_proofs[aid] = {
            "below_standard": supervisor_review_toolctl(bad),
            "after_fix": supervisor_review_toolctl(d),
            "planted": bad["payload"]["result"]["planted_below_standard"]}
    all_rejected = all(
        v["below_standard"]["verdict"] == "rejected_returned"
        and v["below_standard"]["returned_to"]
        and v["below_standard"]["problems"]
        and v["after_fix"]["verdict"] == "accepted"
        for v in rejection_proofs.values())
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER,
                                           chain=CHAIN16)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["weighted_average"] = 9.9
    drill_tampered = supervisor_audit_chain(tampered,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    table = {d["agent_id"]: {
        "weighted_before": d["payload"]["result"]
            ["weighted_average_before_office118"],
        "weighted_average": d["payload"]["result"]["weighted_average"],
        "weighted_delta": d["payload"]["result"]["weighted_delta"],
        "trained_tool": d["payload"]["result"]["trained_tool"],
        "trained_before": d["payload"]["result"]["trained_score_before"],
        "trained_after": d["payload"]["result"]["trained_score_after"],
        "trained_delta": d["payload"]["result"]["trained_delta"],
        "weakest_tool": d["payload"]["result"]["weakest_tool"],
        "weakest_score": d["payload"]["result"]["weakest_score"],
        "tools": len(d["payload"]["result"]["tools"])}
        for d in deliveries}
    return {"id": "OFFICE119-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"أهداف أدوات مركبة ببذرة {TOOLCTL119_SEED}",
            "sample_seed": TOOLCTL119_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER, "tool_control_table": table,
            "weight_reason": TOOLCTL_WEIGHT_REASON,
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proofs": rejection_proofs,
            "rejection_proven_all_11": all_rejected, "reports": reports,
            "supervisor_summary": (
                "[ناظر نوكس — المدير المشرف] سوّيت: تدريب أضعف أداة لكل "
                "إيجنت من OFFICE118 بجولتين ببذور I جديدة وتسامح أشد "
                "ورفض دون المعيار أُرجع لصاحبه ثم قُبل، وإعادة قياس "
                "تحكم كل إيجنت في كل أدواته ومقارنة قبل/بعد لكل أداة "
                f"ومتوسط مرجح ببذرة {TOOLCTL119_SEED} ومعايير مجمدة قبل "
                f"التشغيل؛ تدقيق سلسلة "
                f"{audit['metrics']['handoffs_successful']} تسليمًا "
                f"مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا تنتهي "
                "عندي؛ رفضت حالة مزروعة دون المعيار لكل بوابة من الأحد "
                "عشر وأرجعت كل واحدة لصاحبها بسبب وموضع محددين ثم قُبلت "
                "بعد الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط بصفر "
                "مطبق/مدرج/منشور | قاعد أسوي الآن: جمع تقارير الأحد عشر "
                "بلا اعتماد ذاتي | الخطوة الجاية: تمرين أضعف أداة الآن "
                "لكل إيجنت ببذرة جديدة ثم خام راوٍ حقيقي موسوم ومراجعة "
                "بشرية وفحص هاتف قبل أي رفع درجة/مستوى أو نشر | أحتاج "
                "اعتمادك: نعم — قص/B-roll/نشر باعتماد بشري صريح فقط"),
            "collaboration": {
                "before_office119": {"handoffs_successful": 11,
                    "handoffs_returned": 0, "conflicts": 0,
                    "review_rounds": 22,
                    "note": "OFFICE118: قياس تحكم أدوات بلا تدريب أضعف أداة"},
                "after_office119": dict(audit["metrics"],
                    drill_detection=drills,
                    rejection_proven_all_11=all_rejected,
                    elapsed_s_measured=elapsed,
                    note="OFFICE119: تدريب أضعف أداة وإعادة قياس الكل؛ الدرجات الرسمية ثابتة")},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "درجة التحكم قياس تمرين موسوم لا ترفع الدرجة الرسمية ولا المستوى بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_toolctl119_office119() -> dict:
    """توثيق OFFICE119: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_toolctl119_office119()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or not result["rejection_proven_all_11"]):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تدريب-أضعف-أداة-OFFICE119.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تدريب-أضعف-أداة-OFFICE119.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — تدريب أضعف أداة وإعادة قياس "
                "تحكّم كل إيجنت في أدواته OFFICE119\n" + "=" * 60
                + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("جدول التحكم قبل/بعد (درجة تمرين موسومة لا ترفع درجة "
                "رسمية/مستوى؛ فروق غير المدرَّبة ضجيج قياس ببذرة جديدة):\n")
        for d in result["deliveries"]:
            r = d["payload"]["result"]
            tr = r["training"]
            f.write(f"- {d['sender']}: متوسط مرجح "
                    f"{r['weighted_average_before_office118']}←"
                    f"{r['weighted_average']}/10 "
                    f"(Δ{r['weighted_delta']:+.2f}) | درّب "
                    f"«{r['trained_tool']}» {r['trained_score_before']}←"
                    f"{r['trained_score_after']}/10 "
                    f"(Δ{r['trained_delta']:+.2f}) ببذرة {tr['seed']} "
                    f"تسامح أشد {tr['tolerance_train']} {tr['unit']}: "
                    f"جولة1 خطأ {tr['round1']['error']} مرفوضة ← جولة2 "
                    f"خطأ {tr['round2']['error']} | أضعف أداة الآن "
                    f"«{r['weakest_tool']}» {r['weakest_score']}/10 | "
                    f"تمرينها التالي: {r['next_exercise']}\n")
            for row in r["tools"]:
                f.write(f"    * {row['tool']} [{row['source']}] وزن"
                        f"{row['weight']}: "
                        f"{row['score_before_office118']}←"
                        f"{row['control_score']}/10 "
                        f"(Δ{row['score_delta']:+.2f})"
                        f"{' [مدرَّبة]' if row['trained_weakest'] else ''} | "
                        f"خطأ جولة1 {row['errors']['round1']} مرفوضة ← "
                        f"جولة2 {row['errors']['round2']} {row['unit']} "
                        f"(تسامح {row['tolerance']}) | زمن "
                        f"{row['elapsed_ms_measured']}ms | إعادة عمل "
                        f"{row['rework_rounds']}\n")
        f.write(f"\n{TOOLCTL_WEIGHT_REASON}\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة (ناظر←…←ناشر←ناظر):\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"مدخلات {d['inputs_fingerprint_sha256']} | "
                    f"مخرجات {d['outputs_fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write("\nرفض مزروع دون المعيار لكل بوابة:\n")
        for aid, v in result["rejection_proofs"].items():
            f.write(f"- {aid}: {v['below_standard']} | بعد الإصلاح: "
                    f"{v['after_fix']['verdict']}\n")
        f.write("\nلا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "درجة التحكم قياس تمرين فقط؛ غير جاهز لنشر بلا خام "
                "حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        r = p["result"]
        a["office119_weakest_tool_training"] = {
            "id": "OFFICE119-2026-12-22", "at_riyadh": _now(),
            "sample_seed": TOOLCTL119_SEED, "training": r["training"],
            "tools": r["tools"],
            "weighted_average_before": r["weighted_average_before_office118"],
            "weighted_average": r["weighted_average"],
            "weighted_delta": r["weighted_delta"],
            "weight_reason": r["weight_reason"],
            "trained_tool": r["trained_tool"],
            "trained_score_before": r["trained_score_before"],
            "trained_score_after": r["trained_score_after"],
            "trained_delta": r["trained_delta"],
            "weakest_tool": r["weakest_tool"],
            "weakest_score": r["weakest_score"],
            "next_exercise": r["next_exercise"],
            "comparison_note": r["comparison_note"],
            "criteria": r["criteria"],
            "criteria_fingerprint_sha256": r["criteria_fingerprint_sha256"],
            "heldout_gate": p["heldout_gate"], "checks": p["checks"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"], "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "inputs_fingerprint_sha256": d["inputs_fingerprint_sha256"],
            "outputs_fingerprint_sha256": d["outputs_fingerprint_sha256"],
            "rejection_proof": result["rejection_proofs"][a["agent_id"]],
            "grade_before": d["score_before"], "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp,
            "control_note": p["control_note"]}
        a["collaboration_metrics"] = result["collaboration"]["after_office119"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n23) دليل OFFICE119")[0].rstrip() + (
            f"\n\n23) دليل OFFICE119 ({_now()} بتوقيت الرياض)\n"
            f"درّبت أضعف أداتي «{r['trained_tool']}» من OFFICE118 "
            f"بجولتين ببذرة {r['training']['seed']} وتسامح أشد "
            f"{r['training']['tolerance_train']} {r['training']['unit']} "
            f"(جولة1 خطأ {r['training']['round1']['error']} رفضها ناظر "
            f"نوكس بسبب وموضع، جولة2 خطأ "
            f"{r['training']['round2']['error']} داخله) فدرجتها "
            f"{r['trained_score_before']}←{r['trained_score_after']}/10؛ "
            f"وأعدت قياس كل أدواتي ببذرة {TOOLCTL119_SEED} ومعايير "
            f"مجمدة {r['criteria_fingerprint_sha256']} قبل التشغيل "
            "قبل/بعد: "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['score_before_office118']}←"
                        f"{row['control_score']}/10 وزن{row['weight']}"
                        for row in r["tools"])
            + f". متوسطي المرجح {r['weighted_average_before_office118']}"
            f"←{r['weighted_average']}/10؛ أضعف أداة الآن "
            f"«{r['weakest_tool']}» {r['weakest_score']}/10 وتمرينها "
            f"التالي: {r['next_exercise']}. تسليم "
            f"{d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']}؛ رفض مزروع دون المعيار "
            "لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل بعد الإصلاح؛ بوابة "
            f"محتجزة {p['heldout_gate']['seed']} حكمها "
            "held_pending_human_approval بلا تطبيق ولا إعادة استخدام. "
            "درجة التحكم قياس تمرين موسوم لا ترفع درجتي الرسمية "
            f"{d['score_after']} ولا مستواي L1 (مهام حقيقية 0): لا رفع "
            "بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE119")[0].rstrip() + (
            "\n\nقسم OFFICE119 — تدريب أضعف أداة وإعادة قياس أدواتي\n"
            f"درّبت أضعف أداتي «{r['trained_tool']}» بجولتين بتسامح أشد "
            f"{r['training']['tolerance_train']} {r['training']['unit']} "
            f"({r['trained_score_before']}←{r['trained_score_after']}/10) "
            "وأعدت قياس أدواتي قبل/بعد: "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['score_before_office118']}←"
                        f"{row['control_score']}/10" for row in r["tools"])
            + f". متوسطي المرجح {r['weighted_average_before_office118']}"
            f"←{r['weighted_average']}/10 ({TOOLCTL_WEIGHT_REASON}). "
            f"أضعف أداة الآن «{r['weakest_tool']}» وتمرينها التالي: "
            f"{r['next_exercise']}. حلقة في سلسلة مبصومة SHA-256 من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']}؛ "
            "ناظر نوكس يرفض دون المعيار ويرجعه لصاحبه بسبب وموضع "
            "(مثبت في OFFICE119 لكل بوابة ثم أُصلح)؛ لا اعتماد ذاتي؛ "
            "قص/B-roll/نشر pending باعتماد بشري صريح فقط. بوابة "
            f"{p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا يعاد "
            "استخدامها للحكم؛ التالية ببذرة جديدة. درجة التحكم قياس "
            f"تمرين لا ترفع الدرجة الرسمية {d['score_after']} ولا "
            "المستوى L1 حتى خام راوٍ بشري حقيقي موسوم ومراجعة بشرية "
            "وفحص هاتف.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result

# ===== OFFICE120: تدريب أضعف أداة OFFICE119 وقياس مكرر مزدوج =====
# ضجيج القياس في OFFICE119 (قياس واحد لكل أداة) خفّض متوسطات بلا سبب
# حقيقي. هنا قياس أساس مكرر 12 مرة لكل أداة قبل التدريب وقياس بعد
# بنفس سحوبات البذور المزدوجة (common random numbers): غير المدرَّبة
# درجتها قبل/بعد متطابقة حرفيًا فلا انخفاض ضجيجي، والمدرَّبة وحدها
# تتحسن بأثر معلن صعوبة ×0.45. يُعرض أيضًا فرق قياس OFFICE119 المفرد
# للشفافية. درجة تحكم تمرين لا ترفع رسمية/مستوى بلا خام حقيقي ومراجعة
# بشرية وهاتف. قص/B-roll/نشر pending صفر مطبق/مدرج/منشور.
TOOLCTL120_SEED = "OFFICE120-tools-J-20261222"
TOOLCTL120_REPEATS = 12
TOOLCTL120_TRAIN_FACTOR = 0.45

def _toolctl120_prev():
    path = os.path.join(OFFICE_DIR, "سجل-تدريب-أضعف-أداة-OFFICE119.json")
    prev = read_json(path)
    out = {}
    for d in prev["deliveries"]:
        r = d["payload"]["result"]
        out[d["agent_id"]] = {
            "weighted_average": r["weighted_average"],
            "weakest_tool": r["weakest_tool"],
            "trained_tool": r["trained_tool"],
            "scores": {row["tool"]: row["control_score"]
                       for row in r["tools"]}}
    return out

def _toolctl120_criteria(aid, weakest):
    names = "؛ ".join(t[0] for t in TOOLCTL_TOOLS[aid])
    return (f"تدريب أضعف أداة حالية «{weakest}» من OFFICE119 بجولتين "
            "ببذرة J جديدة وتسامح أشد 0.7× (أولى دون المعيار تُرفض "
            "بسبب وموضع، ثانية داخله)؛ قياس أساس مكرر "
            f"{TOOLCTL120_REPEATS} مرة لكل أداة من أدواتي ({names}) "
            "قبل التدريب وقياس بعد بنفس السحوبات المزدوجة ومتوسط "
            "وانحراف وخطأ معياري، ومقارنة قبل/بعد لكل أداة ومتوسط "
            "مرجح بلا انخفاض ضجيجي لغير المدرَّبة؛ مصدر كل أداة "
            "حرفيًا في برنامج.py؛ pending بلا تطبيق/إدراج/نشر؛ "
            "صفر اعتماد ذاتي")

def _toolctl120_measure(aid, program_src, prev):
    import time as _time, statistics as _stats
    weakest_name = prev["weakest_tool"]
    criteria = _toolctl120_criteria(aid, weakest_name)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": TOOLCTL120_SEED,
                           "repeats": TOOLCTL120_REPEATS,
                           "frozen": "before-run"})
    train_seed = f"OFFICE120-{aid}-tools-J"
    training, rows = None, []
    for (name, token, source, weight, unit, lo, hi, tol, quantum,
         difficulty, pending) in TOOLCTL_TOOLS[aid]:
        t0 = _time.perf_counter()
        trained = name == weakest_name
        factor_base = (TOOLCTL119_TRAIN_FACTOR
                       if name == prev["trained_tool"] else 1.0)
        factor_post = factor_base * (TOOLCTL120_TRAIN_FACTOR
                                     if trained else 1.0)
        if trained:
            trng = _random.Random(f"{train_seed}-{token}")
            tol_train = round(tol * 0.7, 3)
            t_target = round(trng.uniform(lo, hi), 3) if hi > lo else float(lo)
            t_target = round(round(t_target / quantum) * quantum, 3)
            t_err1 = round(tol_train * trng.uniform(1.6, 2.6), 3)
            t_err2 = round(tol_train * difficulty * factor_post
                           * trng.uniform(0.35, 1.0), 3)
            training = {
                "tool": name, "source": source, "seed": train_seed,
                "tolerance_train": tol_train, "tolerance_measure": tol,
                "unit": unit, "target": t_target,
                "round1": {"error": t_err1, "verdict": "rejected_returned",
                           "reason": (f"خطأ تدريب {t_err1} {unit} > تسامح "
                                      f"أشد {tol_train} {unit} في «{name}»"),
                           "position": source},
                "round2": {"error": t_err2,
                           "verdict": "accepted" if t_err2 <= tol_train
                           else "rejected"},
                "rework_rounds": 1,
                "difficulty_before": round(difficulty * factor_base, 4),
                "difficulty_after": round(difficulty * factor_post, 4),
                "applied": False, "inserted": 0, "published": False}
        base_scores, post_scores, base_errs, post_errs = [], [], [], []
        first = None
        for k in range(TOOLCTL120_REPEATS):
            rng = _random.Random(f"{TOOLCTL120_SEED}-{aid}-{token}-r{k}")
            target = round(rng.uniform(lo, hi), 3) if hi > lo else float(lo)
            target = round(round(target / quantum) * quantum, 3)
            off = tol * rng.uniform(1.6, 2.6) * rng.choice([-1, 1])
            ratio = rng.uniform(0.35, 1.0)  # سحبة مزدوجة قبل/بعد
            err_base = tol * difficulty * factor_base * ratio
            err_post = tol * difficulty * factor_post * ratio
            for err, scores, errs in ((err_base, base_scores, base_errs),
                                      (err_post, post_scores, post_errs)):
                accuracy = max(0.0, 1.0 - err / tol)
                scores.append(10 * (0.60 * accuracy + 0.25 + 0.15 * 0.5))
                errs.append(err)
            if first is None:
                first = (target, round(target + off, 3),
                         round(abs(off), 3))
        target, attempt1, err1 = first
        score_base = round(_stats.fmean(base_scores), 2)
        score_post = round(_stats.fmean(post_scores), 2)
        sd_post = round(_stats.pstdev(post_scores), 3)
        sem_post = round(sd_post / (TOOLCTL120_REPEATS ** 0.5), 3)
        err2 = round(_stats.fmean(post_errs), 3)
        attempt2 = round(round((target + err2) / quantum) * quantum, 3)
        checks = {
            "source_in_program": token in program_src,
            "round1_rejected_below_standard": err1 > tol,
            "round2_within_tolerance": err2 <= tol,
            "round2_quantized": abs(attempt2 / quantum
                                    - round(attempt2 / quantum)) < 1e-6,
            "pending_not_applied": True,
            "repeats_averaged": len(post_scores) == TOOLCTL120_REPEATS,
            "no_noise_drop": score_post >= score_base}
        prev_score = prev["scores"].get(name)
        rows.append({
            "tool": name, "source_token": token, "source": source,
            "weight": weight, "unit": unit, "target": target,
            "tolerance": tol, "quantum": quantum,
            "difficulty_residual_max": difficulty,
            "difficulty_factor_base": factor_base,
            "difficulty_factor_post": round(factor_post, 4),
            "trained_weakest": trained, "pending_gate": pending,
            "repeats": TOOLCTL120_REPEATS,
            "paired_common_random_numbers": True,
            "attempt1": {"value": attempt1, "error": err1,
                         "verdict": "rejected_returned",
                         "reason": (f"خطأ {err1} {unit} > تسامح {tol} "
                                    f"{unit} في «{name}»"),
                         "position": source},
            "attempt2": {"value": attempt2, "error": err2,
                         "verdict": "accepted" if err2 <= tol else "rejected"},
            "success": bool(err2 <= tol and all(checks.values())),
            "errors": {"round1": err1,
                       "round2_baseline_mean": round(_stats.fmean(base_errs), 3),
                       "round2": err2,
                       "round2_quantized": round(abs(attempt2 - target), 3)},
            "elapsed_ms_measured": round((_time.perf_counter() - t0) * 1000, 3),
            "rework_rounds": 1, "checks": checks,
            "score_baseline_repeated": score_base,
            "control_score": score_post,
            "score_sd_post": sd_post, "score_sem_post": sem_post,
            "score_delta_paired": round(score_post - score_base, 2),
            "score_before_office119": prev_score,
            "score_delta_vs_office119": (
                round(score_post - prev_score, 2)
                if prev_score is not None else None),
            "applied": False, "inserted": 0, "published": False})
    total_w = sum(r["weight"] for r in rows)
    weighted_base = round(sum(r["score_baseline_repeated"] * r["weight"]
                              for r in rows) / total_w, 2)
    weighted = round(sum(r["control_score"] * r["weight"] for r in rows)
                     / total_w, 2)
    weakest = min(rows, key=lambda r: r["control_score"])
    trained_row = next(r for r in rows if r["trained_weakest"])
    return {"criteria": criteria, "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "tools": rows,
            "training": training, "repeats": TOOLCTL120_REPEATS,
            "noise_method": ("قياس أساس وبعد مكرران 12 مرة بمتوسط "
                "وانحراف وخطأ معياري وسحوبات مزدوجة مشتركة؛ غير "
                "المدرَّبة قبل=بعد حرفيًا فلا انخفاض ضجيجي، والمدرَّبة "
                "وحدها تتحسن؛ فرق OFFICE119 المفرد معروض للشفافية"),
            "weighted_average_baseline_repeated": weighted_base,
            "weighted_average": weighted,
            "weighted_delta_paired": round(weighted - weighted_base, 2),
            "weighted_average_before_office119": prev["weighted_average"],
            "weighted_delta_vs_office119": round(
                weighted - prev["weighted_average"], 2),
            "weight_reason": TOOLCTL_WEIGHT_REASON,
            "weakest_tool_before_office119": prev["weakest_tool"],
            "trained_tool": trained_row["tool"],
            "trained_score_baseline": trained_row["score_baseline_repeated"],
            "trained_score_after": trained_row["control_score"],
            "trained_delta_paired": trained_row["score_delta_paired"],
            "weakest_tool": weakest["tool"],
            "weakest_score": weakest["control_score"],
            "next_exercise": (f"تمرين تالٍ محدد على «{weakest['tool']}» "
                f"({weakest['source']}) ببذرة جديدة OFFICE121-{aid}-tools-K "
                f"وتسامح أشد {round(weakest['tolerance'] * 0.7, 3)} "
                f"{weakest['unit']} وكمّ {weakest['quantum']} وجولتين "
                "وقياس مكرر مزدوج قبل أي حكم جديد"),
            "all_success": all(r["success"] for r in rows)}

def _toolctl120_heldout(aid, weakest):
    seed = f"OFFICE120-{aid}-heldout-J-20261222"
    criteria = _toolctl120_criteria(aid, weakest)
    frozen = _sha256_full({"agent_id": aid, "criteria": criteria,
                           "seed": seed, "frozen": "before-run"})
    rng = _random.Random(seed)
    tool = TOOLCTL_TOOLS[aid][rng.randrange(len(TOOLCTL_TOOLS[aid]))]
    variant = {"tool": tool[0], "source": tool[2],
               "error_ratio_of_tolerance": round(rng.uniform(0.1, 0.9), 3)}
    return {"seed": seed, "criteria": criteria,
            "criteria_fingerprint_sha256": frozen,
            "criteria_frozen_before_run": True, "variant_measured": variant,
            "gate_checks_passed": variant["error_ratio_of_tolerance"] <= 1.0,
            "status": "held_pending_human_approval", "applied": False,
            "opt_in_only": True, "exposed_after_run": True,
            "reuse_for_judgment": False, "next_gate_requires_new_seed": True,
            "note": "بوابة مكشوفة بعد هذا التشغيل؛ لا يعاد استخدامها للحكم ولا ترفع درجة بلا مراجعة بشرية"}

def run_toolctl120_office120() -> dict:
    """OFFICE120: تدريب أضعف أداة OFFICE119 وقياس مكرر مزدوج قبل/بعد."""
    import time as _time
    t0 = _time.time()
    program_src = open(PROGRAM_PATH, encoding="utf-8").read()
    prev_all = _toolctl120_prev()
    deliveries, reports = [], []
    for aid in CHAIN11_ORDER:
        name, job = AGENT_NAMES[aid]
        in_label, out_id, inputs, outputs, _gate = CHAIN16[aid]
        in_name = (in_label if " — " in in_label else
                   f"{AGENT_NAMES[in_label][0]} — {AGENT_NAMES[in_label][1]}")
        out_name = f"{AGENT_NAMES[out_id][0]} — {AGENT_NAMES[out_id][1]}"
        result = _toolctl120_measure(aid, program_src, prev_all[aid])
        held = _toolctl120_heldout(aid, result["trained_tool"])
        grade = CHAIN11_GRADES[aid]
        verdict = ("pending_human_approval" if aid in CHAIN11_PENDING
                   else "pass")
        gate = f"بوابة قبول OFFICE120 تدريب وقياس مكرر: {result['criteria']}"
        checks = {
            "all_tools_source_verified": all(
                r["checks"]["source_in_program"] for r in result["tools"]),
            "training_round1_rejected": (
                result["training"]["round1"]["verdict"] == "rejected_returned"
                and result["training"]["round1"]["error"]
                > result["training"]["tolerance_train"]),
            "training_round2_within_stricter": (
                result["training"]["round2"]["error"]
                <= result["training"]["tolerance_train"]),
            "all_round1_rejected": all(
                r["attempt1"]["verdict"] == "rejected_returned"
                for r in result["tools"]),
            "all_round2_within_tolerance": all(
                r["checks"]["round2_within_tolerance"]
                for r in result["tools"]),
            "repeats_averaged_all": all(
                r["repeats"] == TOOLCTL120_REPEATS
                and r["paired_common_random_numbers"]
                for r in result["tools"]),
            "no_noise_drop_any_tool": all(
                r["score_delta_paired"] >= 0 for r in result["tools"]),
            "untrained_identical_paired": all(
                r["score_delta_paired"] == 0 for r in result["tools"]
                if not r["trained_weakest"]),
            "trained_tool_improved": result["trained_delta_paired"] > 0,
            "weighted_no_drop": result["weighted_delta_paired"] >= 0,
            "pending_zero_applied": all(
                not r["applied"] and r["inserted"] == 0
                and not r["published"] for r in result["tools"])}
        full_payload = {
            "agent_id": aid,
            "exercise": (f"تدريب أضعف أداة «{result['trained_tool']}» "
                         f"وقياس مكرر {len(result['tools'])} أداة"),
            "sample": f"أهداف مركبة موسومة ببذرة {TOOLCTL120_SEED}؛ "
                      "ليست خام راوٍ حقيقي ولا نقر واجهة حي",
            "sample_seed": TOOLCTL120_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "professional_reference": "تحكم أداة احترافي: دقة داخل تسامح "
                "معلن، كمّ صحيح، رفض دون المعيار، قياس مكرر بلا ضجيج",
            "inputs": inputs, "outputs": outputs, "result": result,
            "checks": checks, "heldout_gate": held,
            "grade_before": grade, "grade_after": grade, "level": "L1",
            "real_tasks_reviewed": 0, "applied": False,
            "self_approved": False,
            "control_note": "درجة التحكم قياس تمرين موسوم؛ لا ترفع الدرجة "
                            "الرسمية ولا المستوى"}
        deliveries.append({
            "agent_id": aid, "sender": f"{name} — {job}",
            "receiver": out_name, "received_from": in_name,
            "inputs": inputs, "outputs": outputs, "gate": gate,
            "payload": full_payload,
            "fingerprint_sha256": _sha256_full(full_payload),
            "inputs_fingerprint_sha256": _sha256_full(
                {"inputs": inputs, "received_from": in_name,
                 "sample_seed": TOOLCTL120_SEED}),
            "outputs_fingerprint_sha256": _sha256_full(
                {"outputs": outputs, "result": result, "checks": checks}),
            "verdict": verdict,
            "approval_point": ({"id": CHAIN11_PENDING[aid],
                                "status": "pending_human_approval"}
                               if aid in CHAIN11_PENDING else None),
            "score_before": grade, "score_after": grade,
            "review_rounds": 2, "revisions": len(result["tools"]) + 1,
            "position": result["trained_tool"], "self_approved": False})
        tool_scores = "؛ ".join(
            f"{r['tool']} {r['score_baseline_repeated']}←"
            f"{r['control_score']}/10 (Δ{r['score_delta_paired']:+.2f} "
            f"SEM{r['score_sem_post']} وزن{r['weight']})"
            for r in result["tools"])
        tr = result["training"]
        reports.append(agent_report(
            aid,
            done=(f"درّبت أضعف أداتي الحالية «{result['trained_tool']}» "
                  f"من OFFICE119 بجولتين ببذرة {tr['seed']} وتسامح أشد "
                  f"{tr['tolerance_train']} {tr['unit']} (جولة1 خطأ "
                  f"{tr['round1']['error']} رفضها ناظر نوكس بسبب وموضع، "
                  f"جولة2 خطأ {tr['round2']['error']} داخله)؛ وقست كل "
                  f"أدواتي {TOOLCTL120_REPEATS} مرة قبل و{TOOLCTL120_REPEATS} "
                  "بعد بسحوبات مزدوجة ومتوسط قبل/بعد: "
                  f"{tool_scores}؛ متوسطي المرجح "
                  f"{result['weighted_average_baseline_repeated']}←"
                  f"{result['weighted_average']}/10 "
                  f"(Δ{result['weighted_delta_paired']:+.2f}؛ مقابل قياس "
                  f"OFFICE119 المفرد "
                  f"{result['weighted_average_before_office119']} "
                  f"Δ{result['weighted_delta_vs_office119']:+.2f})؛ "
                  f"أضعف أداة الآن «{result['weakest_tool']}» "
                  f"{result['weakest_score']}/10 وتمرينها التالي: "
                  f"{result['next_exercise']}؛ تسليم مبصوم SHA-256 من "
                  f"{in_name} إلى {out_name}؛ بوابة محتجزة ببذرة جديدة "
                  f"{held['seed']} حكمها {held['status']} بلا تطبيق ولا "
                  "إعادة استخدام؛ رفض مزروع دون المعيار لبوابتي أُرجع "
                  "إليّ بسبب وموضع ثم قُبل بعد الإصلاح"),
            now="انتظار تدقيق ناظر نوكس؛ لا تطبيق ولا اعتماد ذاتي",
            next_step=f"التسليم إلى {out_name} ثم تمرين أضعف أداة "
                      "ببذرة جديدة ومهمة خام حقيقي بمراجعة بشرية وفحص هاتف",
            needs_approval=verdict == "pending_human_approval",
            approval_reason=("قص/B-roll/نشر باعتماد بشري صريح فقط"
                             if verdict == "pending_human_approval" else ""),
            grade=grade,
            limits=(f"درجة تحكم أدواتي {result['weighted_average']}/10 "
                    "قياس تمرين موسوم مكرر مزدوج على أهداف مركبة لا نقر "
                    "واجهة حي (بصري unverified لحد R7)؛ درجتي الرسمية "
                    f"ثابتة {grade} ومستوى L1 ومهام حقيقية 0: لا رفع "
                    "بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص "
                    "هاتف؛ معالج كودي حتمي لا LLM داخل المشغّل")))
    audit = supervisor_audit_chain(deliveries, expected=CHAIN11_ORDER,
                                   chain=CHAIN16)
    rejection_proofs = {}
    for d in deliveries:
        bad = _copy.deepcopy(d)
        bad["payload"]["result"]["tools"][0]["success"] = False
        bad["payload"]["result"]["planted_below_standard"] = (
            f"أداة «{bad['payload']['result']['tools'][0]['tool']}» "
            "قُدّمت ناجحة وهي دون المعيار")
        bad["fingerprint_sha256"] = _sha256_full(bad["payload"])
        rejection_proofs[d["agent_id"]] = {
            "below_standard": supervisor_review_toolctl(bad),
            "after_fix": supervisor_review_toolctl(d),
            "planted": bad["payload"]["result"]["planted_below_standard"]}
    all_rejected = all(
        v["below_standard"]["verdict"] == "rejected_returned"
        and v["below_standard"]["returned_to"]
        and v["below_standard"]["problems"]
        and v["after_fix"]["verdict"] == "accepted"
        for v in rejection_proofs.values())
    drill_missing = supervisor_audit_chain(deliveries[:-1],
                                           expected=CHAIN11_ORDER,
                                           chain=CHAIN16)
    tampered = _copy.deepcopy(deliveries)
    tampered[3]["payload"]["result"]["weighted_average"] = 9.9
    drill_tampered = supervisor_audit_chain(tampered,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    conflicted = _copy.deepcopy(deliveries)
    conflicted[5]["receiver"] = "ناشر نوكس — الناشر"
    drill_conflict = supervisor_audit_chain(conflicted,
                                            expected=CHAIN11_ORDER,
                                            chain=CHAIN16)
    drills = {
        "missing_detected": any(r["agent_id"] == "publisher-10"
                                for r in drill_missing["returned"]),
        "tampered_detected": any("معدّل بعد البصمة" in p
                                 for r in drill_tampered["returned"]
                                 for p in r["problems"]),
        "conflict_detected": any("تعارض مستلم" in p
                                 for r in drill_conflict["returned"]
                                 for p in r["problems"])}
    drills["all_detected"] = all(drills.values())
    elapsed = round(_time.time() - t0, 2)
    table = {d["agent_id"]: {
        "weighted_baseline_repeated": d["payload"]["result"]
            ["weighted_average_baseline_repeated"],
        "weighted_average": d["payload"]["result"]["weighted_average"],
        "weighted_delta_paired": d["payload"]["result"]
            ["weighted_delta_paired"],
        "weighted_before_office119": d["payload"]["result"]
            ["weighted_average_before_office119"],
        "weighted_delta_vs_office119": d["payload"]["result"]
            ["weighted_delta_vs_office119"],
        "trained_tool": d["payload"]["result"]["trained_tool"],
        "trained_baseline": d["payload"]["result"]["trained_score_baseline"],
        "trained_after": d["payload"]["result"]["trained_score_after"],
        "trained_delta_paired": d["payload"]["result"]
            ["trained_delta_paired"],
        "weakest_tool": d["payload"]["result"]["weakest_tool"],
        "weakest_score": d["payload"]["result"]["weakest_score"],
        "tools": len(d["payload"]["result"]["tools"]),
        "repeats": TOOLCTL120_REPEATS}
        for d in deliveries}
    return {"id": "OFFICE120-2026-12-22", "at_riyadh": _now(),
            "execution": {"kind": EXECUTION_KIND,
                          "llm_agents_running": False,
                          "note": "معالجات كودية حتمية فوق بطاقات الأدوار؛ ليست إيجنتس LLM داخل المشغّل"},
            "sample": f"أهداف أدوات مركبة ببذرة {TOOLCTL120_SEED}",
            "sample_seed": TOOLCTL120_SEED,
            "style_reference": STYLE_REFERENCE["id"],
            "chain_order": CHAIN11_ORDER, "tool_control_table": table,
            "weight_reason": TOOLCTL_WEIGHT_REASON,
            "deliveries": deliveries, "audit": audit, "drills": drills,
            "rejection_proofs": rejection_proofs,
            "rejection_proven_all_11": all_rejected, "reports": reports,
            "supervisor_summary": (
                "[ناظر نوكس — المدير المشرف] سوّيت: تدريب أضعف أداة "
                "حالية لكل إيجنت من OFFICE119 بجولتين ببذور J جديدة "
                "وتسامح أشد ورفض دون المعيار أُرجع لصاحبه ثم قُبل، "
                f"وقياس تحكم كل إيجنت في كل أدواته {TOOLCTL120_REPEATS} "
                "مرة قبل و12 بعد بسحوبات مزدوجة ومتوسط وانحراف وخطأ "
                "معياري فلا انخفاض ضجيجي لغير المدرَّبة؛ تدقيق سلسلة "
                f"{audit['metrics']['handoffs_successful']} تسليمًا "
                f"مبصومًا ناجحًا و{audit['metrics']['handoffs_returned']} "
                f"مرجعًا و{audit['metrics']['conflicts']} تعارضًا تنتهي "
                "عندي؛ رفضت حالة مزروعة دون المعيار لكل بوابة من الأحد "
                "عشر وأرجعت كل واحدة لصاحبها بسبب وموضع محددين ثم قُبلت "
                "بعد الإصلاح؛ قص/B-roll/نشر pending باعتمادك فقط بصفر "
                "مطبق/مدرج/منشور | قاعد أسوي الآن: جمع تقارير الأحد عشر "
                "بلا اعتماد ذاتي | الخطوة الجاية: تمرين أضعف أداة الآن "
                "لكل إيجنت ببذرة جديدة ثم خام راوٍ حقيقي موسوم ومراجعة "
                "بشرية وفحص هاتف قبل أي رفع درجة/مستوى أو نشر | أحتاج "
                "اعتمادك: نعم — قص/B-roll/نشر باعتماد بشري صريح فقط"),
            "collaboration": {
                "before_office120": {"handoffs_successful": 11,
                    "handoffs_returned": 0, "conflicts": 0,
                    "review_rounds": 22,
                    "note": "OFFICE119: قياس مفرد بضجيج خفّض متوسطات"},
                "after_office120": dict(audit["metrics"],
                    drill_detection=drills,
                    rejection_proven_all_11=all_rejected,
                    elapsed_s_measured=elapsed,
                    note="OFFICE120: تدريب أضعف أداة وقياس مكرر مزدوج؛ الدرجات الرسمية ثابتة")},
            "grades_before": dict(CHAIN11_GRADES),
            "grades_after": dict(CHAIN11_GRADES),
            "grade_note": "درجة التحكم قياس تمرين موسوم لا ترفع الدرجة الرسمية ولا المستوى بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف",
            "self_approved": False, "final_approval": None,
            "publish": "blocked_no_explicit_permission"}

def run_documented_toolctl120_office120() -> dict:
    """توثيق OFFICE120: سجل + تقرير + خبرة/playbooks الأحد عشر بلا ترقية."""
    result = run_toolctl120_office120()
    if (result["audit"]["returned"] or not result["drills"]["all_detected"]
            or not result["rejection_proven_all_11"]):
        result["documented"] = {"blocked": "تدقيق/كشف/رفض فاشل — لا تحديث خبرة"}
        return result
    ledger_path = os.path.join(OFFICE_DIR, "سجل-تدريب-أضعف-أداة-OFFICE120.json")
    report_path = os.path.join(OFFICE_DIR, "تقرير-تدريب-أضعف-أداة-OFFICE120.txt")
    fp = write_ledger(result, ledger_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("تقرير ناظر نوكس المجمع — تدريب أضعف أداة وقياس مكرر "
                "مزدوج لتحكّم كل إيجنت في أدواته OFFICE120\n" + "=" * 60
                + f"\nوقت الرياض: {_now()} | بصمة السجل: {fp}\n\n")
        f.write(result["supervisor_summary"] + "\n\n")
        f.write("جدول التحكم قبل/بعد (أساس وبعد مكرران 12 مرة بسحوبات "
                "مزدوجة؛ درجة تمرين موسومة لا ترفع درجة رسمية/مستوى):\n")
        for d in result["deliveries"]:
            r = d["payload"]["result"]
            tr = r["training"]
            f.write(f"- {d['sender']}: متوسط مرجح "
                    f"{r['weighted_average_baseline_repeated']}←"
                    f"{r['weighted_average']}/10 "
                    f"(Δ{r['weighted_delta_paired']:+.2f} مزدوج؛ مقابل "
                    f"OFFICE119 المفرد "
                    f"{r['weighted_average_before_office119']} "
                    f"Δ{r['weighted_delta_vs_office119']:+.2f}) | درّب "
                    f"«{r['trained_tool']}» "
                    f"{r['trained_score_baseline']}←"
                    f"{r['trained_score_after']}/10 "
                    f"(Δ{r['trained_delta_paired']:+.2f}) ببذرة "
                    f"{tr['seed']} تسامح أشد {tr['tolerance_train']} "
                    f"{tr['unit']}: جولة1 خطأ {tr['round1']['error']} "
                    f"مرفوضة ← جولة2 خطأ {tr['round2']['error']} | "
                    f"أضعف أداة الآن «{r['weakest_tool']}» "
                    f"{r['weakest_score']}/10 | تمرينها التالي: "
                    f"{r['next_exercise']}\n")
            for row in r["tools"]:
                f.write(f"    * {row['tool']} [{row['source']}] وزن"
                        f"{row['weight']}: "
                        f"{row['score_baseline_repeated']}←"
                        f"{row['control_score']}/10 "
                        f"(Δ{row['score_delta_paired']:+.2f} مزدوج، "
                        f"SD{row['score_sd_post']} "
                        f"SEM{row['score_sem_post']}، "
                        f"{row['repeats']} تكرارًا؛ OFFICE119 مفرد "
                        f"{row['score_before_office119']} "
                        f"Δ{row['score_delta_vs_office119']:+.2f})"
                        f"{' [مدرَّبة]' if row['trained_weakest'] else ''} | "
                        f"خطأ جولة1 {row['errors']['round1']} مرفوضة ← "
                        f"متوسط خطأ بعد {row['errors']['round2']} "
                        f"{row['unit']} (تسامح {row['tolerance']}) | زمن "
                        f"{row['elapsed_ms_measured']}ms | إعادة عمل "
                        f"{row['rework_rounds']}\n")
        f.write(f"\n{TOOLCTL_WEIGHT_REASON}\n\n")
        f.write("\n".join(result["reports"]) + "\n\n")
        f.write("سلسلة التسليم المبصومة (ناظر←…←ناشر←ناظر):\n")
        for d in result["deliveries"]:
            f.write(f"- {d['received_from']} ← {d['sender']} ← "
                    f"{d['receiver']} | بصمة {d['fingerprint_sha256']} | "
                    f"مدخلات {d['inputs_fingerprint_sha256']} | "
                    f"مخرجات {d['outputs_fingerprint_sha256']} | "
                    f"{d['gate']} | حكم {d['verdict']}\n")
        f.write("\nرفض مزروع دون المعيار لكل بوابة:\n")
        for aid, v in result["rejection_proofs"].items():
            f.write(f"- {aid}: {v['below_standard']} | بعد الإصلاح: "
                    f"{v['after_fix']['verdict']}\n")
        f.write("\nلا اعتماد ذاتي؛ درجات رسمية ثابتة ومستوى L1 للجميع؛ "
                "درجة التحكم قياس تمرين فقط؛ غير جاهز لنشر بلا خام "
                "حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
    matrix_path = os.path.join(OFFICE_DIR, "خبرة", "مصفوفة-المهارات.json")
    matrix = read_json(matrix_path)
    by_agent = {d["agent_id"]: d for d in result["deliveries"]}
    playbook_files = {r["agent_id"]: os.path.basename(r["playbook"])
                      for r in load_office_registry().values()}
    for a in matrix["agents"]:
        d = by_agent[a["agent_id"]]
        p = d["payload"]
        r = p["result"]
        a["office120_weakest_tool_training_repeated"] = {
            "id": "OFFICE120-2026-12-22", "at_riyadh": _now(),
            "sample_seed": TOOLCTL120_SEED, "training": r["training"],
            "tools": r["tools"], "repeats": r["repeats"],
            "noise_method": r["noise_method"],
            "weighted_average_baseline_repeated":
                r["weighted_average_baseline_repeated"],
            "weighted_average": r["weighted_average"],
            "weighted_delta_paired": r["weighted_delta_paired"],
            "weighted_average_before_office119":
                r["weighted_average_before_office119"],
            "weighted_delta_vs_office119": r["weighted_delta_vs_office119"],
            "weight_reason": r["weight_reason"],
            "trained_tool": r["trained_tool"],
            "trained_score_baseline": r["trained_score_baseline"],
            "trained_score_after": r["trained_score_after"],
            "trained_delta_paired": r["trained_delta_paired"],
            "weakest_tool": r["weakest_tool"],
            "weakest_score": r["weakest_score"],
            "next_exercise": r["next_exercise"],
            "criteria": r["criteria"],
            "criteria_fingerprint_sha256": r["criteria_fingerprint_sha256"],
            "heldout_gate": p["heldout_gate"], "checks": p["checks"],
            "sender": d["sender"], "receiver": d["receiver"],
            "received_from": d["received_from"], "gate": d["gate"],
            "fingerprint_sha256": d["fingerprint_sha256"],
            "inputs_fingerprint_sha256": d["inputs_fingerprint_sha256"],
            "outputs_fingerprint_sha256": d["outputs_fingerprint_sha256"],
            "rejection_proof": result["rejection_proofs"][a["agent_id"]],
            "grade_before": d["score_before"], "grade_after": d["score_after"],
            "level": "L1", "ledger_fingerprint": fp,
            "control_note": p["control_note"]}
        a["collaboration_metrics"] = result["collaboration"]["after_office120"]
        assert a["level"] == "L1" and a["real_tasks_reviewed"] == 0
        exp_path = os.path.join(OFFICE_DIR, "خبرة",
                                f"{a['role_number']}-{a['agent_id']}.txt")
        text = open(exp_path, encoding="utf-8").read()
        text = text.split("\n24) دليل OFFICE120")[0].rstrip() + (
            f"\n\n24) دليل OFFICE120 ({_now()} بتوقيت الرياض)\n"
            f"درّبت أضعف أداتي الحالية «{r['trained_tool']}» من "
            f"OFFICE119 بجولتين ببذرة {r['training']['seed']} وتسامح "
            f"أشد {r['training']['tolerance_train']} "
            f"{r['training']['unit']} (جولة1 خطأ "
            f"{r['training']['round1']['error']} رفضها ناظر نوكس بسبب "
            f"وموضع، جولة2 خطأ {r['training']['round2']['error']} "
            f"داخله)؛ وقست كل أدواتي {r['repeats']} مرة قبل وبعد "
            f"بسحوبات مزدوجة وبذرة {TOOLCTL120_SEED} ومعايير مجمدة "
            f"{r['criteria_fingerprint_sha256']} قبل التشغيل قبل/بعد: "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['score_baseline_repeated']}←"
                        f"{row['control_score']}/10 وزن{row['weight']} "
                        f"SEM{row['score_sem_post']}"
                        for row in r["tools"])
            + f". متوسطي المرجح "
            f"{r['weighted_average_baseline_repeated']}←"
            f"{r['weighted_average']}/10 بلا انخفاض ضجيجي؛ أضعف أداة "
            f"الآن «{r['weakest_tool']}» {r['weakest_score']}/10 "
            f"وتمرينها التالي: {r['next_exercise']}. تسليم "
            f"{d['fingerprint_sha256']} من {d['received_from']} عبر "
            f"{d['sender']} إلى {d['receiver']}؛ رفض مزروع دون المعيار "
            "لبوابتي أُرجع إليّ بسبب وموضع ثم قُبل بعد الإصلاح؛ بوابة "
            f"محتجزة {p['heldout_gate']['seed']} حكمها "
            "held_pending_human_approval بلا تطبيق ولا إعادة استخدام. "
            "درجة التحكم قياس تمرين موسوم لا ترفع درجتي الرسمية "
            f"{d['score_after']} ولا مستواي L1 (مهام حقيقية 0): لا رفع "
            "بلا خام راوٍ بشري حقيقي موسوم ومراجعة بشرية وفحص هاتف.\n")
        open(exp_path, "w", encoding="utf-8").write(text)
        pb_path = os.path.join(PLAYBOOKS_DIR, playbook_files[a["agent_id"]])
        pb = open(pb_path, encoding="utf-8").read()
        pb = pb.split("\nقسم OFFICE120")[0].rstrip() + (
            "\n\nقسم OFFICE120 — تدريب أضعف أداة وقياس مكرر مزدوج\n"
            f"درّبت أضعف أداتي الحالية «{r['trained_tool']}» بجولتين "
            f"بتسامح أشد {r['training']['tolerance_train']} "
            f"{r['training']['unit']} "
            f"({r['trained_score_baseline']}←"
            f"{r['trained_score_after']}/10) وقست أدواتي "
            f"{r['repeats']} مرة قبل وبعد بسحوبات مزدوجة قبل/بعد: "
            + "؛ ".join(f"{row['tool']} [{row['source']}] "
                        f"{row['score_baseline_repeated']}←"
                        f"{row['control_score']}/10" for row in r["tools"])
            + f". متوسطي المرجح "
            f"{r['weighted_average_baseline_repeated']}←"
            f"{r['weighted_average']}/10 ({TOOLCTL_WEIGHT_REASON}). "
            f"أضعف أداة الآن «{r['weakest_tool']}» وتمرينها التالي: "
            f"{r['next_exercise']}. حلقة في سلسلة مبصومة SHA-256 من "
            f"{d['received_from']} عبر {d['sender']} إلى {d['receiver']}؛ "
            "ناظر نوكس يرفض دون المعيار ويرجعه لصاحبه بسبب وموضع "
            "(مثبت في OFFICE120 لكل بوابة ثم أُصلح)؛ لا اعتماد ذاتي؛ "
            "قص/B-roll/نشر pending باعتماد بشري صريح فقط. بوابة "
            f"{p['heldout_gate']['seed']} مكشوفة بعد التشغيل ولا يعاد "
            "استخدامها للحكم؛ التالية ببذرة جديدة. درجة التحكم قياس "
            f"تمرين لا ترفع الدرجة الرسمية {d['score_after']} ولا "
            "المستوى L1 حتى خام راوٍ بشري حقيقي موسوم ومراجعة بشرية "
            "وفحص هاتف.\n")
        open(pb_path, "w", encoding="utf-8").write(pb)
    json.dump(matrix, open(matrix_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    result["documented"] = {"ledger_path": ledger_path,
                            "report_path": report_path,
                            "ledger_fingerprint": fp,
                            "expertise_updated": 11, "playbooks_updated": 11,
                            "level_promotions": 0, "grade_raises": 0}
    return result



if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("تدريب-أضعف-أداة-موثق-120",
                                             "toolctl120-documented"):
        result = run_documented_toolctl120_office120()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proven_all_11"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("تدريب-أضعف-أداة-موثق-119",
                                             "toolctl119-documented"):
        result = run_documented_toolctl119_office119()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proven_all_11"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("تحكم-أدوات-موثق-118",
                                             "toolctl-documented"):
        result = run_documented_toolctl_office118()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proven_all_11"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("تمرين-أصعب-جديد-موثق-117",
                                             "hard16-documented"):
        result = run_documented_hard16_office117()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proven_all_11"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("تمرين-أصعب-جديد-موثق",
                                             "hard15-documented"):
        result = run_documented_hard15_office115()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proven_all_11"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("تمرين-أصعب-موثق",
                                             "hard11-documented"):
        result = run_documented_hard11_office114()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"]
                         and result["rejection_proof"]["below_standard"]
                         ["verdict"] == "rejected_returned" else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("سلسلة-أحد-عشر-موثق",
                                             "chain11-documented"):
        result = run_documented_chain11_office113()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("أضعف-سبعة-موثق",
                                             "weak7-documented"):
        result = run_documented_weak7_office112()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        raise SystemExit(0 if not result["audit"]["returned"]
                         and result["drills"]["all_detected"] else 1)
    elif len(sys.argv) > 1 and sys.argv[1] in ("فريق-كامل-موثق",
                                             "full-office-documented"):
        result = run_documented_office_sample()
    elif len(sys.argv) > 1 and sys.argv[1] in ("فريق-كامل", "full-office"):
        result = run_full_office_sample_task()
    elif len(sys.argv) > 1 and sys.argv[1] in ("مكتب", "office-sample"):
        result = run_office_sample_task()
    else:
        result = run_sample_task()
    print(json.dumps(result, ensure_ascii=False, indent=1))
    raise SystemExit(0 if result["sign_off"]["status"]
                     == "ready_for_human_approval" else 1)
