#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
meta.py — Meta-Prompt التحسين الذاتي بعد كل مهمة، تنفيذيًا:
سجل دائم (سجل-تحسين-ذاتي.json): ما الضعف؟ ما الإصلاح المنفذ/المقترح؟ ما الدليل؟
ضعف يتكرر مرتين يتصعّد تلقائيًا إلى مرشح قاعدة منزل، وكل مراجعة تخرج بخطوة
تالية واحدة محددة بدل كلام عام.
"""
import json, os
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "سجل-تحسين-ذاتي.json")

def _now():
    return datetime.now(ZoneInfo("Asia/Riyadh")).isoformat(timespec="seconds")

def load_log(path=LOG):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as _json_file:
            return json.load(_json_file)
    return {"مراجعات": []}

def review_task(task, weakness, fix_applied=None, fix_proposed=None,
                evidence=None, path=LOG):
    """مراجعة ما بعد مهمة. إصلاح منفذ أو مقترح إلزامي — ضعف بلا إصلاح مرفوض."""
    if not weakness or not (fix_applied or fix_proposed):
        raise ValueError("مراجعة ناقصة: ضعف + إصلاح (منفذ أو مقترح) إلزاميان")
    log = load_log(path)
    prior = [r for r in log["مراجعات"]
             if r["ضعف"].strip().lower() == weakness.strip().lower()]
    escalate = len(prior) >= 1  # هذه ثاني مرة على الأقل
    entry = {"مهمة": task, "وقت_الرياض": _now(), "ضعف": weakness,
             "إصلاح_منفذ": fix_applied, "إصلاح_مقترح": fix_proposed,
             "دليل": evidence, "تكرار_الضعف": len(prior) + 1,
             "تصعيد_لقاعدة_منزل": escalate}
    log["مراجعات"].append(entry)
    with open(path, "w", encoding="utf-8") as _f2_file:
        json.dump(log, _f2_file, ensure_ascii=False, indent=1)
    nxt = (f"حوّل «{weakness}» إلى قاعدة منزل وفحص آلي قبل المهمة التالية"
           if escalate else
           (f"نفّذ المقترح: {fix_proposed}" if fix_proposed and not fix_applied
            else "راقب ظهور الضعف نفسه في المهمة التالية وقارن بالدليل"))
    return {"إدخال": entry, "خطوة_تالية": nxt, "مراجعات_الآن": len(log["مراجعات"])}

def summary(path=LOG):
    log = load_log(path)
    from collections import Counter
    c = Counter(r["ضعف"] for r in log["مراجعات"])
    return {"مراجعات": len(log["مراجعات"]),
            "أضعاف_متكررة": {k: v for k, v in c.items() if v > 1},
            "بلا_إصلاح_منفذ": [r["مهمة"] for r in log["مراجعات"] if not r["إصلاح_منفذ"]]}
