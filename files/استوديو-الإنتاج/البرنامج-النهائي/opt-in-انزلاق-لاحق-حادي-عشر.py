#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""وحدة opt-in صريح فقط لمرشح انزلاق لاحق حادٍ عشر.

بوابته المحتجزة الجديدة تمامًا (بذور 5182701-5182736، بصمة
1c1d12485d12747a قبل التشغيل) نجحت 21/21 بتحسن مثبت مقابل
العاشر: كلام 28/30 مقابل 27، صامتة 0 مقابل 1، محجوبة 0/9،
MAE 0.0862 مقابل 0.0945، أقصى 0.823 مقابل 1.608، أكل 0.
لكن البيانات مركبة فورمانت لا راوٍ بشري موسوم، فلا فرض
افتراضي أبدًا: كل دالة ترفض بلا opt_in=True صريح. اقتراحات
فقط auto_delete/auto_apply=False ومراجعة بشرية، همس
unplaced بلا ادعاء كشف، لا حذف آلي ولا B-roll ولا نشر
ولا مدفوع ولا ثري دي.
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
OPT_IN_NAME = "انزلاق-لاحق-حادي-عشر"

_cand = None


def _candmod():
    global _cand
    if _cand is None:
        spec = importlib.util.spec_from_file_location(
            "optin_slip11_cand", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-حادي-عشر.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["optin_slip11_cand"] = m
        spec.loader.exec_module(m)
        _cand = m
    return _cand


def _require(opt_in):
    if opt_in is not True:
        raise PermissionError(
            "مرشح انزلاق لاحق حادٍ عشر opt-in صريح فقط: "
            "مرّر opt_in=True أو --opt-in %s" % OPT_IN_NAME)


def align_slip_later11_optin(lines, samples, sr=SR,
                             opt_in=False):
    _require(opt_in)
    words, meta = _candmod().align_slip_later11(
        lines, samples, sr)
    meta = dict(meta)
    meta["opt_in"] = OPT_IN_NAME
    meta["opt_in_explicit"] = True
    meta["default_forced"] = False
    meta["proposals_only"] = True
    meta["needs_human_approval"] = True
    return words, meta


def propose_silence_cuts_slip_later11_optin(samples, sr=SR,
                                            opt_in=False):
    _require(opt_in)
    spans, meta = _candmod().propose_silence_cuts_slip_later11(
        samples, sr)
    meta = dict(meta)
    meta["opt_in"] = OPT_IN_NAME
    meta["opt_in_explicit"] = True
    meta["default_forced"] = False
    meta["proposals_only"] = True
    meta["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:2] == ["--opt-in", OPT_IN_NAME] \
            and argv[2:] == ["اختبار"]:
        spans, meta = propose_silence_cuts_slip_later11_optin(
            np.zeros(48000), SR, opt_in=True)
        checks = {"no_speech_no_cuts": spans == [],
                  "opt_in_explicit": meta["opt_in_explicit"],
                  "not_default_forced":
                      meta["default_forced"] is False,
                  "proposals_only":
                      meta["auto_delete"] is False
                      and meta["auto_apply"] is False}
        print(json.dumps({"checks": checks,
                          "passed": sum(checks.values()),
                          "total": len(checks)},
                         ensure_ascii=False))
        return 0 if all(checks.values()) else 1
    print("استعمال: --opt-in %s اختبار" % OPT_IN_NAME,
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
