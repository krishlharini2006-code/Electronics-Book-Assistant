"""Extract text, tables, and section metadata from electronics PDF textbooks into chunks.jsonl."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pymupdf

BOOKS_DIR = Path("books")
OUTPUT_PATH = Path("storage/chunks.jsonl")

TARGET_MIN_WORDS = 500
TARGET_MAX_WORDS = 800
OVERLAP_WORDS = 75


def clean_toc_title(raw_title: str) -> str:
    """Strip dotted leaders and trailing page numbers from a PDF TOC title."""
    title = re.sub(r"(\s*\.){2,}\s*\d+\s*$", "", raw_title).strip()
    title = re.sub(r"\s+\d+\s*$", "", title).strip()
    return re.sub(r"\s+", " ", title)


def build_page_section_map(doc: pymupdf.Document) -> dict[int, str]:
    """Map each 1-based PDF page number to its active chapter/section from the TOC."""
    toc = doc.get_toc()
    events: list[tuple[int, int, str]] = []

    for level, raw_title, toc_page in toc:
        match = re.search(r"(\d+)\s*$", raw_title)
        target_page = int(match.group(1)) if match else int(toc_page)
        if target_page < 1 or target_page > len(doc):
            continue
        title = clean_toc_title(raw_title)
        if not title or title.lower() in {"table of contents", "contents"}:
            continue
        if re.match(r"^(Example|Figure|Table)\s+", title, re.IGNORECASE):
            continue
        events.append((target_page, level, title))

    events.sort(key=lambda item: (item[0], item[1]))

    page_map: dict[int, str] = {}
    current_chapter = ""
    current_section = ""
    event_idx = 0

    for page_num in range(1, len(doc) + 1):
        while event_idx < len(events) and events[event_idx][0] == page_num:
            _, level, title = events[event_idx]
            if re.match(r"^Chapter\s+\d+", title, re.IGNORECASE) or level <= 2 and ":" in title:
                current_chapter = title
                current_section = ""
            elif level == 1:
                current_chapter = title
                current_section = ""
            else:
                current_section = title
            event_idx += 1

        if current_chapter and current_section:
            page_map[page_num] = f"{current_chapter} > {current_section}"
        elif current_chapter:
            page_map[page_num] = current_chapter
        elif current_section:
            page_map[page_num] = current_section
        else:
            page_map[page_num] = "Front Matter"

    return page_map


def table_to_markdown(rows: list[list[str | None]]) -> str:
    """Convert a PyMuPDF extracted table (list of rows) into a readable Markdown table."""
    if not rows:
        return ""

    cleaned_rows: list[list[str]] = []
    max_cols = max(len(r) for r in rows)
    for row in rows:
        cleaned = []
        for idx in range(max_cols):
            cell = row[idx] if idx < len(row) and row[idx] is not None else ""
            cell_text = re.sub(r"\s+", " ", str(cell)).strip().replace("|", "\\|")
            cleaned.append(cell_text)
        if any(cleaned):
            cleaned_rows.append(cleaned)

    if not cleaned_rows:
        return ""

    header = cleaned_rows[0]
    separator = ["---"] * max_cols
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    for row in cleaned_rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def bbox_overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    """Return True if text block bbox `a` substantially overlaps table bbox `b`."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix0 = max(ax0, bx0)
    iy0 = max(ay0, by0)
    ix1 = min(ax1, bx1)
    iy1 = min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return False
    inter_area = (ix1 - ix0) * (iy1 - iy0)
    block_area = max((ax1 - ax0) * (ay1 - ay0), 1e-6)
    return (inter_area / block_area) > 0.35


def clean_page_text(raw_text: str, page_num: int) -> str:
    """Clean duplicated headings, standalone bullets, page footers, and extra whitespace."""
    lines = [line.rstrip() for line in raw_text.replace("\r", "").split("\n")]

    # Remove standalone page number at the very top or bottom of the page
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[0].strip() == str(page_num):
        lines.pop(0)
    if lines and lines[-1].strip() == str(page_num):
        lines.pop()

    # Deduplicate consecutive identical lines (Fiore PDFs use layered drop-shadow headings)
    deduped: list[str] = []
    for line in lines:
        stripped = line.strip()
        # Fix duplicated chapter number prefix like "1 1 Fundamentals" -> "1 Fundamentals"
        stripped = re.sub(r"^(\d+)\s+\1\s+([A-Z])", r"\1 \2", stripped)
        if deduped and stripped and stripped == deduped[-1].strip() and not stripped.startswith("|"):
            continue
        deduped.append(stripped if stripped != line.strip() else line)

    # Merge standalone bullet markers ("•") with the following line
    merged_bullets: list[str] = []
    i = 0
    while i < len(deduped):
        cur = deduped[i].strip()
        if cur in {"•", "◦", "▪"} and i + 1 < len(deduped) and deduped[i + 1].strip():
            merged_bullets.append(f"- {deduped[i + 1].strip()}")
            i += 2
            continue
        merged_bullets.append(deduped[i])
        i += 1

    text = "\n".join(merged_bullets)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_page_content(page: pymupdf.Page, page_num: int) -> str:
    """Extract page text and replace table regions with Markdown tables in reading order."""
    tables = page.find_tables()
    table_items: list[tuple[float, float, str, tuple[float, float, float, float]]] = []

    for tab in tables.tables:
        md = table_to_markdown(tab.extract())
        if md:
            x0, y0, x1, y1 = tab.bbox
            table_items.append((y0, x0, md, (x0, y0, x1, y1)))

    if not table_items:
        return clean_page_text(page.get_text("text"), page_num)

    blocks = page.get_text("blocks")
    elements: list[tuple[float, float, str]] = []

    for blk in blocks:
        x0, y0, x1, y1, text, _, block_type = blk
        if block_type != 0 or not text.strip():
            continue
        blk_bbox = (x0, y0, x1, y1)
        if any(bbox_overlaps(blk_bbox, t_bbox) for _, _, _, t_bbox in table_items):
            continue
        elements.append((y0, x0, text.strip()))

    for y0, x0, md, _ in table_items:
        elements.append((y0, x0, md))

    elements.sort(key=lambda item: (round(item[0], 1), round(item[1], 1)))
    combined = "\n\n".join(el[2] for el in elements)
    return clean_page_text(combined, page_num)


