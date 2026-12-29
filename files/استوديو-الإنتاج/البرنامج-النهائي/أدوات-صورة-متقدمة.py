#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
أدوات صورة متقدمة — Story Nox (وحدة مستقلة للدمج من المنسّق).

ثلاث قدرات محلية مجانية فقط (ffmpeg / Pillow / numpy عند الحاجة للقياس):

1) Clone Tool: نسخ احتياطي متحقق من ملف أو مجلد ببصمة SHA-256،
   رفض صريح للاستبدال، وظهور ذري للوجهة (لا تُرى نصف منسوخة).
2) Stabilization: تثبيت اهتزاز فيديو عبر ffmpeg vidstab (مرحلتان)
   إن توفّر، وإلا deshake، مع قياس اهتزاز قبل/بعد ورفض صريح
   عند غياب المرشح المطلوب.
3) Lens Correction: تصحيح تشوّه عدسة عبر ffmpeg lenscorrection
   بمعاملات معلنة (k1/k2/cx/cy) على صورة أو فيديو، مع قياس
   اختلاف البكسل قبل/بعد.

عقد كل دالة عامة: ترجع dict منظّمًا فيه دائمًا «ok» (bool) و«سبب»
(نص عربي يشرح النجاح أو الرفض). لا حذف آلي لملفات المستخدم ولا نشر:
الملف الوحيد الذي يُزال هو ملف/مجلد مؤقت أنشأته الوحدة نفسها
(ببادئة .tmp-أدوات-صورة-) بعد نجاح النقل الذري أو فشل العملية،
والوجهة الموجودة مسبقًا لا تُمسّ أبدًا.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

__all__ = [
    "بصمة_sha256",
    "نسخ_احتياطي_متحقق",
    "مرشحات_ffmpeg",
    "قياس_اهتزاز",
    "تثبيت_اهتزاز",
    "قياس_اختلاف_بكسل",
    "تصحيح_عدسة",
    # أسماء إنجليزية بديلة لنفس الدوال (للدمج)
    "sha256_fingerprint",
    "clone_backup",
    "ffmpeg_filters",
    "measure_shakiness",
    "stabilize_video",
    "measure_pixel_diff",
    "lens_correction",
]

_بادئة_مؤقت = ".tmp-أدوات-صورة-"
_امتدادات_فيديو = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
_امتدادات_صورة = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def _نتيجة(ok: bool, سبب: str, **حقول) -> dict:
    return {"ok": bool(ok), "سبب": سبب, **حقول}


# ---------------------------------------------------------------- بصمة ونسخ

