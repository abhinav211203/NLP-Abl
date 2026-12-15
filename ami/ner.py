"""Dictionary + word-ending rules for finding names and historical words (NER).

Words can change their ending in a sentence, so a plain dictionary lookup misses some.
A token matches if it is a dictionary word, optionally with one known ending attached.
Maithili joins its case markers to the word (मिथिला + क = of Mithila, राम + सँ = from
Ram), so this matters most there. Overlaps are resolved longest-first.
"""
import json
import os
import re
import unicodedata
from functools import lru_cache

from .script import tokens

DATA = os.path.join(os.path.dirname(__file__), "data")
SUFFIXES = {
    "hi": {"", "ों", "ें", "जी"},
    "bho": {"", "े", "वा", "वन", "न", "जी"},
    "mai": {"", "क", "केँ", "कें", "मे", "सँ", "पर", "लेल", "जी"},
}
ENTITY_TYPES = ["PERSON", "PLACE", "DYNASTY", "DEITY", "TEXT", "TITLE", "ERA", "DATE", "ASTRO", "ARCHAIC"]

_NUM = re.compile(r"^[0-9०-९]+$")


@lru_cache(maxsize=None)
def load_lexicon(lang):
    with open(os.path.join(DATA, f"lexicon_{lang}.json"), encoding="utf-8") as f:
        entries = json.load(f)["entries"]
    forms = []
    for e in entries:
        for form in e["forms"]:
            forms.append((unicodedata.normalize("NFC", form), e))
    forms.sort(key=lambda x: -len(x[0]))
    return entries, forms


def _match_token(tok, lang, forms):
    """Return (form, entry) for every dictionary word this token can be."""
    return [(form, entry) for form, entry in forms
            if tok.startswith(form) and tok[len(form):] in SUFFIXES[lang]]


def _resolve(cands):
    """Keep the longest non-overlapping spans."""
    chosen = []
    for c in sorted(cands, key=lambda c: (-(c["end"] - c["start"]), c["start"])):
        if all(c["end"] <= k["start"] or c["start"] >= k["end"] for k in chosen):
            chosen.append(c)
    return sorted(chosen, key=lambda c: c["start"])


def extract_entities(text, lang):
    """Return list of {text, type, start, end, lemma, meaning, modern}."""
    _, forms = load_lexicon(lang)
    cands = []
    # 1. names of more than one word (e.g. "कुँवर सिंह", "छठी मइया")
    for form, entry in forms:
        if " " not in form:
            continue
        for m in re.finditer(r"(?<!\S)" + re.escape(form), text):
            end = m.end()
            while end < len(text) and not text[end].isspace() and text[end] not in "।॥,.;:":
                end += 1  # include an ending joined to the last word
            cands.append(_cand(text, m.start(), end, form, entry))
    # 2. single words
    toks = list(tokens(text))
    matches = [_match_token(tok, lang, forms) for tok, _, _ in toks]
    for (_, s, e), found in zip(toks, matches):
        cands += [_cand(text, s, e, form, entry) for form, entry in found]
    # 3. dates: an era word followed by a number ("संवत १९१४")
    for i, (tok, s, _) in enumerate(toks[:-1]):
        nxt, _, ne = toks[i + 1]
        if _NUM.match(nxt) and any(entry["type"] == "ERA" for _, entry in matches[i]):
            cands.append({"text": text[s:ne], "type": "DATE", "start": s, "end": ne,
                          "lemma": tok, "meaning": "", "modern": "", "en": ""})
    return _resolve(cands)


def _cand(text, s, e, form, entry):
    return {"text": text[s:e], "type": entry["type"], "start": s, "end": e, "lemma": form,
            "meaning": entry.get("meaning", ""), "modern": entry.get("modern", ""),
            "en": entry.get("en", "")}


def group_entities(ents):
    out = {}
    for e in ents:
        bucket = out.setdefault(e["type"], [])
        if e["lemma"] not in [b["lemma"] for b in bucket]:
            bucket.append(e)
    return out
