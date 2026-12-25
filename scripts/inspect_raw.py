#!/usr/bin/env python3
"""Vuelca hojas, primeras filas y tamaño de cada XLSX descargado (diagnóstico de formato)."""
import sys
from pathlib import Path
import openpyxl
for p in sorted(Path(sys.argv[1]).glob("*.xlsx")):
    print(f"\n=== {p.name} ({p.stat().st_size} bytes)")
    try:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    except Exception as e:
        print("  ERROR", e); continue
    for ws in wb.worksheets:
        ws.reset_dimensions()
        print(f"  -- hoja '{ws.title}' max_row={ws.max_row} max_col={ws.max_column}")
        for i, row in enumerate(ws.iter_rows(values_only=True, max_row=6)):
            print("    ", [v for v in row if v is not None][:18])