def _hash_ملف(مسار: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    حجم = 0
    with open(مسار, "rb") as f:
        for قطعة in iter(lambda: f.read(1024 * 1024), b""):
            h.update(قطعة)
            حجم += len(قطعة)
    return h.hexdigest(), حجم


def بصمة_sha256(مسار) -> dict:
    """بصمة SHA-256 لملف واحد. ترجع {ok, سبب, مسار, sha256, بايتات}."""
    p = Path(مسار)
    if p.is_symlink() or not p.is_file():
        return _نتيجة(False, f"ليس ملفًا عاديًا موجودًا: {p}", مسار=str(p))
    try:
        بصمة, حجم = _hash_ملف(p)
    except OSError as e:
        return _نتيجة(False, f"تعذّرت قراءة الملف {p}: {e}", مسار=str(p))
    return _نتيجة(True, "حُسبت البصمة", مسار=str(p), sha256=بصمة, بايتات=حجم)


def _نقل_دون_استبدال(مصدر: Path, وجهة: Path) -> None:
    """إظهار ذري دون استبدال: ملف عبر link، ومجلد عبر renameat2(NOREPLACE)."""
    if وجهة.exists() or وجهة.is_symlink():
        raise FileExistsError(f"الوجهة موجودة: {وجهة}")
    if مصدر.is_dir():
        try:
            libc = ctypes.CDLL(None, use_errno=True)
            renameat2 = libc.renameat2
            renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p,
                                  ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
            renameat2.restype = ctypes.c_int
            rc = renameat2(-100, os.fsencode(مصدر), -100, os.fsencode(وجهة), 1)
            if rc == 0:
                return
            errno = ctypes.get_errno()
            if errno == 17:  # EEXIST
                raise FileExistsError(f"الوجهة موجودة: {وجهة}")
            # ENOSYS/EINVAL وغيرها: سقوط للفحص + rename أدناه
        except (AttributeError, OSError) as e:
            if isinstance(e, FileExistsError):
                raise
        if وجهة.exists() or وجهة.is_symlink():
            raise FileExistsError(f"الوجهة موجودة: {وجهة}")
        os.rename(مصدر, وجهة)
    else:
        os.link(مصدر, وجهة)  # يفشل بـ FileExistsError إن وُجدت الوجهة
        os.unlink(مصدر)      # إزالة الاسم المؤقت الذي أنشأناه فقط


def _نسخ_ملف_متحقق(مصدر: Path, مؤقت: Path) -> tuple[str, int]:
    """نسخ بثّي إلى المؤقت مع بصمة أثناء النسخ، ثم تحقق ثلاثي."""
    قبل, حجم_قبل = _hash_ملف(مصدر)
    h = hashlib.sha256()
    حجم = 0
    with open(مصدر, "rb") as دخل, open(مؤقت, "xb") as خرج:
        for قطعة in iter(lambda: دخل.read(1024 * 1024), b""):
            خرج.write(قطعة)
            h.update(قطعة)
            حجم += len(قطعة)
        خرج.flush()
        os.fsync(خرج.fileno())
    shutil.copystat(مصدر, مؤقت)
    بعد, حجم_بعد = _hash_ملف(مصدر)
    بصمة_المؤقت, حجم_المؤقت = _hash_ملف(مؤقت)
    if not (قبل == بعد == h.hexdigest() == بصمة_المؤقت
            and حجم_قبل == حجم_بعد == حجم == حجم_المؤقت):
        raise IOError("تغيّر المصدر أثناء النسخ أو اختلفت البصمات؛ أُلغي النسخ")
    return قبل, حجم


def نسخ_احتياطي_متحقق(مصدر, وجهة) -> dict:
    """
    Clone Tool: نسخ احتياطي متحقق لملف أو مجلد.

    - رفض الاستبدال: إن وُجدت الوجهة (ملف/مجلد/رابط) يُرفض دون مساس بها.
    - نسخ ذري: يُبنى النسخ في مؤقت مجاور ثم يظهر دفعة واحدة.
    - تحقق SHA-256 للمصدر قبل/أثناء/بعد وللنسخة قبل الإظهار وبعده.
    - الروابط الرمزية داخل المجلد مرفوضة صراحة (منع هروب خارج الشجرة).
    ترجع {ok, سبب, نوع, مصدر, وجهة, sha256|بيان, عدد_ملفات, بايتات, تحقق}.
    """
    src, dst = Path(مصدر), Path(وجهة)
    if src.is_symlink() or not src.exists():
        return _نتيجة(False, f"المصدر غير موجود أو رابط رمزي: {src}",
                      مصدر=str(src), وجهة=str(dst))
    if dst.exists() or dst.is_symlink():
        return _نتيجة(False, f"رفض الاستبدال: الوجهة موجودة مسبقًا: {dst}",
                      مصدر=str(src), وجهة=str(dst))
    try:
        src_حقيقي, dst_مطلق = src.resolve(), dst.absolute()
        if src_حقيقي == dst_مطلق or (src.is_dir() and src_حقيقي in dst_مطلق.parents):
            return _نتيجة(False, "رفض: الوجهة هي المصدر نفسه أو داخله",
                          مصدر=str(src), وجهة=str(dst))
        dst.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return _نتيجة(False, f"تعذّر تجهيز مجلد الوجهة: {e}",
                      مصدر=str(src), وجهة=str(dst))

    مؤقت = dst.parent / f"{_بادئة_مؤقت}{uuid.uuid4().hex}"
    try:
        if src.is_file():
            بصمة, حجم = _نسخ_ملف_متحقق(src, مؤقت)
            _نقل_دون_استبدال(مؤقت, dst)
            بصمة_نهائية, _ = _hash_ملف(dst)
            if بصمة_نهائية != بصمة:
                return _نتيجة(False, "اختلفت بصمة الوجهة بعد الإظهار الذري",
                              مصدر=str(src), وجهة=str(dst), sha256=بصمة)
            return _نتيجة(True, "نُسخ الملف وتحقّقت بصمته SHA-256",
                          نوع="ملف", مصدر=str(src), وجهة=str(dst),
                          sha256=بصمة, عدد_ملفات=1, بايتات=حجم, تحقق=True)

        if src.is_dir():
            بيان: list[dict] = []
            مؤقت.mkdir()
            for جذر, مجلدات, ملفات in os.walk(src):
                مجلدات.sort()
                نسبي = Path(جذر).relative_to(src)
                for اسم in مجلدات:
                    if (Path(جذر) / اسم).is_symlink():
                        raise IOError(f"رابط رمزي مرفوض داخل المصدر: {نسبي / اسم}")
                    (مؤقت / نسبي / اسم).mkdir(exist_ok=True)
                for اسم in sorted(ملفات):
                    أصل = Path(جذر) / اسم
                    if أصل.is_symlink() or not أصل.is_file():
                        raise IOError(f"ملف غير عادي مرفوض داخل المصدر: {نسبي / اسم}")
                    هدف_مؤقت = مؤقت / نسبي / اسم
                    بصمة, حجم = _نسخ_ملف_متحقق(أصل, هدف_مؤقت)
                    بيان.append({"مسار_نسبي": str(نسبي / اسم),
                                 "sha256": بصمة, "بايتات": حجم})
            for جذر, مجلدات, _ in os.walk(src, topdown=False):
                نسبي = Path(جذر).relative_to(src)
                shutil.copystat(Path(جذر), مؤقت / نسبي)
            # تحقق كامل من الشجرة المؤقتة قبل الإظهار
            for بند in بيان:
                بصمة, حجم = _hash_ملف(مؤقت / بند["مسار_نسبي"])
                if بصمة != بند["sha256"] or حجم != بند["بايتات"]:
                    raise IOError(f"فشل تحقق النسخة المؤقتة: {بند['مسار_نسبي']}")
            _نقل_دون_استبدال(مؤقت, dst)
            for بند in بيان:  # وتحقق أخير من الوجهة نفسها
                بصمة, _ = _hash_ملف(dst / بند["مسار_نسبي"])
                if بصمة != بند["sha256"]:
                    return _نتيجة(False, f"اختلفت بصمة الوجهة: {بند['مسار_نسبي']}",
                                  مصدر=str(src), وجهة=str(dst), بيان=بيان)
            return _نتيجة(True, "نُسخ المجلد وتحقّقت بصمات كل ملفاته SHA-256",
                          نوع="مجلد", مصدر=str(src), وجهة=str(dst), بيان=بيان,
                          عدد_ملفات=len(بيان),
                          بايتات=sum(b["بايتات"] for b in بيان), تحقق=True)

        return _نتيجة(False, f"المصدر ليس ملفًا ولا مجلدًا عاديًا: {src}",
                      مصدر=str(src), وجهة=str(dst))
    except FileExistsError as e:
        return _نتيجة(False, f"رفض الاستبدال: {e}", مصدر=str(src), وجهة=str(dst))
    except (OSError, IOError) as e:
        return _نتيجة(False, f"فشل النسخ المتحقق: {e}",
                      مصدر=str(src), وجهة=str(dst))
    finally:
        # إزالة مؤقتنا نحن فقط إن بقي (بعد نجاح النقل لا يبقى منه شيء)
        try:
            if مؤقت.is_dir() and not مؤقت.is_symlink():
                shutil.rmtree(مؤقت)
            elif مؤقت.exists() or مؤقت.is_symlink():
                مؤقت.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------- ffmpeg عام

def _كشف_المرشحات() -> dict:
    """{اسم_مرشح: bool} من ffmpeg -filters؛ قابل للاستبدال في الاختبارات."""
    ffmpeg = shutil.which("ffmpeg")
    أسماء = ("vidstabdetect", "vidstabtransform", "deshake", "lenscorrection")
    if not ffmpeg:
        return {n: False for n in أسماء}
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-filters"],
                           capture_output=True, text=True, timeout=30)
        نص = r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return {n: False for n in أسماء}
    موجودة = {سطر.split()[1] for سطر in نص.splitlines()
               if len(سطر.split()) >= 2 and "->" in سطر.split()[0] + سطر}
    return {n: n in موجودة for n in أسماء}


