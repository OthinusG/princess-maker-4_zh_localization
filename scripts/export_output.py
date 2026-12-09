#!/usr/bin/env python3
"""Export translated zh_sc_new from the TSV worksheet into output/ matching inputs/."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TSV_PATH = ROOT / "tsv" / "PM4_全量中日对照_去重工作表.tsv"
INPUT_CSV = ROOT / "inputs" / "PM4_全量中日对照_去重工作表.csv"
INPUT_JSONL = ROOT / "inputs" / "PM4_全量中日对照_全记录映射.jsonl"
OUTPUT_DIR = ROOT / "output"


def load_translations() -> dict[str, tuple[str, str]]:
    translations: dict[str, tuple[str, str]] = {}
    with TSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            zh_sc = row["zh_sc_new"].replace("\\n", "\n")
            translations[row["id"]] = (zh_sc, row["notes"])
    return translations


def export_csv(translations: dict[str, tuple[str, str]]) -> int:
    out_path = OUTPUT_DIR / INPUT_CSV.name
    count = 0
    with (
        INPUT_CSV.open("r", encoding="utf-8-sig", newline="") as fin,
        out_path.open("w", encoding="utf-8-sig", newline="") as fout,
    ):
        reader = csv.DictReader(fin)
        writer = csv.DictWriter(fout, fieldnames=reader.fieldnames)
        writer.writeheader()
        for row in reader:
            zh_sc, notes = translations[row["id"]]
            row["zh_sc_new"] = zh_sc
            row["notes"] = notes
            writer.writerow(row)
            count += 1
    return count


def export_jsonl(translations: dict[str, tuple[str, str]]) -> int:
    out_path = OUTPUT_DIR / INPUT_JSONL.name
    count = 0
    with (
        INPUT_JSONL.open("r", encoding="utf-8") as fin,
        out_path.open("w", encoding="utf-8") as fout,
    ):
        for line in fin:
            record = json.loads(line)
            zh_sc, _ = translations[record["dedup_id"]]
            record["current_target_raw"] = zh_sc
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    return count


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    translations = load_translations()
    csv_count = export_csv(translations)
    jsonl_count = export_jsonl(translations)
    print(f"Exported {csv_count} CSV rows -> {OUTPUT_DIR / INPUT_CSV.name}")
    print(f"Exported {jsonl_count} JSONL records -> {OUTPUT_DIR / INPUT_JSONL.name}")


if __name__ == "__main__":
    main()
