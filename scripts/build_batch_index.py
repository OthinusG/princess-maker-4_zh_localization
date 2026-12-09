#!/usr/bin/env python3
"""Generate batch index and T01 must-fix ID list from the working sheet.

Partitions all 11,190 dedup entries into exclusive task batches:
  T01        must-fix anomalies (pilot)
  M01..M30   main story by ROOM.G2 offset order
  U01..U02   choice/name UI
  E01        EBOOT system strings
  D01        debug-only strings (deferred, optional)

Outputs:
  tsv/pm4_batch_index.tsv
  tsv/t01_mustfix_ids.txt
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "tsv" / "PM4_全量中日对照_去重工作表.tsv"
INDEX = ROOT / "tsv" / "pm4_batch_index.tsv"
T01_LIST = ROOT / "tsv" / "t01_mustfix_ids.txt"

MUSTFIX = {
    "未译(日文-必补)",
    "空白(误删-必补)",
    "异常(夹英文-必修)",
    "异常(3行变4行)",
    "未改(日文汉字-简中需转)",
}
OPTIONAL = {"未译(调试-可选)", "未改(调试汉字-可选)"}

MAIN_CHUNK = 350
UI_CHUNK = 252


def bcount(text):
    t = text.replace("\\n", "\n")
    return sum(1 if ord(c) < 128 else 2 for c in t)


def load_rows():
    with open(SHEET, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def chunks(ids, size):
    for i in range(0, len(ids), size):
        yield ids[i : i + size]


def main():
    rows = load_rows()
    by_id = {r["id"]: r for r in rows}
    order = [r["id"] for r in rows]

    def scope_of(pid):
        return by_id[pid]["scope"]

    main_ids = [i for i in order if scope_of(i).startswith("正文剧情")]
    ui_ids = [i for i in order if scope_of(i).startswith("选项人名UI")]
    eboost_ids = [i for i in order if scope_of(i).startswith("系统弹窗")]
    debug_ids = [i for i in order if scope_of(i) in ("开发调试(DEVTEST_TEST_可选)", "调试屏(EBOOT_可选)")]

    t01 = [i for i in order if by_id[i]["status"] in MUSTFIX]
    t01_set = set(t01)
    if any(by_id[i]["status"] in OPTIONAL for i in t01):
        sys.exit("ERROR: optional debug entry leaked into T01")

    main_rest = [i for i in main_ids if i not in t01_set]
    ui_rest = [i for i in ui_ids if i not in t01_set]
    eb_rest = [i for i in eboost_ids if i not in t01_set]

    batches = []

    def add(batch_id, phase, scope, ids, note=""):
        slots = sum(int(by_id[i]["occurrences"]) for i in ids)
        tilde = sum(1 for i in ids if "～" in by_id[i]["zh_current_tc"])
        ph = sum(1 for i in ids if any(t in by_id[i]["jp_source"] for t in ("%d", "%s", "%2d")))
        budgets = [int(by_id[i]["min_byte_budget"]) for i in ids]
        batches.append(
            {
                "batch_id": batch_id,
                "phase": phase,
                "scope": scope,
                "id_start": ids[0],
                "id_end": ids[-1],
                "id_count": len(ids),
                "slots": slots,
                "tilde_entries": tilde,
                "placeholder_entries": ph,
                "min_budget": min(budgets),
                "mean_budget": round(sum(budgets) / len(budgets), 1),
                "note": note,
            }
        )

    add("T01", "P1-pilot", "mixed", t01, "scattered ids; explicit list tsv/t01_mustfix_ids.txt; excluded from M/U/E batches")

    for n, part in enumerate(chunks(main_rest, MAIN_CHUNK), 1):
        add(f"M{n:02d}", "P2-main", "正文剧情(G2_op1)", part, "ROOM.G2 offset order; T01 ids excluded")

    for n, part in enumerate(chunks(ui_rest, UI_CHUNK), 1):
        add(f"U{n:02d}", "P3-ui", "选项人名UI(G2_op2)", part, "tight budgets 2-32B; T01 ids excluded")

    add("E01", "P3-ui", "系统弹窗(EBOOT)", eb_rest, "EBOOT strings; T01 id excluded")

    add("D01", "P4-optional", "debug", debug_ids, "two ranges 11064-11108 & 11173-11190; debug-only; deferred")

    # partition check
    covered = t01 + main_rest + ui_rest + eb_rest + debug_ids
    if len(covered) != len(set(covered)) or set(covered) != set(order):
        sys.exit("ERROR: batch partition does not cover every id exactly once")

    INDEX.parent.mkdir(parents=True, exist_ok=True)
    cols = list(batches[0].keys())
    with open(INDEX, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(batches)

    T01_LIST.write_text("\n".join(t01) + "\n", encoding="utf-8")

    print(f"rows: {len(rows)} | batches: {len(batches)}")
    for b in batches:
        print(
            f"{b['batch_id']}\t{b['scope']}\t{b['id_start']}..{b['id_end']}"
            f"\t{b['id_count']} entries\t{b['slots']} slots"
        )
    print(f"wrote {INDEX.relative_to(ROOT)} and {T01_LIST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
