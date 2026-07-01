#!/usr/bin/env python3
"""Converte planilha (.numbers ou .csv) para data/pvs-dev.yaml."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Instale PyYAML: pip install pyyaml")


def _pick(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        value = row.get(key) or row.get(key.upper()) or row.get(key.lower()) or ""
        if str(value).strip():
            return str(value).strip()
    return ""


def from_csv(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        field_map = {name.strip().upper(): name for name in (reader.fieldnames or [])}
        for row in reader:
            normalized = {key.strip().upper(): (value or "").strip() for key, value in row.items()}
            pv = _pick(normalized, "NAME PV", "NAME", "PV")
            ns = _pick(normalized, "NAMESPACE", "NS")
            pvc = _pick(normalized, "PVC")
            if not (pv and ns and pvc):
                continue
            entry = {
                "name": pv,
                "namespace": ns,
                "pvc": pvc,
                "path": _pick(normalized, "PATH"),
                "server": _pick(normalized, "SERVER"),
            }
            lote = _pick(normalized, "LOTE", "BATCH")
            if lote:
                entry["lote"] = lote
            data = _pick(normalized, "DATA", "DATE")
            if data:
                entry["data"] = data
            rows.append(entry)
        if not rows and field_map:
            print(f"Colunas detectadas: {', '.join(sorted(field_map))}", file=sys.stderr)
    return rows


def from_numbers(path: Path) -> list[dict]:
    from numbers_parser import Document

    doc = Document(str(path))
    table = doc.sheets[0].tables[0]
    headers = {
        str(table.cell(0, col).value or "").strip().upper(): col
        for col in range(table.num_cols)
        if str(table.cell(0, col).value or "").strip()
    }

    def cell(row: int, *names: str) -> str:
        for name in names:
            col = headers.get(name.upper())
            if col is not None:
                return str(table.cell(row, col).value or "").strip()
        return ""

    rows: list[dict] = []
    for row_idx in range(1, table.num_rows):
        pv = cell(row_idx, "NAME PV", "NAME", "PV")
        ns = cell(row_idx, "NAMESPACE", "NS")
        pvc = cell(row_idx, "PVC")
        if not (pv and ns and pvc):
            continue
        entry = {
            "name": pv,
            "namespace": ns,
            "pvc": pvc,
            "path": cell(row_idx, "PATH"),
            "server": cell(row_idx, "SERVER"),
        }
        lote = cell(row_idx, "LOTE", "BATCH")
        if lote:
            entry["lote"] = lote
        data = cell(row_idx, "DATA", "DATE")
        if data:
            entry["data"] = data
        rows.append(entry)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Planilha → pvs-dev.yaml")
    parser.add_argument("input", type=Path, help=".numbers ou .csv")
    parser.add_argument("-o", "--output", type=Path, default=Path("data/pvs-dev.yaml"))
    args = parser.parse_args()

    suffix = args.input.suffix.lower()
    if suffix == ".numbers":
        items = from_numbers(args.input)
    elif suffix == ".csv":
        items = from_csv(args.input)
    else:
        sys.exit("Formato não suportado. Use .numbers ou .csv")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(yaml.dump({"pvs": items}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"{len(items)} PVs → {args.output}")


if __name__ == "__main__":
    main()
