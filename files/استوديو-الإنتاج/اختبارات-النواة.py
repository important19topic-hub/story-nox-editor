#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات نواة البرنامج — تشغيل: python3 اختبارات-النواة.py"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "core", os.path.join(HERE, "نواة-البرنامج.py"))
core = importlib.util.module_from_spec(spec)
sys.modules["core"] = core
spec.loader.exec_module(core)

passed = failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name}")


p = core.Project.from_dict({"name": "تجربة", "clips": [{"path": "a.mp4", "end": 5}]})
check("مشروع صالح", p.validate() == [])
check("اسم فارغ مرفوض", core.Project.from_dict(
    {"name": "", "clips": [{"path": "a.mp4"}]}).validate() != [])
check("بلا مقاطع مرفوض", core.Project.from_dict(
    {"name": "x", "clips": []}).validate() != [])
check("نهاية قبل بداية مرفوضة", core.Project.from_dict(
    {"name": "x", "clips": [{"path": "a.mp4", "start": 5, "end": 5}]}).validate() != [])
check("ستايل مجهول مرفوض", core.Project.from_dict(
    {"name": "x", "clips": [{"path": "a.mp4"}], "style": "neon"}).validate() != [])
try:
    core.Project.from_dict({"name": "x", "clips": [], "bogus": 1})
    check("حقل مجهول مرفوض", False)
except ValueError:
    check("حقل مجهول مرفوض", True)

check("كل مرحلة لها مسؤول موجود",
      all(s.owner in core.ROLES for s in core.PIPELINE))
check("proof قبل التصدير",
      [s.key for s in core.PIPELINE].index("proof")
      < [s.key for s in core.PIPELINE].index("export"))
check("بوابة لا نشر دون إذن",
      any("لا نشر" in s.gate for s in core.PIPELINE))
check("مكتب إيجنتس 11 دورًا", len(core.AGENT_OFFICE) == 11)
check("الإيجنت المحرر موجود", "lead_editor" in core.ROLES)

print(f"\n{passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