def مرشحات_ffmpeg() -> dict:
    """توفر ffmpeg ومرشحات هذه الوحدة. {ok, سبب, ffmpeg, مرشحات}."""
    ffmpeg = shutil.which("ffmpeg")
    مرشحات = _كشف_المرشحات()
    if not ffmpeg:
        return _نتيجة(False, "ffmpeg غير موجود في PATH",
                      ffmpeg=None, مرشحات=مرشحات)
    return _نتيجة(True, "ffmpeg موجود وكُشفت مرشحاته",
                  ffmpeg=ffmpeg, مرشحات=مرشحات)


def _تشغيل_ffmpeg(وسائط: list[str], مهلة: int, cwd=None) -> tuple[bool, str]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False, "ffmpeg غير موجود في PATH"
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", *وسائط],
                           capture_output=True, text=True, timeout=مهلة, cwd=cwd)
    except subprocess.TimeoutExpired:
        return False, f"تجاوز ffmpeg المهلة ({مهلة} ثانية)"
    except OSError as e:
        return False, f"تعذّر تشغيل ffmpeg: {e}"
    if r.returncode != 0:
        ذيل = "\n".join((r.stderr or "").strip().splitlines()[-5:])
        return False, f"فشل ffmpeg (رمز {r.returncode}): {ذيل}"
    return True, ""


