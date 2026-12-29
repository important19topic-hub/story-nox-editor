#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تصنيف-داكن-حي.py — مجموعة مركّبة موسومة قبل/بعد + سياسة اقتراح."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "dark_alive", os.path.join(HERE, "تصنيف-داكن-حي.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["dark_alive"] = m
spec.loader.exec_module(m)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


# --- وحدات مباشرة ---
rng = np.random.default_rng(7)
black = np.full((48, 128, 72, 3), 4, np.uint8)
cls = m.classify_frames(black, 12)
check("سواد ثابت تمامًا", cls["verdict"] == "سواد-ثابت-تمامًا", cls["verdict"])
prop = m.propose_from_classification(cls)
check("اقتراح بانتظار اعتماد فقط",
      prop["proposal"] is not None and prop["status"] == "بانتظار-اعتماد"
      and prop["auto_delete"] is False and prop["auto_apply"] is False)

short = m.classify_frames(black[:7], 12)          # 0.58ث درامي
prop = m.propose_from_classification(short)
check("سواد درامي قصير لا يُقترح قصّه", prop["proposal"] is None, prop["note"])

breath = np.clip(8 + 1.2 * np.sin(2 * np.pi * np.arange(48) / 48)[:, None, None, None]
                 + np.linspace(0, 3, 128)[None, :, None, None], 0, 255).astype(np.uint8)
breath = np.repeat(breath, 72, axis=2).repeat(3, axis=3)
cls = m.classify_frames(breath, 12)
check("تنفس خفيف على سواد حي", "حي" in cls["verdict"]
      and m.propose_from_classification(cls)["proposal"] is None,
      f"{cls['verdict']} score={cls['alive_score']}")

sensor = np.clip(9 + rng.normal(0, 1.8, (48, 128, 72, 3)), 0, 255).astype(np.uint8)
cls = m.classify_frames(sensor, 12)
check("ضجيج حساس حي", cls["verdict"] == "داكن-حي-ضجيج-حساس", cls["verdict"])

yy, xx = np.mgrid[0:128, 0:72]
grad = 18 + 22 * yy / 128
colored = np.stack([grad * 0.55, grad * 0.8, grad * 1.5], axis=-1)
colored = np.repeat(np.clip(colored, 0, 255).astype(np.uint8)[None], 48, axis=0)
cls = m.classify_frames(colored, 12)
check("مجمّد ملون يُقترح", cls["verdict"] == "مجمّد-ملون"
      and m.propose_from_classification(cls)["proposal"] is not None, cls["verdict"])

grain = np.clip(colored.astype(np.float32)
                + rng.normal(0, 2.4, (48, 128, 72, 1)), 0, 255).astype(np.uint8)
cls = m.classify_frames(grain, 12)
check("grain أحادي لا يمرّر مجمّدًا", cls["verdict"] in m.FROZEN_VERDICTS,
      f"{cls['verdict']} score={cls['alive_score']}")

colored_grain = np.clip(colored.astype(np.float32)
                        + rng.normal(0, 2.2, (48, 128, 72, 3)), 0, 255).astype(np.uint8)
cls = m.classify_frames(colored_grain, 12)
check("grain ملون فوق بنية: مراجعة لا اقتراح",
      cls["verdict"] == "غير-مؤكد-يحتاج-مراجعة"
      and m.propose_from_classification(cls)["proposal"] is None, cls["verdict"])

bright = np.full((48, 128, 72, 3), 150, np.uint8)
check("ليس داكنًا", m.classify_frames(bright, 12)["verdict"] == "ليس-داكنًا")

# --- مجموعة موسومة: قبل (القائم) وبعد، ثلاث مجموعات ---
tot_before = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
tot_after = dict(tot_before)
for split in ("dev", "heldout", "generalization"):
    r = m.evaluate(split)
    for k in tot_before:
        tot_before[k] += r["before"][k]
        tot_after[k] += r["after"][k]
    check(f"{split}: FP بعد = 0", r["after"]["FP"] == 0,
          f"before={r['before']} after={r['after']} review={r['after_review']}")
    check(f"{split}: TP بعد > قبل وFN بعد < قبل",
          r["after"]["TP"] > r["before"]["TP"] and r["after"]["FN"] < r["before"]["FN"])
    fn_rows = [x for x in r["rows"] if not x["after_actionable"]
               and x["label"] == "مجمّد" and not x["dramatic_short"]]
    check(f"{split}: كل FN مراجعة معلنة لا صامتة",
          all(x["after_verdict"] == "غير-مؤكد-يحتاج-مراجعة" for x in fn_rows),
          str([x["id"] for x in fn_rows]))
    check(f"{split}: درامي قصير محمي",
          r["dramatic_protected"] == 1)
check("المجموع FP 16->0 تقريبًا (قبل>0 وبعد=0)",
      tot_before["FP"] > 0 and tot_after["FP"] == 0,
      f"before={tot_before} after={tot_after}")

# --- فيديو مرمّز فعليًا عبر classify_video/propose_dark_fixes ---
with tempfile.TemporaryDirectory() as td:
    for name, frames, expect_frozen in (
            ("breath", breath, False), ("black", black, True)):
        raw = os.path.join(td, name + ".raw")
        frames.tofile(raw)
        mp4 = os.path.join(td, name + ".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-s", "72x128", "-r", "12",
                        "-i", raw, "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", mp4], check=True)
        doc = m.propose_dark_fixes(mp4)
        got = doc["period"]["proposal"] is not None
        check(f"فيديو مرمّز {name}", got == expect_frozen
              and doc["auto_apply"] is False,
              doc["classification"]["verdict"])

print(json.dumps({"passed": passed, "failed": failed,
                  "before": tot_before, "after": tot_after}, ensure_ascii=False))
raise SystemExit(1 if failed else 0)
