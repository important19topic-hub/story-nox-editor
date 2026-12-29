#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مستقلة لخارطة بناء أ (0–3): بوابة المراحل + تكامل الطبقات أ/ب/ج
عبر المشغّل الموحد + حدود صريحة. لا تعدّل ملفات قائمة؛ العمل في مجلد مؤقت.
تشغيل: python3 اختبارات-مراحل-0-3.py  (خروج 0 = كلها ناجحة)"""
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "مشغّل_موحد_أ", os.path.join(HERE, "مشغّل-موحد.py"))
runner = importlib.util.module_from_spec(spec)
sys.modules["مشغّل_موحد_أ"] = runner
spec.loader.exec_module(runner)

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)[:300]))
    print(f"{'✓' if ok else '✗'} {name}" + (f" — {detail}" if detail and not ok else ""))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="خارطة-أ-") as td:
        st = runner.UnifiedStudio(workdir=td)

        # بوابة المراحل: لا مرحلة قبل DoD سابقتها (حالة معزولة مؤقتًا)
        original_state = runner.STATE_PATH
        runner.STATE_PATH = os.path.join(td, "حالة.json")
        try:
            try:
                runner.run_stage(1, st)
                check("بوابة: مرحلة1 ممنوعة قبل نجاح 0", False)
            except runner.StageGateError:
                check("بوابة: مرحلة1 ممنوعة قبل نجاح 0", True)
            try:
                runner.run_stage(4, st)
                check("بوابة: مرحلة خارج 0–3 مرفوضة", False)
            except ValueError:
                check("بوابة: مرحلة خارج 0–3 مرفوضة", True)
        finally:
            runner.STATE_PATH = original_state

        # جرد التكامل
        desc = st.describe()
        check("تكامل: النواة وخطها وأدوارها محمّلة",
              len(desc["نواة"]["مراحل_خط"]) == 11 and len(desc["نواة"]["أدوار"]) == 11)
        check("تكامل: موصلات مسجلة محلية ومدفوعة محروسة",
              {"probe", "render", "loudness", "video_generation"}
              <= set(desc["موصلات_مسجلة"]))

        # طبقة ب: مزامنة بعينة قائمة قراءةً فقط + خارطة + تدقيق
        ref = os.path.join(runner.LAYERS, "ب", "عينات", "مرجع.wav")
        late = os.path.join(runner.LAYERS, "ب", "عينات", "أخرى-متأخرة-كسب-منخفض.wav")
        if os.path.isfile(ref) and os.path.isfile(late):
            sync = st.sync_mod.sync(ref, late, fps=25.0)
            check("ب/مزامنة: إزاحة مستردة داخل فريم وثقة غير منخفضة",
                  sync["داخل_فريم_واحد"] and sync["حكم_الثقة"] != "منخفضة", sync)
        else:
            check("ب/مزامنة: عينات ب موجودة", False, (ref, late))
        roadmap = st.roadmap_mod.build()
        check("ب/خارطة: 20 ميزة صالحة البنية",
              st.roadmap_mod.validate(roadmap) == [])
        audit = st.audit_mod.audit()
        check("ب/تدقيق واجهة: 20 بندًا مدققًا من الكود", audit["العدد"] == 20,
              audit["مثبت"])

        # طبقة ج: موشن وقواعد وفريق وتحسين ذاتي (كتابة في المؤقت فقط)
        fn, name = st.motion.get_easing(use="camera_push")
        check("ج/motion: افتراضي غير خطي ويعمل", name != "linear"
              and 0 < fn(0.5) < 1, name)
        try:
            st.motion.get_easing("linear")
            check("ج/motion: linear بلا مبرر مرفوض", False)
        except ValueError:
            check("ج/motion: linear بلا مبرر مرفوض", True)
        check("ج/motion: حركة كاميرا مبررة سليمة",
              st.motion.validate_camera_move(
                  {"kind": "push_in", "motive": "تصعيد", "amplitude": 0.1,
                   "duration_s": 2.0}) == [])
        continuity = st.motion.continuity_check([
            {"name": "أ", "screen_dir": "يمين", "light_dir": "يسار",
             "palette": (20, 20, 30), "subject_x": 0.5, "style": "بارد",
             "shock_words": 1, "exit_velocity": 0.2},
            {"name": "ب", "screen_dir": "يمين", "light_dir": "يسار",
             "palette": (25, 22, 34), "subject_x": 0.55, "style": "بارد",
             "shock_words": 0, "entry_velocity": 0.25}])
        check("ج/motion: استمرارية مشهدين سليمة", continuity["ناجح"], continuity)
        consult = st.house.consult({"types": ["نشر"], "publish_permission": False},
                                   path=st.house_ledger)
        check("ج/house: نشر بلا إذن مخالفة محجوبة",
              not consult["مسموح_بالبدء"]
              and any(v["id"] == "R12" for v in consult["مخالفات"]), consult)
        update = st.house.update_after_export(
            "اختبار", lesson="درس اختبار خارطة أ", path=st.house_ledger)
        check("ج/house: تحديث بعد تصدير في سجلنا لا القائم",
              update["منجزة"] == 1 and os.path.isfile(st.house_ledger))
        mgr = st.team_mod.Manager()
        task = mgr.assign("t", "مونتاج ومراجعة proof وترخيص أصول")
        check("ج/team: دوران فأكثر ومراجع دائم",
              len(task["أدوار"]) >= 2 and "مراجعة_proof" in task["أدوار"], task)
        blocked = mgr.approve_final("t", "fail", 9)
        check("ج/team: اعتماد محجوب عند proof فاشل", not blocked["اعتماد"])
        meta = st.meta.review_task("اختبار", "ضعف اختباري",
                                   fix_applied="إصلاح اختباري",
                                   path=st.meta_log)
        check("ج/meta: مراجعة تحسين ذاتي مسجلة في سجلنا",
              meta["مراجعات_الآن"] == 1)

        # حد الرندر: مصدر مفقود يفشل قبل أي ناتج جزئي
        m = st.model
        broken = m.Project(name="مكسور", timeline=m.Timeline(
            width=320, height=180, fps=24, tracks=[
                m.Track("رئيسي", "video", 0, clips=[
                    m.Clip("x", "video", os.path.join(td, "غير-موجود.mp4"),
                           duration=1.0)])]))
        out = os.path.join(td, "يجب-ألا-يوجد.mp4")
        res = st.registry.execute("render", {"project": broken.to_dict(), "out": out})
        check("حد: رندر مصدر مفقود فشل منظم وبلا ملف ناتج",
              not res.ok and not os.path.exists(out), res.to_dict())

    # تقارير المراحل الفعلية في عينات/ ناجحة ومسجلة بالحالة
    state = runner.load_state()
    check("حالة المراحل 0–3 كلها ناجحة مسجلة",
          all(state["مراحل"].get(str(n), {}).get("ناجحة") for n in range(4)),
          state)
    for n in range(4):
        report_path = os.path.join(runner.SAMPLES, f"تقرير-مرحلة{n}.json")
        with open(report_path, encoding="utf-8") as _json_file:
            report = json.load(_json_file)
        check(f"تقرير مرحلة{n}: كل فحوص DoD ناجحة",
              report["ناجحة"] and all(i["ناجح"] for i in report["فحوص"]),
              f"{sum(i['ناجح'] for i in report['فحوص'])}/{len(report['فحوص'])}")

    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} ناجح")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
