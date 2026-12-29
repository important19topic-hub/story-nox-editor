#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark التمريرة الواحدة Deliver — عتبات معلنة قبل
التشغيل ونتيجة موسومة مولّدة، بلا رندر جديد هنا (الرندر في
benchmark نفسه واختبارات أدوات-صوت-ومهام).
التشغيل: python3 اختبارات-benchmark-تمريرة-واحدة-Deliver.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("single_pass_benchmark", "benchmark-تمريرة-واحدة-Deliver.py")
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


check("thresholds_declared_constants",
      bench.THRESHOLDS["T1_psnr_single_gte_two_minus_db"] == 0.05
      and bench.THRESHOLDS["T2_invocations"] == {"single": 1,
                                                 "two_pass": 2}
      and bench.THRESHOLDS["T3_single_wall_lt_two_pass_wall"] is True
      and bench.THRESHOLDS["T4_both_verified"] is True)
norm, bad = bench.M.validate_render_job_spec(bench.SPEC)
check("benchmark_spec_valid_contract", bad is None
      and norm["width"] == 640 and norm["fps"] == 15.0)
built = bench.M.build_single_pass_job_argv(
    bench.INPUTS, bench.GRAPH, "x.mp4", bench.SPEC)
check("benchmark_graph_builds_single_pass",
      built["ok"] and built["ffmpeg_invocations"] == 1
      and built["argv"].count("-filter_complex") == 1)
result_path = os.path.join(HERE, "benchmark-تمريرة-واحدة-Deliver.json")
result = read_json(result_path) \
    if os.path.isfile(result_path) else {}
check("benchmark_result_labeled_all_pass",
      result.get("label") == "generated_testsrc2_sine_not_real_raw"
      and result.get("all_pass") is True
      and result.get("thresholds_declared_before_run")
      == bench.THRESHOLDS
      and result["single_pass"]["psnr_db_vs_lossless_reference"]
      >= result["two_pass_existing"]["psnr_db_vs_lossless_reference"]
      - 0.05
      and result["single_pass"]["wall_s"]
      < result["two_pass_existing"]["wall_s"],
      f"single={result.get('single_pass')} "
      f"two={result.get('two_pass_existing')}")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
