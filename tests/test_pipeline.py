"""Run with:  python -m pytest -q   (or  python tests/test_pipeline.py)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ami import analyze_text  # noqa: E402
from ami.ner import extract_entities  # noqa: E402
from ami.ocr import cer, tesseract_available  # noqa: E402
from ami.script import detect_language, normalize  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_language_detection():
    assert detect_language("यह गाँव देवालय को दान में दिया गया है।") == "hi"
    assert detect_language("गाँव के लगान माफ कइल गइल बा।") == "bho"
    assert detect_language("ई गाम देवालयकेँ दान देल गेल अछि।") == "mai"
    assert detect_language("hello") is None


def test_normalize_strips_zwnj_and_pipes():
    assert normalize("राम\u200c") == "राम"
    assert normalize("राम || सीता |") == "राम ॥ सीता ।"


def _found(text, lang):
    return {(e["lemma"], e["type"]) for e in extract_entities(text, lang)}


def test_bhojpuri_entities_and_date():
    ents = _found("संवत १९१४ में बाबू कुँवर सिंह जगदीशपुर से आरा गइलें।", "bho")
    assert {("कुँवर सिंह", "PERSON"), ("जगदीशपुर", "PLACE"), ("आरा", "PLACE"), ("संवत", "DATE")} <= ents


def test_maithili_joined_case_endings():
    ents = _found("जनकपुरमे सीताक विवाह रामसँ भेल।", "mai")
    assert {("जनकपुर", "PLACE"), ("सीता", "DEITY"), ("राम", "DEITY")} <= ents


def test_short_names_do_not_match_inside_other_words():
    # आराम (rest) is not the town आरा, and रामू is not the god राम
    assert _found("रामू आराम करता है।", "hi") == set()


def test_full_pipeline_same_language_explanation():
    for lang, text, topic, gloss, start in [
        ("hi", "वैद्य ने कहा कि यह भेषज पेट के रोग दूर करता है।", "MEDICINE", "(दवा)", "यह लेख"),
        ("bho", "बैद जी कहलें कि ई चूरन पेट के बेआधि दूर करेला।", "MEDICINE", "(बीमारी)", "ई लेख"),
        ("mai", "ई औषध पेटक व्याधि दूर करैत अछि।", "MEDICINE", "(बीमारी)", "ई लेख"),
    ]:
        r = analyze_text(text)
        assert r["lang"] == lang
        assert r["topic"]["label"] == topic
        assert gloss in r["explanation"]["simplified"][0]
        assert r["explanation"]["summary"][0].startswith(start)


def test_cer():
    assert cer("abc", "abc") == 0
    assert abs(cer("abcd", "abxd") - 0.25) < 1e-9


def test_ocr_on_aged_sample():
    if not tesseract_available():
        return
    from ami import analyze_image
    r = analyze_image(os.path.join(ROOT, "samples", "hi_doha.png"))
    ref = normalize(open(os.path.join(ROOT, "samples", "hi_doha.txt"), encoding="utf-8").read())
    assert r["lang"] == "hi"
    assert cer(ref, r["text"]) < 0.10


def test_web_page_uses_only_the_open_input():
    from app import app
    web = app.test_client()
    assert web.get("/").status_code == 200
    assert web.get("/samples/hi_doha.png").status_code == 200
    # a sample is still selected, but the user switched to typed text
    page = web.post("/", data={"source": "text", "sample": "hi_doha.png", "lang": "auto",
                               "text": "गाँव के लगान माफ कइल गइल बा।"}).get_data(as_text=True)
    assert "<dd>Bhojpuri</dd>" in page
    assert "no Devanagari letters" in web.post("/", data={"source": "text", "text": "hello"}).get_data(as_text=True)
    assert "Type or paste some text first." in web.post("/", data={"source": "text"}).get_data(as_text=True)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
