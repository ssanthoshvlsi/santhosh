"""Sends the question + the best matching PDF passages to Claude and adds a Sources list."""
import re

import anthropic

from indexer import STOPWORDS

SYSTEM_PROMPT = """You are a study assistant that answers questions using the user's own reference PDFs (textbooks, scanned books, IEEE papers).

Rules:
1. You are given numbered passages [1], [2], ... taken from the PDFs. Base your answer on them.
2. After every statement that comes from a passage, add its number in square brackets, e.g. "... is defined as X [2]."
3. If several passages disagree, prefer IEEE papers and mention the disagreement.
4. If the passages only partly answer the question, answer the covered part from the passages, then add a separate section starting with "From general knowledge (not from your PDFs):" for the rest. Never put [numbers] in that section.
5. If the passages contain nothing relevant, say so clearly, then give a general-knowledge answer under that same heading.
6. Never invent citations, page numbers or file names. Passages come from OCR and may contain small spelling errors; read them sensibly.
7. Write clearly for a student. Use formulas in plain text. Do not write a Sources list yourself; the app adds it."""


def _build_context(passages):
    if not passages:
        return "(No matching passages were found in the PDFs.)"
    parts = []
    for i, p in enumerate(passages, 1):
        parts.append(f"[{i}] (file: {p['file']}, page {p['page']})\n{p['text']}")
    return "\n\n".join(parts)


def _sources(answer_text, passages):
    cited = []
    for m in re.findall(r"\[(\d+)\]", answer_text):
        n = int(m)
        if 1 <= n <= len(passages) and n not in cited:
            cited.append(n)
    if not cited:
        return "Sources: none of your PDFs were used for this answer."
    seen, lines = set(), []
    for n in cited:
        p = passages[n - 1]
        key = (p["file"], p["page"])
        if key not in seen:
            seen.add(key)
            lines.append(f"  - {p['file']}, page {p['page']}")
    return "Sources (from your PDFs):\n" + "\n".join(lines)


def ask(question, passages, api_key, model):
    client = anthropic.Anthropic(api_key=api_key)
    user_msg = f"PASSAGES:\n{_build_context(passages)}\n\nQUESTION: {question}"
    resp = client.messages.create(
        model=model,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
    return text + "\n\n" + _sources(text, passages)


def _sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]


def offline_answer(question, passages, max_passages=5, max_sentences=3):
    """No AI, no internet: show the best matching text from the PDFs with sources."""
    if not passages:
        return "No matching text was found in your PDFs. Try different keywords.\n\nSources: none."
    words = [w for w in re.findall(r"\w+", question.lower()) if len(w) > 2 and w not in STOPWORDS]
    terms = [w[:5] for w in words]
    shown = passages[:max_passages]
    lines = ["Best matches found in your PDFs (offline search, no AI):\n"]
    for i, p in enumerate(shown, 1):
        sents = _sentences(p["text"])
        scored = [(sum(t in s.lower() for t in terms), idx) for idx, s in enumerate(sents)]
        best = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
        snippet = " ".join(sents[idx] for _, idx in best)
        if len(snippet) > 900:
            snippet = snippet[:900].rstrip() + "..."
        lines.append(f"[{i}] {p['file']}, page {p['page']}\n{snippet}\n")
    seen, src = set(), []
    for p in shown:
        key = (p["file"], p["page"])
        if key not in seen:
            seen.add(key)
            src.append(f"  - {p['file']}, page {p['page']}")
    return "\n".join(lines) + "\nSources (from your PDFs):\n" + "\n".join(src)
