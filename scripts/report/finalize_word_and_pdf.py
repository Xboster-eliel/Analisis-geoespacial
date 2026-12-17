#!/usr/bin/env python
"""Two-pass field update, repagination, and PDF export via Microsoft Word COM."""

from __future__ import annotations

import json
import os
import pathlib
import time

import pythoncom
import win32com.client


ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "outputs" / "informe_final"
DOCX_PATH = OUT_DIR / "Informe_Final_Hallazgos_SCM_Colombia_2001_2020.docx"
PDF_PATH = OUT_DIR / "Informe_Final_Hallazgos_SCM_Colombia_2001_2020.pdf"


def update_all_fields_pass(doc) -> None:
    # Iterate every story range including headers and footers
    for sr in doc.StoryRanges:
        cur = sr
        while cur is not None:
            cur.Fields.Update()
            try:
                cur = cur.NextStoryRange
            except Exception:
                cur = None

    for i in range(1, doc.TablesOfContents.Count + 1):
        doc.TablesOfContents(i).Update()

    for i in range(1, doc.TablesOfFigures.Count + 1):
        doc.TablesOfFigures(i).Update()

    doc.Repaginate()


def main() -> None:
    if not DOCX_PATH.is_file():
        raise FileNotFoundError(DOCX_PATH)

    docx_abs = os.path.abspath(str(DOCX_PATH))
    pdf_abs = os.path.abspath(str(PDF_PATH))

    pythoncom.CoInitialize()
    word = None
    doc = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0  # wdAlertsNone

        doc = word.Documents.Open(docx_abs, ReadOnly=False, AddToRecentFiles=False)

        # Pass 1 & Pass 2 for stabilized TOC / LOF / LOT / SEQ / REF / PAGE
        update_all_fields_pass(doc)
        time.sleep(0.5)
        update_all_fields_pass(doc)

        pages = int(doc.ComputeStatistics(2))  # wdStatisticPages
        toc_count = int(doc.TablesOfContents.Count)
        tof_count = int(doc.TablesOfFigures.Count)

        doc.Save()
        doc.ExportAsFixedFormat(
            OutputFileName=pdf_abs,
            ExportFormat=17,  # wdExportFormatPDF
            OpenAfterExport=False,
            OptimizeFor=0,  # wdExportOptimizeForPrint
            Range=0,  # wdExportAllDocument
            From=1,
            To=1,
            Item=0,  # wdExportDocumentContent
            IncludeDocProps=True,
            KeepIRM=True,
            CreateBookmarks=1,  # wdExportCreateHeadingBookmarks
            DocStructureTags=True,
            BitmapMissingFonts=True,
            UseISO19005_1=False,
        )
        meta = {
            "docx_path": str(DOCX_PATH.relative_to(ROOT)),
            "pdf_path": str(PDF_PATH.relative_to(ROOT)),
            "pages": pages,
            "toc_count": toc_count,
            "tof_count": tof_count,
            "docx_size_kb": round(DOCX_PATH.stat().st_size / 1024, 1),
            "pdf_size_kb": round(PDF_PATH.stat().st_size / 1024, 1),
        }
        (OUT_DIR / "_word_export_meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print("Word COM export complete:", meta)
    finally:
        if doc is not None:
            try:
                doc.Close(False)
            except Exception:
                pass
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
