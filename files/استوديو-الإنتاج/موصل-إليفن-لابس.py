#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
موصل-إليفن-لابس.py — GAP-2: عميل ElevenLabs حقيقي (صدى نوكس)
================================================================
REST client فعلي إلى api.elevenlabs.io (MCP الرسمي يحتاج المفتاح
نفسه؛ REST أخف من بيئتنا). قواعد صارمة:
  - المفتاح من متغير البيئة ELEVENLABS_API_KEY فقط — لا hardcode،
    لا يُكتب في ملف، لا يظهر في أي تقرير (حضوره bool فقط).
  - أي إعداد يمر على _reject_secrets من موصلات.py قبل الاستعمال.
  - توليد مدفوع: explicit_permission=True إلزامي لكل استدعاء.
  - بلا مفتاح: استثناء صريح — لا mock يُقدَّم كاتصال ناجح أبدًا.
اختبار القبول الحقيقي (نص عربي → mp3 فعلي + مدة مقاسة) يحتاج
مفتاحًا يوفره المستخدم في البيئة؛ status() يعلن وجوده من عدمه.
"""
import importlib.util
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
API_BASE = "https://api.elevenlabs.io/v1"
ENV_KEY = "ELEVENLABS_API_KEY"
# صوت افتراضي متعدد اللغات من مكتبة ElevenLabs العامة (يُستبدل بمعرّف صوت المستخدم)
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"
DEFAULT_MODEL = "eleven_multilingual_v2"


class ElevenLabsKeyMissing(RuntimeError):
    """لا مفتاح في البيئة — عائق معلن، لا نتيجة مخترعة."""


class PaidPermissionRequired(PermissionError):
    pass


def _connectors():
    spec = importlib.util.spec_from_file_location(
        "موصلات", os.path.join(HERE, "موصلات.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def status():
    return {
        "provider": "ElevenLabs REST (api.elevenlabs.io/v1)",
        "env_var": ENV_KEY,
        "api_key_present": bool(os.environ.get(ENV_KEY)),
        "paid": True,
        "explicit_permission_per_call": True,
        "blocker": (None if os.environ.get(ENV_KEY) else
                    "لا مفتاح ELEVENLABS_API_KEY في البيئة وموصل "
                    "ElevenLabs غير مربوط — يحتاج المستخدم توفير المفتاح "
                    "في البيئة أو ربط الموصل؛ لا اتصال ناجح يُدّعى بدونه"),
    }


def synthesize(text, out_path, voice_id=DEFAULT_VOICE_ID,
               model_id=DEFAULT_MODEL, explicit_permission=False,
               opener=None, config=None):
    """نص → ملف صوت حقيقي من ElevenLabs. opener قابل للحقن لاختبار وحدة فقط."""
    if not explicit_permission:
        raise PaidPermissionRequired(
            "ElevenLabs مدفوع: يلزم explicit_permission=True لهذا الاستدعاء")
    cfg = dict(config or {})
    _connectors()._reject_secrets(cfg)  # أي سر في الإعدادات يُرفض
    key = os.environ.get(ENV_KEY)
    if not key:
        raise ElevenLabsKeyMissing(status()["blocker"])
    if not text.strip():
        raise ValueError("نص فارغ")
    payload = json.dumps({
        "text": text, "model_id": model_id,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=payload, method="POST",
        headers={"xi-api-key": key, "Content-Type": "application/json",
                 "Accept": "audio/mpeg"})
    open_fn = opener or urllib.request.urlopen
    with open_fn(req, timeout=120) as resp:
        audio = resp.read()
    if len(audio) < 1000 or audio[:3] not in (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        raise RuntimeError(f"رد غير صوتي من ElevenLabs ({len(audio)} بايت)")
    with open(out_path, "wb") as f:
        f.write(audio)
    dur = None
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out_path], capture_output=True, text=True)
    try:
        dur = round(float(probe.stdout.strip()), 3)
    except ValueError:
        pass
    # تقدير مدة عربي تقريبي ~13 حرفًا/ثانية للمقارنة فقط
    est = round(len(text) / 13.0, 2)
    return {"out": out_path, "bytes": len(audio), "duration_s": dur,
            "estimated_duration_s": est, "chars": len(text),
            "voice_id": voice_id, "model_id": model_id,
            "real_api_call": opener is None,
            "status": "pending_human_approval"}


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] == "--status":
        print(json.dumps(status(), ensure_ascii=False, indent=1))
        return 0
    if argv[0] == "--synthesize" and len(argv) >= 3:
        # الإذن الصريح من سطر الأوامر نفسه: --explicit-permission
        print(json.dumps(synthesize(
            argv[1], argv[2],
            explicit_permission="--explicit-permission" in argv),
            ensure_ascii=False, indent=1))
        return 0
    print("استعمال: --status | --synthesize <نص> <خرج.mp3> --explicit-permission")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
