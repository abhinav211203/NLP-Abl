"""Flask web interface:  python app.py  ->  http://127.0.0.1:5050"""
import base64
import io
import os

from flask import Flask, render_template, request, send_from_directory
from PIL import Image

from ami import analyze_image, analyze_text
from ami.ocr import tesseract_available
from ami.script import LANG_NAME, detect_language

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024
COLORS = {"PERSON": "#c22f2a", "PLACE": "#1d7348", "DYNASTY": "#7b3a8c", "DEITY": "#a85a00",
          "TEXT": "#27348b", "TITLE": "#5a5f73", "ERA": "#0f6f78", "DATE": "#0f6f78",
          "ASTRO": "#3560b0", "ARCHAIC": "#a3265f"}
SAMPLE_DIR = os.path.join(app.root_path, "samples")
SAMPLE_TITLES = {
    "hi_doha": "Doha by Kabir", "hi_vaidya": "Health advice", "hi_daan": "Village grant",
    "bho_nirgun": "Nirgun song", "bho_baid": "Herbal remedy", "bho_lagan": "Tax waiver",
    "mai_vidyapati": "Vidyapati's Ganga song", "mai_grahan": "Eclipses", "mai_shilalekh": "Stone inscription",
}
# {"Hindi": [("hi_doha.png", "Doha by Kabir"), ...], "Bhojpuri": ...}
SAMPLES = {LANG_NAME[lang]: [(f"{name}.png", title) for name, title in SAMPLE_TITLES.items()
                             if name.split("_")[0] == lang] for lang in LANG_NAME}


def highlight(text, ents):
    out, pos = [], 0
    from markupsafe import escape
    for e in ents:
        out.append(str(escape(text[pos:e["start"]])))
        title = escape(f"{e['type']}: {e['meaning']}" + (f" → {e['modern']}" if e.get("modern") else ""))
        out.append(f'<mark style="--c:{COLORS[e["type"]]}" title="{title}">{escape(text[e["start"]:e["end"]])}'
                   f'<sub>{e["type"].lower()}</sub></mark>')
        pos = e["end"]
    out.append(str(escape(text[pos:])))
    return "".join(out).replace("\n", "<br>")


@app.route("/samples/<path:name>")
def sample_image(name):
    return send_from_directory(SAMPLE_DIR, name)


@app.route("/", methods=["GET", "POST"])
def index():
    result = img_b64 = error = None
    form = {"lang": "auto", "text": "", "llm": False, "en": True, "sample": "", "source": "sample"}
    if request.method == "POST":
        form = {"lang": request.form.get("lang", "auto"), "text": request.form.get("text", ""),
                "llm": bool(request.form.get("llm")), "en": bool(request.form.get("en")),
                "sample": request.form.get("sample", ""), "source": request.form.get("source", "sample")}
        try:
            # Use only the input the user has open, whatever the other two contain.
            f, raw = request.files.get("image"), None
            if form["source"] == "upload" and f and f.filename:
                raw = f.read()
            elif form["source"] == "sample" and form["sample"]:
                with open(os.path.join(SAMPLE_DIR, os.path.basename(form["sample"])), "rb") as file:
                    raw = file.read()
            if raw:
                img = Image.open(io.BytesIO(raw))
                img_b64 = base64.b64encode(raw).decode()
                result = analyze_image(img, form["lang"], form["llm"], translate=form["en"])
            elif form["source"] == "text" and form["text"].strip() and not detect_language(form["text"]):
                error = "This text has no Devanagari letters. Type Hindi, Bhojpuri or Maithili in Devanagari."
            elif form["source"] == "text" and form["text"].strip():
                result = analyze_text(form["text"], form["lang"], form["llm"], translate=form["en"])
            else:
                error = {"upload": "Choose an image file first.", "text": "Type or paste some text first."}.get(
                    form["source"], "Pick a sample first.")
        except Exception as exc:  # show errors in the page, not a stack trace
            error = f"{type(exc).__name__}: {exc}"
    marked = highlight(result["text"], result["entities"]) if result else None
    return render_template("index.html", result=result, marked=marked, img=img_b64, error=error,
                           form=form, colors=COLORS, samples=SAMPLES, languages=LANG_NAME, tess=tesseract_available())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