def _إطارات_رمادية(مسار: Path, عرض_أقصى: int = 320, مهلة: int = 120):
    """فكّ الفيديو/الصورة إلى مصفوفات رمادية (numpy) بعرض محدود. None عند الفشل."""
    import numpy as np
    # أبعاد أول إطار عبر ffprobe إن وُجد، وإلا تخمين من فكّ خام بمقاس ثابت
    ffprobe = shutil.which("ffprobe")
    عرض = ارتفاع = None
    if ffprobe:
        try:
            r = subprocess.run(
                [ffprobe, "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-of", "csv=p=0",
                 str(مسار)], capture_output=True, text=True, timeout=30)
            أجزاء = r.stdout.strip().split(",")
            عرض, ارتفاع = int(أجزاء[0]), int(أجزاء[1])
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            عرض = ارتفاع = None
    if not عرض or not ارتفاع:
        return None
    عرض_جديد = min(عرض_أقصى, عرض)
    ارتفاع_جديد = max(2, round(ارتفاع * عرض_جديد / عرض / 2) * 2)
    ffmpeg = shutil.which("ffmpeg")
    try:
        r = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostdin", "-i", str(مسار),
             "-vf", f"scale={عرض_جديد}:{ارتفاع_جديد},format=gray",
             "-f", "rawvideo", "-"],
            capture_output=True, timeout=مهلة)
    except (OSError, subprocess.TimeoutExpired):
        return None
    مقاس = عرض_جديد * ارتفاع_جديد
    if r.returncode != 0 or len(r.stdout) < مقاس:
        return None
    عدد = len(r.stdout) // مقاس
    return np.frombuffer(r.stdout[:عدد * مقاس], dtype=np.uint8).reshape(
        عدد, ارتفاع_جديد, عرض_جديد).astype(np.float64)


def _إزاحة_طورية(أ, ب) -> tuple[float, float]:
    """تقدير إزاحة (dx, dy) بين إطارين رماديين بالارتباط الطوري FFT."""
    import numpy as np
    h, w = أ.shape
    نافذة = np.outer(np.hanning(h), np.hanning(w))
    fa = np.fft.fft2((أ - أ.mean()) * نافذة)
    fb = np.fft.fft2((ب - ب.mean()) * نافذة)
    متقاطع = fa * np.conj(fb)
    متقاطع /= (np.abs(متقاطع) + 1e-9)
    ارتباط = np.fft.ifft2(متقاطع).real
    y, x = np.unravel_index(np.argmax(ارتباط), ارتباط.shape)
    if x > w // 2:
        x -= w
    if y > h // 2:
        y -= h
    return float(x), float(y)


