"""Language detection and Unicode normalisation for Devanagari text.

Hindi, Bhojpuri and Maithili all use the Devanagari script, so they are told apart by
small everyday words and word endings that are typical of only one of them.
"""
import re
import unicodedata

LANG_NAME = {"hi": "Hindi", "bho": "Bhojpuri", "mai": "Maithili"}

DEVANAGARI = (0x0900, 0x097F)
_ZERO_WIDTH = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d\u00ad"), None)


def _is_devanagari(ch):
    return DEVANAGARI[0] <= ord(ch) <= DEVANAGARI[1]


MARKER_WORDS = {
    "hi": "है हैं था थी थे का की को ने और यह वह नहीं गया गई करे करना चाहिए दिया किया इस",
    "bho": "बा बाड़ें बाड़े बाटे ह हवे हवें भइल गइल कइल रहल रहलें रहे ना एगो केहू एह ओह ई खातिर लोग त जाला होला हो",
    "mai": "अछि छल छथि छलाह भेल गेल कएल जे ई मे केँ सँ नहि एहि ओहि एकटा कऽ कए हे तुअ सभ चाही",
}
MARKER_WORDS = {lang: set(words.split()) for lang, words in MARKER_WORDS.items()}
MARKER_ENDINGS = {
    "bho": re.compile(r".(ेला|ेली|ेलन|लें|इल|वले|वला)$"),
    "mai": re.compile(r".(लनि|ैत|इत|थि|लाह|मे|सँ|केँ|ओल|एल|क)$"),
}


def devanagari_scores(text):
    """Count the marker words and endings of each Devanagari language."""
    scores = {"hi": 0, "bho": 0, "mai": 0}
    for word, _, _ in tokens(normalize(text)):
        for lang in scores:
            scores[lang] += word in MARKER_WORDS[lang]
            if lang in MARKER_ENDINGS:
                scores[lang] += bool(MARKER_ENDINGS[lang].search(word))
    return scores


def detect_language(text):
    """Return 'hi', 'bho' or 'mai', or None if the text has no Devanagari letters.

    If no marker word is found, or there is a tie, Hindi is the default.
    """
    if not any(_is_devanagari(c) for c in text):
        return None
    scores = devanagari_scores(text)
    return max(scores, key=scores.get)  # on a tie the first one, Hindi, wins


def normalize(text):
    """NFC-normalise, strip zero-width marks (Tesseract sometimes adds them), tidy dandas/whitespace."""
    text = unicodedata.normalize("NFC", text).translate(_ZERO_WIDTH)
    text = text.replace("||", "॥").replace("|", "।")
    text = re.sub(r"।\s*।", "॥", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


_SENT_SPLIT = re.compile(r"(?<=[।॥.!?])\s+")


def sentences(text):
    parts = [s.strip() for s in _SENT_SPLIT.split(text.replace("\n", " "))]
    return [s for s in parts if s]


_TOKEN = re.compile(r"[^\s।॥,.;:!?\"'()\[\]{}\-–—]+")


def tokens(text):
    """Yield (token, start, end) over script words."""
    for m in _TOKEN.finditer(text):
        yield m.group(0), m.start(), m.end()
