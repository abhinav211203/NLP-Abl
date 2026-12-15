"""Render synthetic 'aged manuscript' images (Hindi, Bhojpuri, Maithili) for testing OCR.

Text is shaped with Pango (correct conjuncts / vowel signs), then aged with
Pillow: yellowed paper colour, paper grain, ink fading, stains, blur and a
small skew. Ground truth is written next to each image as .txt.
Usage:  python scripts/make_samples.py
"""
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "samples")

SAMPLES = {
    "hi_doha": ("hi", "काल्ह करे सो आज कर, आज करे सो अब।\nपल में परलय होएगी, बहुरि करेगा कब॥"),
    "hi_vaidya": ("hi", "चरक ने लिखा है कि उचित आहार\nऔर नींद से व्याधि दूर रहती है।"),
    "hi_daan": ("hi", "संवत १६४२ में महाराज ने यह गाँव\nदेवालय को दान में दिया। इसका लगान माफ है।"),
    "bho_nirgun": ("bho", "कवन ठगवा नगरिया लूटल हो।\nचंदन काठ के बनल खटोला, ता पर दुलहिन सूतल हो॥"),
    "bho_baid": ("bho", "हर्रे, बहेरा आ आँवला के चूरन\nपेट के बेआधि दूर करेला।"),
    "bho_lagan": ("bho", "संवत १९१४ में महाराज के हुकुम से\nगाँव के लगान माफ कइल गइल।"),
    "mai_vidyapati": ("mai", "बड़ सुख सार पाओल तुअ तीरे।\nछाड़इत निकट नयन बह नीरे॥"),
    "mai_grahan": ("mai", "पूर्णिमा दिन चन्द्र ग्रहण आ अमावस्या दिन\nसूर्य ग्रहण लगैत अछि।"),
    "mai_shilalekh": ("mai", "राजाक आज्ञासँ ई शिलालेख खोदल गेल।\nएकरा केओ नहि मेटाबए।"),
}
FONT = "Devanagari Sangam MN 30"


def render(text, font, path):
    subprocess.run(["pango-view", "--no-display", f"--font={font}", "--margin=40",
                    "--background=white", "--foreground=black", "-q",
                    f"--text={text}", f"--output={path}"], check=True)


def age(img, seed):
    rng = np.random.default_rng(seed)
    g = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    h, w = g.shape
    ink = 1 - g
    ink *= rng.uniform(0.75, 0.95, size=ink.shape) * 0.9  # faded, uneven ink
    # low-frequency stains
    stain = Image.fromarray((rng.random((h // 40 + 2, w // 40 + 2)) * 255).astype(np.uint8))
    stain = np.asarray(stain.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(20))) / 255.0
    paper = np.stack([0.93, 0.84, 0.62])[None, None, :] * (0.82 + 0.18 * stain[..., None])
    paper += rng.normal(0, 0.025, size=(h, w, 1))  # grain
    inkc = np.array([0.20, 0.12, 0.06])
    rgb = paper * (1 - ink[..., None]) + inkc * ink[..., None]
    out = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    out = out.filter(ImageFilter.GaussianBlur(0.7))
    return out.rotate(random.Random(seed).uniform(-1.5, 1.5), expand=True, fillcolor=(205, 180, 130))


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, (name, (lang, text)) in enumerate(SAMPLES.items()):
        clean = os.path.join(OUT, f"{name}_clean.png")
        render(text, FONT, clean)
        age(Image.open(clean), seed=i).save(os.path.join(OUT, f"{name}.png"))
        with open(os.path.join(OUT, f"{name}.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print("wrote", name, file=sys.stderr)


if __name__ == "__main__":
    main()
