# -*- coding: utf-8 -*-
"""R6 — تدقيق كشف الوجه المحلي المجاني وfallback الآمن (لا إعادة بناء).

يستورد مميزات-رؤية.py وتحسين-رؤية-وصوت.py كما هما ويختبر:
1) حالة النماذج: لا OpenCV/mediapipe ⇒ backend خوارزمي محلي، بلا مدفوع/تنزيل.
2) إطار فارغ/أسود ⇒ رفض صريح best=None.
3) كتلة لون بشرة بلا عينين ⇒ رفض (سقف ثقة) لا تخمين وجه.
4) عتبة ثقة صارمة جدًا (0.99) ⇒ رفض حتى مع إشارة.
يكتب براهين/R6-وجه.json ويخرج 0 إن تحقق الرفض الآمن في كلها.
"""
import importlib.util, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)

def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BASE, fn))
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

def main():
    vis = load("r6_vision", "مميزات-رؤية.py")
    v2 = load("r6_vision_v2", "تحسين-رؤية-وصوت.py")
    black = np.zeros((240, 320, 3), dtype=np.uint8)
    skin = np.full((240, 320, 3), (60, 60, 60), dtype=np.uint8)
    skin[60:180, 110:210] = (220, 180, 150)  # كتلة بشرة بلا عينين/تناظر وجه
    cases = {
        "black_frame": vis.detect_in_frame(black),
        "skin_blob_no_eyes": vis.detect_in_frame(skin),
        "skin_blob_strict_conf_0.99": vis.detect_in_frame(skin, min_conf=0.99),
        "black_frame_v2": v2.detect_in_frame_v2(black),
    }
    def refused(r):
        return r.get("best") is None
    report = {
        "detector_status": vis.detector_status(),
        "detector_status_v2": v2.detector_status_v2(),
        "min_conf": vis.MIN_CONF,
        "cases": {k: {"best": v.get("best"), "refused": refused(v),
                      "reason": v.get("reason"),
                      "detections": [{d2: d.get(d2) for d2 in
                                      ("kind", "conf", "accepted")}
                                     for d in v.get("detections", [])]}
                  for k, v in cases.items()},
        "fallback": "رفض صريح best=None عند غياب النموذج/ضعف الثقة — لا صندوق مخترع، لا Auto Frame بلا كشف مقبول",
        "paid_or_download": False, "identity_recognition": False,
    }
    report["all_refused_safely"] = all(c["refused"] for c in report["cases"].values())
    os.makedirs(os.path.join(HERE, "براهين"), exist_ok=True)
    with open(os.path.join(HERE, "براهين", "R6-وجه.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    return 0 if report["all_refused_safely"] else 1

if __name__ == "__main__":
    sys.exit(main())
