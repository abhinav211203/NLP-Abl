"""Same-language simplified explanation.

Steps: (1) split into sentences, (2) replace archaic / technical words with
their modern equivalents from the lexicon, (3) build a short explanation in
the SAME language from templates filled with the topic and the entities
found, plus a glossary of difficult words. An optional LLM (Google Gemini)
can rewrite the result more fluently; it is off by default.
"""
from .ner import group_entities
from .script import LANG_NAME, sentences

T = {
    "hi": {
        "topic": "यह लेख «{topic}» के बारे में है।",
        "PERSON": "इसमें आए लोग — {items}।",
        "PLACE": "स्थान — {items}।",
        "DYNASTY": "राजवंश — {items}।",
        "DEITY": "देवी-देवता — {items}।",
        "TEXT": "ग्रंथ और लेख — {items}।",
        "DATE": "समय — {items}।",
        "ASTRO": "ज्योतिष के शब्द — {items}।",
        "simple": "सरल अर्थ",
        "gloss": "कठिन शब्दों के अर्थ",
        "summary": "सारांश",
    },
    "bho": {
        "topic": "ई लेख «{topic}» के बारे में बा।",
        "PERSON": "एह में आइल लोग — {items}।",
        "PLACE": "जगह — {items}।",
        "DYNASTY": "राजबंस — {items}।",
        "DEITY": "देवी-देवता — {items}।",
        "TEXT": "ग्रंथ आ लेख — {items}।",
        "DATE": "समय — {items}।",
        "ASTRO": "जोतिस के सबद — {items}।",
        "simple": "आसान मतलब",
        "gloss": "कठिन सबद के मतलब",
        "summary": "सार",
    },
    "mai": {
        "topic": "ई लेख «{topic}» क विषयमे अछि।",
        "PERSON": "एहिमे आएल लोक — {items}।",
        "PLACE": "स्थान — {items}।",
        "DYNASTY": "राजवंश — {items}।",
        "DEITY": "देवी-देवता — {items}।",
        "TEXT": "ग्रन्थ आ लेख — {items}।",
        "DATE": "समय — {items}।",
        "ASTRO": "ज्योतिषक शब्द — {items}।",
        "simple": "सरल अर्थ",
        "gloss": "कठिन शब्दक अर्थ",
        "summary": "सारांश",
    },
}


_STOP = set(" \n\t।॥,.;:!?")


def modernise(text, entities):
    """Put the modern word in brackets after each archaic word: "भेषज (दवा)".

    A bracketed gloss keeps the original reading visible (important for
    scholars) while making the sentence readable for a modern reader.
    Works right to left so earlier offsets stay valid.
    """
    out = text
    done = set()
    for e in sorted(entities, key=lambda e: -e["start"]):
        if not e.get("modern"):
            continue
        end = e["end"]
        while end < len(out) and out[end] not in _STOP:
            end += 1
        if end in done:
            continue
        done.add(end)
        out = out[:end] + f" ({e['modern']})" + out[end:]
    return out


def explain(text, lang, entities, topic_native, use_llm=False):
    t = T[lang]
    groups = group_entities(entities)
    summary = [t["topic"].format(topic=topic_native)]
    for key in ["PERSON", "PLACE", "DYNASTY", "DEITY", "TEXT", "DATE", "ASTRO"]:
        if key in groups:
            items = ", ".join(e["lemma"] if key != "DATE" else e["text"] for e in groups[key])
            summary.append(t[key].format(items=items))
    simple = sentences(modernise(text, entities))
    glossary = []
    seen = set()
    for e in entities:
        if e["lemma"] in seen or not e.get("meaning"):
            continue
        seen.add(e["lemma"])
        glossary.append({"word": e["text"], "meaning": e["meaning"], "modern": e.get("modern", "")})
    result = {"summary": summary, "simplified": simple, "glossary": glossary,
              "headings": {"summary": t["summary"], "simple": t["simple"], "gloss": t["gloss"]},
              "llm": None}
    if use_llm:
        result["llm"] = _paraphrase(text, lang)
    return result


def _paraphrase(text, lang):
    """Optional: ask Gemini for a fluent same-language paraphrase."""
    from .llm import LLMError, gemini
    lang_name = LANG_NAME[lang]
    prompt = (f"Explain the following ancient {lang_name} passage in simple, modern {lang_name}. "
              f"Reply ONLY in {lang_name}, in 2-4 short sentences.\n\n{text}")
    try:
        return gemini(prompt, temperature=0.3)
    except LLMError as exc:
        return f"[LLM unavailable: {exc}]"