def قياس_اهتزاز(مسار, مهلة_ثوان: int = 120) -> dict:
    """
    قياس اهتزاز فيديو: إزاحة مقدّرة بين الإطارات المتتالية (ارتباط طوري
    على قصّ مركزي 60% لتجاهل حواف التثبيت). الأقل = أثبت.
    {ok, سبب, إطارات, متوسط_إزاحة_بكسل, انحراف_إزاحة_بكسل, أقصى_إزاحة_بكسل}
    """
    p = Path(مسار)
    if p.is_symlink() or not p.is_file():
        return _نتيجة(False, f"الملف غير موجود: {p}", مسار=str(p))
    إطارات = _إطارات_رمادية(p, مهلة=مهلة_ثوان)
    if إطارات is None or len(إطارات) < 2:
        return _نتيجة(False, "تعذّر فكّ إطارين على الأقل من الفيديو للقياس",
                      مسار=str(p))
    _, h, w = إطارات.shape
    قص = إطارات[:, h // 5: h - h // 5, w // 5: w - w // 5]
    مقادير = []
    for i in range(len(قص) - 1):
        dx, dy = _إزاحة_طورية(قص[i], قص[i + 1])
        مقادير.append((dx * dx + dy * dy) ** 0.5)
    import numpy as np
    م = np.array(مقادير)
    return _نتيجة(True, "قيس الاهتزاز بالإزاحة بين الإطارات المتتالية",
                  مسار=str(p), إطارات=int(len(إطارات)),
                  متوسط_إزاحة_بكسل=round(float(م.mean()), 4),
                  انحراف_إزاحة_بكسل=round(float(م.std()), 4),
                  أقصى_إزاحة_بكسل=round(float(م.max()), 4))


def _تحضير_مخرج(مدخل: Path, مخرج: Path) -> str | None:
    """فحوص مشتركة للمخرج؛ ترجع سبب رفض أو None إن كان سليمًا."""
    if مدخل.is_symlink() or not مدخل.is_file():
        return f"المدخل غير موجود أو رابط رمزي: {مدخل}"
    if مخرج.exists() or مخرج.is_symlink():
        return f"رفض الاستبدال: المخرج موجود مسبقًا: {مخرج}"
    if مدخل.resolve() == مخرج.absolute():
        return "رفض: المخرج هو المدخل نفسه"
    return None


def _مؤقت_بجوار(مخرج: Path) -> Path:
    return مخرج.parent / f"{_بادئة_مؤقت}{uuid.uuid4().hex}{مخرج.suffix}"


def _إزالة_مؤقت(مؤقت: Path) -> None:
    try:
        if مؤقت.exists() or مؤقت.is_symlink():
            مؤقت.unlink()
    except OSError:
        pass


# ---------------------------------------------------------------- تثبيت اهتزاز

def تثبيت_اهتزاز(مدخل, مخرج, طريقة: str = "تلقائي", اهتزازية: int = 8,
                 دقة: int = 15, تنعيم: int = 15, مهلة_ثوان: int = 300) -> dict:
    """
    Stabilization: تثبيت اهتزاز فيديو.

    طريقة: «تلقائي» (vidstab إن توفّر وإلا deshake) أو «vidstab» أو «deshake».
    غياب المرشح المطلوب = رفض صريح بلا أي مخرج. المخرج يظهر ذريًا
    ورفض الاستبدال قائم. يُقاس الاهتزاز قبل/بعد ويُعلن التحسّن حتى
    لو كان سالبًا (نجاح التنفيذ شيء وجودة النتيجة شيء آخر يُقاس).
    {ok, سبب, طريقة_مستخدمة, مرشحات, قياس_قبل, قياس_بعد, تحسن_نسبة, مخرج}
    """
    src, dst = Path(مدخل), Path(مخرج)
    if طريقة not in ("تلقائي", "vidstab", "deshake"):
        return _نتيجة(False, f"طريقة غير معروفة: {طريقة!r} "
                             "(المسموح: تلقائي/vidstab/deshake)")
    if not (1 <= اهتزازية <= 10 and 1 <= دقة <= 15 and تنعيم >= 0):
        return _نتيجة(False, "معاملات خارج المدى: اهتزازية 1-10، دقة 1-15، تنعيم ≥0")
    سبب_رفض = _تحضير_مخرج(src, dst)
    if سبب_رفض:
        return _نتيجة(False, سبب_رفض, مدخل=str(src), مخرج=str(dst))
    if dst.suffix.lower() not in _امتدادات_فيديو:
        return _نتيجة(False, f"امتداد مخرج فيديو غير مدعوم: {dst.suffix}",
                      مدخل=str(src), مخرج=str(dst))

    مرشحات = _كشف_المرشحات()
    vidstab_متاح = مرشحات.get("vidstabdetect") and مرشحات.get("vidstabtransform")
    if طريقة == "vidstab" and not vidstab_متاح:
        return _نتيجة(False, "رفض صريح: مرشحا vidstabdetect/vidstabtransform "
                             "غير متاحين في ffmpeg هذا", مرشحات=مرشحات,
                      مدخل=str(src), مخرج=str(dst))
    if طريقة == "deshake" and not مرشحات.get("deshake"):
        return _نتيجة(False, "رفض صريح: مرشح deshake غير متاح في ffmpeg هذا",
                      مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))
    مستخدمة = ("vidstab" if vidstab_متاح else "deshake") if طريقة == "تلقائي" else طريقة
    if مستخدمة == "deshake" and not مرشحات.get("deshake"):
        return _نتيجة(False, "رفض صريح: لا vidstab ولا deshake متاحان في ffmpeg هذا",
                      مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))

    قبل = قياس_اهتزاز(src, مهلة_ثوان=مهلة_ثوان)
    if not قبل["ok"]:
        return _نتيجة(False, f"تعذّر قياس الاهتزاز قبل التثبيت: {قبل['سبب']}",
                      مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))

    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return _نتيجة(False, f"تعذّر تجهيز مجلد المخرج: {e}",
                      مدخل=str(src), مخرج=str(dst))
    مؤقت = _مؤقت_بجوار(dst)
    ترميز = ["-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
             "-c:a", "copy"]
    try:
        if مستخدمة == "vidstab":
            with tempfile.TemporaryDirectory(prefix="vidstab-") as مجلد:
                نجح, خطأ = _تشغيل_ffmpeg(
                    ["-i", str(src.resolve()),
                     "-vf", f"vidstabdetect=shakiness={اهتزازية}:accuracy={دقة}"
                            ":result=transforms.trf",
                     "-f", "null", "-"], مهلة_ثوان, cwd=مجلد)
                if not نجح:
                    return _نتيجة(False, f"فشلت مرحلة vidstabdetect: {خطأ}",
                                  مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))
                نجح, خطأ = _تشغيل_ffmpeg(
                    ["-i", str(src.resolve()),
                     "-vf", f"vidstabtransform=input=transforms.trf"
                            f":smoothing={تنعيم}:optzoom=1",
                     *ترميز, str(مؤقت)], مهلة_ثوان, cwd=مجلد)
        else:
            نجح, خطأ = _تشغيل_ffmpeg(
                ["-i", str(src), "-vf", "deshake=rx=32:ry=32:edge=mirror",
                 *ترميز, str(مؤقت)], مهلة_ثوان)
        if not نجح:
            return _نتيجة(False, f"فشل التثبيت بـ{مستخدمة}: {خطأ}",
                          مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))
        بعد = قياس_اهتزاز(مؤقت, مهلة_ثوان=مهلة_ثوان)
        if not بعد["ok"]:
            return _نتيجة(False, f"المخرج المؤقت غير قابل للقياس: {بعد['سبب']}",
                          مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))
        _نقل_دون_استبدال(مؤقت, dst)
    except FileExistsError as e:
        return _نتيجة(False, f"رفض الاستبدال: {e}", مدخل=str(src), مخرج=str(dst))
    except OSError as e:
        return _نتيجة(False, f"فشل التثبيت: {e}", مدخل=str(src), مخرج=str(dst))
    finally:
        _إزالة_مؤقت(مؤقت)

    قبل_قيمة = قبل["متوسط_إزاحة_بكسل"]
    بعد_قيمة = بعد["متوسط_إزاحة_بكسل"]
    تحسن = round((قبل_قيمة - بعد_قيمة) / قبل_قيمة * 100, 2) if قبل_قيمة > 0 else 0.0
    بعد = {**بعد, "مسار": str(dst)}
    return _نتيجة(True, f"ثُبّت الاهتزاز بـ{مستخدمة} وقيس قبل/بعد",
                  طريقة_مستخدمة=مستخدمة, مرشحات=مرشحات,
                  معاملات={"اهتزازية": اهتزازية, "دقة": دقة, "تنعيم": تنعيم},
                  قياس_قبل=قبل, قياس_بعد=بعد, تحسن_نسبة=تحسن,
                  مدخل=str(src), مخرج=str(dst))