def split_into_atomic_units(page_text: str) -> list[str]:
    """Split a page into logical paragraphs, keeping worked examples and tables intact."""
    raw_paras = [p.strip() for p in re.split(r"\n\s*\n", page_text) if p.strip()]
    units: list[str] = []

    for para in raw_paras:
        # Keep Markdown tables or worked example headers attached to short following equations
        if units and (
            re.match(r"^(Example\s+\d+\.\d+|Where\b)", units[-1], re.IGNORECASE)
            or (len(para.split()) <= 18 and "=" in para and not para.startswith("|"))
        ):
            units[-1] = units[-1] + "\n" + para
        else:
            units.append(para)

    return units


def update_section_from_text(current_section: str, page_text: str) -> str:
    """Refine section name if an explicit numbered section heading appears on the page."""
    chapter = current_section.split(" > ")[0] if " > " in current_section else current_section
    for line in page_text.split("\n"):
        s = line.strip()
        if re.match(r"^\d+\.\d+\s+[A-Z][A-Za-z0-9\s,\-:&/()]+$", s) and len(s) < 90:
            if chapter and chapter != s and not chapter.startswith(s[:3]):
                return f"{chapter} > {s}"
            return s
    return current_section


def build_chunks_for_book(pdf_path: Path) -> tuple[int, list[dict[str, Any]]]:
    """Extract and chunk a single PDF textbook, returning (page_count, chunks)."""
    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)
    page_section_map = build_page_section_map(doc)
    doc_name = pdf_path.name

    # Collect atomic units tagged with their exact 1-based page number and section
    tagged_units: list[tuple[int, str, str]] = []
    for idx in range(total_pages):
        page_num = idx + 1
        page_text = extract_page_content(doc[idx], page_num)
        if not page_text or len(page_text) < 25:
            continue
        section = update_section_from_text(page_section_map.get(page_num, "Unknown"), page_text)
        for unit in split_into_atomic_units(page_text):
            tagged_units.append((page_num, section, unit))

    doc.close()

    chunks: list[dict[str, Any]] = []
    cur_units: list[tuple[int, str, str]] = []
    cur_words = 0
    chunk_counter = 0

    def flush_chunk(units_to_flush: list[tuple[int, str, str]]) -> None:
        nonlocal chunk_counter
        if not units_to_flush:
            return
        chunk_counter += 1
        pages = sorted({u[0] for u in units_to_flush})
        primary_page = pages[0]
        section = units_to_flush[0][1]

        if len(pages) == 1:
            body = "\n\n".join(u[2] for u in units_to_flush)
        else:
            # Explicitly tag page transitions so every passage stays linked to its PDF page
            parts: list[str] = []
            last_p: int | None = None
            for p_num, _, text in units_to_flush:
                if p_num != last_p:
                    parts.append(f"[PDF Page {p_num}]\n{text}")
                    last_p = p_num
                else:
                    parts.append(text)
            body = "\n\n".join(parts)

        chunk_id = f"{pdf_path.stem}__p{primary_page:04d}__c{chunk_counter:04d}"
        chunks.append(
            {
                "chunk_id": chunk_id,
                "document": doc_name,
                "section": section,
                "page": primary_page,
                "pages": pages,
                "text": body,
            }
        )

    for unit in tagged_units:
        unit_words = len(unit[2].split())
        if cur_units and cur_words + unit_words > TARGET_MAX_WORDS and cur_words >= TARGET_MIN_WORDS:
            flush_chunk(cur_units)
            # Keep small overlap from the end of the previous chunk
            overlap_units: list[tuple[int, str, str]] = []
            overlap_count = 0
            for prev in reversed(cur_units):
                w = len(prev[2].split())
                if overlap_count + w > OVERLAP_WORDS and overlap_units:
                    break
                overlap_units.insert(0, prev)
                overlap_count += w
            cur_units = overlap_units
            cur_words = overlap_count

        cur_units.append(unit)
        cur_words += unit_words

    flush_chunk(cur_units)
    return total_pages, chunks


def main() -> None:
    """Process all PDF textbooks in books/ and write storage/chunks.jsonl."""
    pdf_files = sorted(BOOKS_DIR.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {BOOKS_DIR.resolve()}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    total_pages_all = 0
    total_chunks_all = 0

    with OUTPUT_PATH.open("w", encoding="utf-8") as out_f:
        for pdf_path in pdf_files:
            pages, chunks = build_chunks_for_book(pdf_path)
            total_pages_all += pages
            total_chunks_all += len(chunks)
            for chunk in chunks:
                out_f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
            print(f"Processed {pdf_path.name}: {pages} pages -> {len(chunks)} chunks")

    print(f"\nDone! Total pages processed: {total_pages_all} | Total chunks generated: {total_chunks_all}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
