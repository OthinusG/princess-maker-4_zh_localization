#!/usr/bin/env python3
"""Validate the working sheet against the PM4 data contract.

Hard errors (exit 1):
  - row/ID integrity broken
  - filled zh_sc_new violating byte budget
  - filled zh_sc_new losing or adding %d/%s/%2d placeholders
  - filled zh_sc_new containing '～' when the JP source has none
  - filled zh_sc_new containing ASCII letter words (halfwidth English residue)
  - filled zh_sc_new containing '\\n' count mismatch vs JP when JP has no '～'? (warning only)

Warnings (exit 0):
  - JP shinjitai residue characters in filled target
  - line-break count differs from JP source
  - batch-coverage mismatch against tsv/pm4_batch_index.tsv

Usage:
  python3 scripts/validate_sheet.py            # full report
  python3 scripts/validate_sheet.py --quiet    # errors only
"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "tsv" / "PM4_全量中日对照_去重工作表.tsv"
INDEX = ROOT / "tsv" / "pm4_batch_index.tsv"

# JP shinjitai / CP932-only forms that are invalid in Simplified Chinese (heuristic, warnings only)
JP_RESIDUE = set(
    "説毎実変経戦対応単帰図売読験値芸広転伝鉄塩亜悪圧囲為隠営栄駅謁閲縁艶穏仮価拡覚楽勧巻寛関歓観気戯犠拠挙郷響暁謹駆勲渓蛍軽継鶏県倹剣険厳効鉱済砕斎剤桜冊雑桟蚕賛師歯児舎赦捨釈収臭従渋獣縦粛処緒諸奨称渉焼証乗剰壌嬢浄畳縄譲醸粋酔髄枢摂専繊斉帯択沢嘆団弾遅鋳庁徴聴懲勅鎮塚逓稲闘徳弐悩脳覇廃拝発髪抜飯浜賓頻腐婦墳聞併塀並柄餅辺弁舗歩豊訪傍墨撲朴翻盆満滅綿麺訳薬躍諭癒憂猶郵優預様謡覧欄竜虜両猟緑涙塁礼隷霊齢暦歴練錬労録論撃頬姫曽痩藪繋掴剝復顕贈層"
)

ERR = []
WARN = []

ALLOWED_ASCII = {"Memory Stick", "KB"}


def ascii_words(text):
    found = []
    for m in re.finditer(r"[A-Za-z][A-Za-z ]*[A-Za-z]", text):
        if m.group(0) not in ALLOWED_ASCII:
            found.append(m.group(0))
    return found


def bcount(text):
    t = text.replace("\\n", "\n")
    return sum(1 if ord(c) < 128 else 2 for c in t)


def placeholders(text):
    return sorted(re.findall(r"%[0-9]*[ds]", text))


def check_filled(r):
    pid = r["id"]
    tc = r["zh_current_tc"]
    sc = r["zh_sc_new"]
    jp = r["jp_source"]
    budget = int(r["min_byte_budget"])

    n = bcount(sc)
    if n > budget:
        ERR.append(f"{pid}: SC {n}B > budget {budget}B")

    jp_ph, sc_ph = placeholders(jp), placeholders(sc)
    if jp_ph != sc_ph:
        ERR.append(f"{pid}: placeholders {jp_ph} -> {sc_ph}")

    if "～" in sc and "～" not in jp:
        ERR.append(f"{pid}: '～' present but JP source has none")

    words = ascii_words(sc)
    if words:
        ERR.append(f"{pid}: ASCII word residue {words}")

    residue = sorted(set(sc) & JP_RESIDUE)
    if residue:
        WARN.append(f"{pid}: JP shinjitai residue {''.join(residue)}")

    if sc.count("\\n") != jp.count("\\n"):
        WARN.append(f"{pid}: line breaks TC/JP {sc.count(chr(92)+'n')} vs {jp.count(chr(92)+'n')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    with open(SHEET, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))

    ids = [r["id"] for r in rows]
    if len(rows) != 11190:
        ERR.append(f"row count {len(rows)} != 11190")
    if len(set(ids)) != len(ids):
        ERR.append("duplicate ids found")

    filled = [r for r in rows if r["zh_sc_new"].strip()]
    empty = [r for r in rows if not r["zh_sc_new"].strip()]

    for r in filled:
        check_filled(r)

    # coverage check against batch index
    if INDEX.exists():
        with open(INDEX, encoding="utf-8", newline="") as f:
            idx = list(csv.DictReader(f, delimiter="\t"))
        total = sum(int(b["id_count"]) for b in idx)
        if total != len(rows):
            ERR.append(f"batch index covers {total} ids != {len(rows)}")

    by_scope = {}
    for r in filled:
        by_scope[r["scope"]] = by_scope.get(r["scope"], 0) + 1

    print(f"rows={len(rows)} filled_sc={len(filled)} pending={len(empty)}")
    for s, c in sorted(by_scope.items()):
        print(f"  filled by scope: {s} = {c}")

    if not args.quiet:
        print(f"\nerrors: {len(ERR)}, warnings: {len(WARN)}")
        for e in ERR[:50]:
            print("  E:", e)
        for w in WARN[:30]:
            print("  W:", w)
        if len(WARN) > 30:
            print(f"  ... {len(WARN)-30} more warnings")

    sys.exit(1 if ERR else 0)


if __name__ == "__main__":
    main()