# ---------------------------------------------------------------- تصحيح عدسة

def _إطار_rgb(مسار: Path, مهلة: int = 120):
    """أول إطار RGB بمقاسه الأصلي كمصفوفة numpy، أو None."""
    import numpy as np
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        r = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0",
             str(مسار)], capture_output=True, text=True, timeout=30)
        عرض, ارتفاع = (int(x) for x in r.stdout.strip().split(",")[:2])
        r = subprocess.run(
            [shutil.which("ffmpeg"), "-hide_banner", "-nostdin",
             "-i", str(مسار), "-frames:v", "1", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=مهلة)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    مقاس = عرض * ارتفاع * 3
    if r.returncode != 0 or len(r.stdout) < مقاس:
        return None
    return np.frombuffer(r.stdout[:مقاس], dtype=np.uint8).reshape(
        ارتفاع, عرض, 3).astype(np.float64)


def قياس_اختلاف_بكسل(أ, ب, مهلة_ثوان: int = 120) -> dict:
    """
    اختلاف بكسل أول إطار بين صورتين/فيديوين بنفس المقاس.
    {ok, سبب, مقاس, متوسط_فرق_مطلق, جذر_متوسط_مربع_الفرق,
     أقصى_فرق, نسبة_بكسل_متغير}
    """
    pa, pb = Path(أ), Path(ب)
    for p in (pa, pb):
        if p.is_symlink() or not p.is_file():
            return _نتيجة(False, f"الملف غير موجود: {p}")
    إطار_أ, إطار_ب = _إطار_rgb(pa, مهلة_ثوان), _إطار_rgb(pb, مهلة_ثوان)
    if إطار_أ is None or إطار_ب is None:
        return _نتيجة(False, "تعذّر فكّ أول إطار من أحد الملفين")
    if إطار_أ.shape != إطار_ب.shape:
        return _نتيجة(False, f"مقاسان مختلفان: {إطار_أ.shape} مقابل {إطار_ب.shape}")
    import numpy as np
    فرق = np.abs(إطار_أ - إطار_ب)
    متغير = (فرق.max(axis=2) > 8).mean() * 100
    h, w, _ = إطار_أ.shape
    return _نتيجة(True, "قيس اختلاف البكسل على أول إطار",
                  مقاس={"عرض": int(w), "ارتفاع": int(h)},
                  متوسط_فرق_مطلق=round(float(فرق.mean()), 4),
                  جذر_متوسط_مربع_الفرق=round(float(np.sqrt((فرق ** 2).mean())), 4),
                  أقصى_فرق=int(فرق.max()),
                  نسبة_بكسل_متغير=round(float(متغير), 4))


def تصحيح_عدسة(مدخل, مخرج, k1: float, k2: float = 0.0,
               cx: float = 0.5, cy: float = 0.5,
               استيفاء: str = "bilinear", مهلة_ثوان: int = 300) -> dict:
    """
    Lens Correction: تصحيح تشوّه عدسة عبر ffmpeg lenscorrection.

    معاملات معلنة: k1/k2 في [-1, 1] (أحدهما غير صفري على الأقل)،
    cx/cy مركز نسبي في [0, 1]، استيفاء «nearest» أو «bilinear».
    يعمل على صورة أو فيديو بحسب امتداد المدخل، رفض استبدال،
    إظهار ذري، وقياس اختلاف بكسل قبل/بعد.
    {ok, سبب, معاملات, مرشحات, اختلاف_بكسل, مدخل, مخرج}
    """
    src, dst = Path(مدخل), Path(مخرج)
    معاملات = {"k1": k1, "k2": k2, "cx": cx, "cy": cy, "استيفاء": استيفاء}
    if not (-1 <= k1 <= 1 and -1 <= k2 <= 1):
        return _نتيجة(False, "رفض: k1/k2 خارج المدى [-1, 1]", معاملات=معاملات)
    if k1 == 0 and k2 == 0:
        return _نتيجة(False, "رفض: k1=k2=0 معاملات صفرية لا تصحّح شيئًا",
                      معاملات=معاملات)
    if not (0 <= cx <= 1 and 0 <= cy <= 1):
        return _نتيجة(False, "رفض: cx/cy خارج المدى [0, 1]", معاملات=معاملات)
    if استيفاء not in ("nearest", "bilinear"):
        return _نتيجة(False, f"رفض: استيفاء غير معروف: {استيفاء!r}",
                      معاملات=معاملات)
    سبب_رفض = _تحضير_مخرج(src, dst)
    if سبب_رفض:
        return _نتيجة(False, سبب_رفض, معاملات=معاملات,
                      مدخل=str(src), مخرج=str(dst))
    نوع = ("صورة" if src.suffix.lower() in _امتدادات_صورة
           else "فيديو" if src.suffix.lower() in _امتدادات_فيديو else None)
    if نوع is None:
        return _نتيجة(False, f"امتداد مدخل غير مدعوم: {src.suffix}",
                      معاملات=معاملات, مدخل=str(src), مخرج=str(dst))
    مرشحات = _كشف_المرشحات()
    if not مرشحات.get("lenscorrection"):
        return _نتيجة(False, "رفض صريح: مرشح lenscorrection غير متاح "
                             "في ffmpeg هذا", معاملات=معاملات,
                      مرشحات=مرشحات, مدخل=str(src), مخرج=str(dst))
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return _نتيجة(False, f"تعذّر تجهيز مجلد المخرج: {e}",
                      معاملات=معاملات, مدخل=str(src), مخرج=str(dst))

    مرشح = (f"lenscorrection=cx={cx}:cy={cy}:k1={k1}:k2={k2}"
             f":i={'bilinear' if استيفاء == 'bilinear' else 'nearest'}")
    مؤقت = _مؤقت_بجوار(dst)
    try:
        if نوع == "صورة":
            وسائط = ["-i", str(src), "-vf", مرشح, "-frames:v", "1", str(مؤقت)]
        else:
            وسائط = ["-i", str(src), "-vf", مرشح, "-map", "0:v:0",
                      "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast",
                      "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
                      str(مؤقت)]
        نجح, خطأ = _تشغيل_ffmpeg(وسائط, مهلة_ثوان)
        if not نجح:
            return _نتيجة(False, f"فشل lenscorrection: {خطأ}",
                          معاملات=معاملات, مرشحات=مرشحات,
                          مدخل=str(src), مخرج=str(dst))
        اختلاف = قياس_اختلاف_بكسل(src, مؤقت, مهلة_ثوان=مهلة_ثوان)
        if not اختلاف["ok"]:
            return _نتيجة(False, f"تعذّر قياس اختلاف البكسل: {اختلاف['سبب']}",
                          معاملات=معاملات, مرشحات=مرشحات,
                          مدخل=str(src), مخرج=str(dst))
        _نقل_دون_استبدال(مؤقت, dst)
    except FileExistsError as e:
        return _نتيجة(False, f"رفض الاستبدال: {e}", معاملات=معاملات,
                      مدخل=str(src), مخرج=str(dst))
    except OSError as e:
        return _نتيجة(False, f"فشل تصحيح العدسة: {e}", معاملات=معاملات,
                      مدخل=str(src), مخرج=str(dst))
    finally:
        _إزالة_مؤقت(مؤقت)
    return _نتيجة(True, f"صُحّح تشوّه العدسة على {نوع} بمعاملات معلنة "
                        "وقيس اختلاف البكسل",
                  نوع=نوع, معاملات=معاملات, مرشحات=مرشحات,
                  اختلاف_بكسل=اختلاف, مدخل=str(src), مخرج=str(dst))


# أسماء إنجليزية بديلة (نفس الدوال، للدمج)
sha256_fingerprint = بصمة_sha256
clone_backup = نسخ_احتياطي_متحقق
ffmpeg_filters = مرشحات_ffmpeg
measure_shakiness = قياس_اهتزاز
stabilize_video = تثبيت_اهتزاز
measure_pixel_diff = قياس_اختلاف_بكسل
lens_correction = تصحيح_عدسة
