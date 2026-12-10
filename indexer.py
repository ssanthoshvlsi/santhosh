"""Reads PDFs (using OCR for scanned pages) and stores the text in a searchable index."""
import re
import sqlite3
from pathlib import Path

import pymupdf as fitz  # PyMuPDF
import numpy as np

from config import DATA_DIR, DB_FILE

CHUNK_WORDS = 220      # size of each stored passage
OVERLAP_WORDS = 40     # overlap so sentences are not cut off
MIN_TEXT_CHARS = 40    # fewer characters than this on a page => treat as scanned

_ocr_engine = None

STOPWORDS = set(
    "a an and are as at be but by can do does for from has have how i if in into is it its "
    "me my of on or our so that the their them then there these they this to was we what when "
    "where which who why will with you your explain describe define give tell about".split()
)


def _get_ocr():
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr_engine = RapidOCR()
    return _ocr_engine


def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_FILE)
    con.execute(
        "CREATE TABLE IF NOT EXISTS files("
        "path TEXT PRIMARY KEY, mtime REAL, size INTEGER, pages INTEGER)"
    )
    con.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5("
        "text, file UNINDEXED, path UNINDEXED, page UNINDEXED, "
        "tokenize='porter unicode61')"
    )
    return con


def _ocr_page(page):
    pix = page.get_pixmap(dpi=200, alpha=False)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n).copy()
    if pix.n == 1:
        img = np.repeat(img, 3, axis=2)
    result, _ = _get_ocr()(img)
    if not result:
        return ""
    return "\n".join(item[1] for item in result)


def _chunks(text):
    words = text.split()
    if not words:
        return
    step = CHUNK_WORDS - OVERLAP_WORDS
    for start in range(0, len(words), step):
        piece = words[start:start + CHUNK_WORDS]
        if len(piece) >= 8 or start == 0:
            yield " ".join(piece)
        if start + CHUNK_WORDS >= len(words):
            break


def _remove(con, path):
    con.execute("DELETE FROM chunks WHERE path = ?", (path,))
    con.execute("DELETE FROM files WHERE path = ?", (path,))


def _index_pdf(con, pdf, stat, progress):
    doc = fitz.open(str(pdf))
    try:
        if doc.needs_pass:
            raise RuntimeError("PDF is password protected")
        _remove(con, str(pdf))
        total = len(doc)
        for i in range(total):
            page = doc[i]
            text = page.get_text().strip()
            if len(text) < MIN_TEXT_CHARS:
                progress(f"OCR page {i + 1}/{total}")
                try:
                    text = _ocr_page(page)
                except Exception as e:
                    progress(f"OCR failed on page {i + 1}: {e}")
                    text = ""
            elif (i + 1) % 25 == 0:
                progress(f"page {i + 1}/{total}")
            for chunk in _chunks(text):
                con.execute(
                    "INSERT INTO chunks(text, file, path, page) VALUES (?,?,?,?)",
                    (chunk, pdf.name, str(pdf), i + 1),
                )
        con.execute(
            "INSERT OR REPLACE INTO files(path, mtime, size, pages) VALUES (?,?,?,?)",
            (str(pdf), stat.st_mtime, stat.st_size, total),
        )
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        doc.close()


def index_folder(folder, progress=lambda msg: None):
    """Index every PDF in the folder (and sub-folders). Unchanged files are skipped."""
    folder = Path(folder)
    pdfs = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
    con = connect()
    try:
        present = {str(p) for p in pdfs}
        for (path,) in con.execute("SELECT path FROM files").fetchall():
            if path not in present:
                _remove(con, path)
        con.commit()

        for n, pdf in enumerate(pdfs, 1):
            stat = pdf.stat()
            row = con.execute("SELECT mtime, size FROM files WHERE path = ?", (str(pdf),)).fetchone()
            if row and row[0] == stat.st_mtime and row[1] == stat.st_size:
                continue
            prefix = f"[{n}/{len(pdfs)}] {pdf.name}"
            progress(f"{prefix}: reading...")
            try:
                _index_pdf(con, pdf, stat, lambda m, p=prefix: progress(f"{p}: {m}"))
            except Exception as e:
                progress(f"{prefix}: SKIPPED ({e})")
        files = con.execute("SELECT COUNT(*) FROM files").fetchone()[0]
        chunks = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return files, chunks
    finally:
        con.close()


def stats():
    con = connect()
    try:
        files = con.execute("SELECT COUNT(*) FROM files").fetchone()[0]
        chunks = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return files, chunks
    finally:
        con.close()


def search(question, k=8):
    """Return the k most relevant passages as dicts: file, page, text."""
    words = [w for w in re.findall(r"\w+", question.lower()) if len(w) > 2 and w not in STOPWORDS]
    if not words:
        return []
    match = " OR ".join(f'"{w}"' for w in dict.fromkeys(words))
    con = connect()
    try:
        rows = con.execute(
            "SELECT file, page, text FROM chunks WHERE chunks MATCH ? "
            "ORDER BY bm25(chunks) LIMIT ?",
            (match, k),
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []
    finally:
        con.close()
    return [{"file": r[0], "page": int(r[1]), "text": r[2]} for r in rows]
