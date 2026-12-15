"""ABL-1 and ABL-2 reports for the Hindi / Bhojpuri / Maithili version.

  python docs/reports/devanagari_reports.py

Numbers are read from eval/results.json (python evaluate.py). Output and figures go to
docs/reports/hindi_bhojpuri_maithili/. Change STUDENTS below to put real names on the cover.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, ROOT, os.path.join(ROOT, "scripts")]
from ablkit import Doc, build  # noqa: E402

OUT = os.path.join(HERE, "hindi_bhojpuri_maithili")
FIG = os.path.join(OUT, "figures")
DL = os.path.expanduser("~/Downloads")
T1 = os.path.join(DL, "ABL-1_Report_Format.docx")
T2 = os.path.join(DL, "ABL-2_Report_Format.docx")
TITLE = "Ancient Manuscript Intelligence System for Hindi, Bhojpuri and Maithili"

# Sample names. Replace them, and XXX, with the real names and USNs before submitting.
STUDENTS = [("Aarav Sharma", "1SI23CSXXX"), ("Priya Verma", "1SI23CSXXX"), ("Rohan Gupta", "1SI23CSXXX")]

R = json.load(open(os.path.join(ROOT, "eval", "results.json"), encoding="utf-8"))
C, OCR, NER, LID = R["classifier"], R["ocr"], R["ner"], R["langid"]
LANGS = [("hi", "Hindi"), ("bho", "Bhojpuri"), ("mai", "Maithili")]
SAMPLES = {"hi_doha": "Hindi – doha", "hi_vaidya": "Hindi – health advice", "hi_daan": "Hindi – village grant",
           "bho_nirgun": "Bhojpuri – nirgun song", "bho_baid": "Bhojpuri – herbal remedy", "bho_lagan": "Bhojpuri – tax waiver",
           "mai_vidyapati": "Maithili – Vidyapati song", "mai_grahan": "Maithili – eclipses", "mai_shilalekh": "Maithili – stone inscription"}
# Median of 4 runs of analyze_image on the test machine, in seconds, without Gemini.
TIMING = {"bho_baid": .12, "bho_lagan": .12, "bho_nirgun": .09, "hi_daan": .10, "hi_doha": .11, "hi_vaidya": .12,
          "mai_grahan": .10, "mai_shilalekh": .10, "mai_vidyapati": .12}


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


LIT = [
    ("An Overview of the Tesseract OCR Engine", "2007", "R. Smith", "https://doi.org/10.1109/ICDAR.2007.4376991",
     "Designed first for printed Latin text. Results on damaged Indic pages depend heavily on image quality."),
    ("Adaptive Document Image Binarization", "2000", "J. Sauvola, M. Pietikäinen", "https://doi.org/10.1016/S0031-3203(99)00055-2",
     "Only turns the page black and white. Window size and k must be tuned."),
    ("A Threshold Selection Method from Gray-Level Histograms", "1979", "N. Otsu", "https://doi.org/10.1109/TSMC.1979.4310076",
     "One threshold for the whole page fails on stains and uneven light."),
    ("An End-to-End Trainable Neural Network for Image-based Sequence Recognition (CRNN)", "2015", "B. Shi, X. Bai, C. Yao",
     "https://arxiv.org/abs/1507.05717", "Needs many labelled line images. Stops at text and does not explain the content."),
    ("Automatic Identification of Closely-related Indian Languages: Resources and Experiments", "2018", "R. Kumar et al.",
     "https://arxiv.org/abs/1803.09405", "Covers Awadhi, Bhojpuri, Braj, Hindi and Magahi, but not Maithili. Works on typed text only."),
    ("Language Identification and Morphosyntactic Tagging: The Second VarDial Evaluation Campaign", "2018", "M. Zampieri et al.",
     "https://aclanthology.org/W18-3901/", "Its Indo-Aryan task has no Maithili, and stops at naming the language."),
    ("Linguistic Resources for Bhojpuri, Magahi and Maithili: Statistics about them, their Similarity Estimates, and "
     "Baselines for Three Applications", "2020", "R. K. Mundotiya et al.", "https://arxiv.org/abs/2004.13945",
     "Gives corpora and baselines for modern typed text. No manuscript images, topics or explanation."),
    ("Development of a Dataset and a Deep Learning Baseline Named Entity Recognizer for Three Low Resource Languages: "
     "Bhojpuri, Maithili and Magahi", "2020", "R. K. Mundotiya et al.", "https://arxiv.org/abs/2009.06451",
     "Needs a large annotated corpus to train. Built to support translation, not historical texts."),
    ("IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual Language Models for Indian "
     "Languages", "2020", "D. Kakwani et al.", "https://aclanthology.org/2020.findings-emnlp.445/",
     "Covers Hindi but not Bhojpuri or Maithili."),
    ("MuRIL: Multilingual Representations for Indian Languages", "2021", "S. Khanuja et al.", "https://arxiv.org/abs/2103.10730",
     "Large model, slow without a GPU. Bhojpuri and Maithili are not among its languages."),
    ("Naamapadam: A Large-Scale Named Entity Annotated Data for Indic Languages", "2023", "A. Mhaske et al.",
     "https://aclanthology.org/2023.acl-long.582/",
     "Only person, location and organisation. No Bhojpuri or Maithili."),
    ("IndicTrans2: Towards High-Quality and Accessible Machine Translation Models for all 22 Scheduled Indian Languages",
     "2023", "J. Gala et al.", "https://arxiv.org/abs/2305.16307",
     "Covers Maithili but not Bhojpuri. Translates, but does not explain old words in the same language."),
    ("Exploring Neural Text Simplification Models", "2017", "S. Nisioi, S. Štajner, S. P. Ponzetto, L. P. Dinu",
     "https://aclanthology.org/P17-2014/", "Needs large pairs of difficult and simple English sentences."),
    ("Machine Learning in Automated Text Categorization", "2002", "F. Sebastiani", "https://doi.org/10.1145/505282.505283",
     "General survey. Does not deal with very small training sets."),
]


def references(D, items):
    for i, (t, y, a, link, _) in items:
        D.p(f"[{i}] {a}, “{t},” {y}. {link}", align="left", after=80, line=300, size=22,
            ind='<w:ind w:left="567" w:hanging="567"/>')


# ====================================================================== ABL-1
def abl1():
    D = Doc()
    D.h1("Abstract")
    D.body(
        "Old texts in Hindi, Bhojpuri and Maithili are often available only as page images. Such images cannot be "
        "searched, and many of their words are no longer in everyday use. This project builds an Ancient Manuscript "
        "Intelligence System that takes a page image or typed text in the Devanagari script and explains it. The image is "
        "cleaned and read with the Tesseract OCR engine. Because the three languages share one script, the system then "
        "decides which language it is by counting small words and word endings that are typical of each one. A dictionary "
        "with word-ending rules finds people, places, dynasties, deities, texts, dates and old words. This matters most in "
        "Maithili, where case endings are joined to the word. Character n-gram TF-IDF features with a linear SVM sort the "
        "text into five topics: religion, medicine, astronomy, literature and inscriptions. Finally, the system writes a "
        "short summary in the same language and puts a simpler word in brackets after each old word. Except for an optional "
        "translation feature, everything runs on a normal laptop without a GPU or an internet connection.")
    D.p("**Keywords:** Hindi, Bhojpuri, Maithili, Devanagari, OCR, language identification, named entity recognition, "
        "text classification, low-resource NLP.", after=120)

    D.h1("Literature Survey")
    D.table(["Sl. No", "Name of the Research Paper", "Year", "Author", "Research paper Link", "Drawbacks"],
            [(str(i), *r) for i, r in enumerate(LIT, 1)], [560, 2200, 650, 1250, 2066, 2300], size=18)

    D.h1("Limitations of the Existing Works")
    D.numbered([
        ("**Each work solves one step:**", [
            "OCR systems [1], [4] stop at plain text, and language identification systems [5], [6] stop at the name of the language.",
            "A reader has to join several tools by hand to get from a page image to its meaning."]),
        ("**Bhojpuri and Maithili are often left out:**", [
            "Large Indian-language resources [9], [10], [11] include Hindi but not Bhojpuri or Maithili.",
            "Tesseract has no Bhojpuri model."]),
        ("**Damaged pages are hard to read:**", [
            "One global threshold [3] fails on stained or unevenly lit pages, and OCR mistakes affect every later step."]),
        ("**Historical names are missing:**", [
            "Common entity sets [11] have only person, location and organisation. They have no dynasty, deity, old text or era.",
            "A plain dictionary lookup misses Maithili words such as मिथिलाक (of Mithila) and रामसँ (from Ram)."]),
        ("**Large data and hardware needs:**", [
            "Neural models for entities and simplification [8], [13] need large labelled data, which a student project does not have."]),
    ])

    D.h1("Novelty of the Proposed Work")
    D.numbered([
        ("**One pipeline for three related languages:**", [
            "Page image → text → language → names and old words → topic → explanation.",
            "It is available as a web page, a command-line tool and JSON output."]),
        ("**Simple language identification that can be explained:**", [
            "The system counts typical words and endings, for example है (Hindi), बा and भइल (Bhojpuri), अछि and भेल (Maithili).",
            "Anyone can see why a language was chosen. No training is needed."]),
        ("**Historical entity types with word-ending rules:**", [
            "Types include DYNASTY, DEITY, TEXT, ERA, DATE, TITLE, ASTRO and ARCHAIC.",
            "Each language has its own list of endings, so सीताक is matched to सीता, but आराम (rest) is not matched to आरा (a town)."]),
        ("**Explanation in the same language:**", [
            "Old words stay in the text and get a simpler word in brackets, for example बेआधि (बीमारी) and भेषज (दवा)."]),
        ("**Light and mostly offline:**", [
            "No GPU is used. Only the optional English translation and rewriting need the internet (Google Gemini)."]),
    ])

    D.h1("Problem Statement")
    D.body(
        "Old Hindi, Bhojpuri and Maithili texts are hard to use when they exist only as images. They cannot be searched or "
        "sorted by subject, and modern readers may not know many of the words. Bhojpuri and Maithili also have far fewer "
        "language tools than Hindi.")
    D.body(
        "The three languages are written in the same script, so the script alone does not show which language a page is in. "
        "Choosing the wrong language means using the wrong dictionary and the wrong word endings.")
    D.body(
        "This project designs and implements a system that takes a Devanagari page image or typed text and automatically "
        "(i) reads the text, (ii) decides whether it is Hindi, Bhojpuri or Maithili, (iii) finds historical names and old "
        "words, (iv) finds the topic, and (v) explains the text in the same language.")
    D.body(
        "**Scope:** clear, printed-style Devanagari text. Handwriting and the older Kaithi and Tirhuta scripts are outside "
        "the scope of this work.")

    D.h1("Objectives")
    D.numbered([
        "To clean page images and extract Devanagari text with OCR.",
        "To identify whether the text is Hindi, Bhojpuri or Maithili.",
        "To find historical people, places, dynasties, deities, texts, dates, titles, astronomical terms and old words.",
        "To classify the text into five topics: religion, medicine, astronomy, literature and inscriptions.",
        "To write a short explanation in the same language, with simpler words for old ones.",
        "To provide a web page and a command-line tool, and to measure each module with character error rate, accuracy, precision, recall and F1-score.",
    ])

    D.h1("Proposed Design")
    D.numbered([
        ("**Input and Presentation Layer (Flask web page and command line):**", [
            "The user picks a sample, uploads an image or types text. The result page shows the image, text, language, topic, names and explanation."]),
        ("**Image Pre-processing Layer (Pillow and NumPy):**", [
            "Grayscale, enlarge to 1600 px wide, 3×3 median filter, flatten the background, then Sauvola black-and-white conversion."]),
        ("**OCR Layer (Tesseract 5):**", [
            "One Devanagari model reads all three languages."]),
        ("**Language Identification Layer:**", [
            "Cleans the Unicode text, counts the typical words and endings of each language and picks the highest count. Hindi is used if there is a tie."]),
        ("**Names and Topic Layer (dictionary rules and scikit-learn):**", [
            "Looks up each word, with or without a known ending, in the dictionary of that language.",
            "Finds the topic with character 2–5-gram TF-IDF and a linear SVM."]),
        ("**Explanation Layer:**", [
            "Fills sentence templates in the same language and adds simpler words in brackets. English translation is optional."]),
    ])
    D.flow([
        ("INPUT AND PRESENTATION LAYER", "(Web page, command line – sample, image or typed text)"),
        ("IMAGE PRE-PROCESSING LAYER", "(Grayscale, enlarge, median filter, flatten, Sauvola)"),
        ("OCR LAYER", "(Tesseract 5 with one Devanagari model)"),
        ("LANGUAGE IDENTIFICATION LAYER", "(Typical words and endings – Hindi, Bhojpuri or Maithili)"),
        ("NAMES AND TOPIC LAYER", "(Dictionary with endings, character TF-IDF and SVM)"),
        ("EXPLANATION LAYER", "(Summary and simpler words in the same language)"),
    ])
    D.caption("Figure 1: Layers of the Ancient Manuscript Intelligence System")

    D.h1("References")
    references(D, enumerate(LIT, 1))
    return D


# ====================================================================== ABL-2
def abl2():
    D = Doc()
    D.h1("Software and Hardware Environment Used for Implementation")
    D.h2("Hardware Requirements:")
    D.numbered([
        "**Processor:** Any 64-bit multi-core CPU. No GPU is used.",
        "**Memory and storage:** 4 GB RAM and about 500 MB of disk space should be enough.",
        "**Input device:** A phone camera or scanner for page images.",
        "**Test machine for the results in this report:** Apple M4 laptop, 16 GB RAM, macOS.",
    ], letters=False)
    D.h2("Software and Tech Stack:")
    D.numbered([
        "**Language:** Python 3.13.",
        "**OCR:** Tesseract 5.5 with the 'san' (Sanskrit, Devanagari) model. It knows the script but not the words of these three languages.",
        "**Image processing:** Pillow 12 and NumPy 2.",
        "**Machine learning:** scikit-learn 1.8 (TfidfVectorizer, LinearSVC, CalibratedClassifierCV, MultinomialNB).",
        "**Interface and testing:** Flask 3 web page, command-line tool, pytest, Matplotlib for figures, Pango to draw the test pages.",
        "**Optional:** Google Gemini for English translation and rewriting. It was not evaluated in this report.",
    ], letters=False)

    D.h1("Any Exposure to New Tools, If So Mention")
    D.body("The project uses these tools and methods:")
    D.numbered([
        "**Tesseract OCR:** choosing a language model and page mode, and reading the confidence of each word.",
        "**Image cleaning in NumPy:** Sauvola and Otsu thresholds written from their formulas and compared by character error rate.",
        "**Unicode for Devanagari:** normalisation, vowel signs and hidden joiner characters in OCR output.",
        "**scikit-learn:** character TF-IDF features, a calibrated linear SVM and cross-validation on a small dataset.",
        "**Flask and Pango:** a web page that highlights names in the text, and correctly drawn Devanagari test pages.",
    ], letters=False)

    D.h1("Pseudocode for the Modules Implemented")
    D.h2("Algorithm 1: Image Cleaning and OCR")
    D.code([
        "INPUT : page image I          OUTPUT: text, confidence",
        "",
        "g = Grayscale(I);  IF width(g) < 1600: enlarge g to width 1600",
        "g = MedianFilter(g, 3x3)",
        "flat = AutoContrast(g / GaussianBlur(g, sigma = 25) * 255)      // remove stains",
        "m, s = local mean and standard deviation of flat in a 31x31 window",
        "B = WHITE where flat > m * (1 + 0.2 * (s / 128 - 1)), else BLACK   // Sauvola",
        "words, confs = Tesseract(B, Devanagari model, page mode 6)",
        "RETURN Normalize(JOIN(words)), MEAN(confs)",
    ])
    D.h2("Algorithm 2: Language Identification")
    D.code([
        "INPUT : text          OUTPUT: hi, bho or mai",
        "",
        "IF text has no Devanagari letters: RETURN none",
        "score = {hi: 0, bho: 0, mai: 0}",
        "FOR each word w IN text, FOR each language L:",
        "    IF w IN typical_words[L]:          score[L] += 1     // है, बा, अछि ...",
        "    IF w ends with typical_endings[L]: score[L] += 1     // as in करेला, करैत ...",
        "RETURN language with the highest score                   // Hindi if there is a tie",
    ])
    D.h2("Algorithm 3: Names and Old Words")
    D.code([
        "INPUT : text, language L, dictionary D[L]      OUTPUT: list of (words, type, meaning)",
        "",
        "found = every dictionary name of two or more words that occurs in text",
        "FOR each word w IN text, FOR each single-word entry f IN D[L]:",
        "    IF w == f + e for an ending e IN endings[L] (e may be empty): add (w, type of f)",
        "                                       // mai endings: क, केँ, मे, सँ, पर ...",
        "FOR each pair of neighbouring words (a, b):",
        "    IF a is an ERA word AND b is a number: add (a b, DATE)          // संवत १९१४",
        "RETURN the longest matches that do not overlap",
    ])
    D.h2("Algorithm 4: Topic Classification")
    D.code([
        "TRAIN: FOR each language L (40 texts, 8 per topic):",
        "    model[L] = TF-IDF(character 2-5 grams) -> calibrated LinearSVC;  fit and save",
        "USE  : p = model[L].predict_proba(text);  RETURN topics sorted by p",
    ])
    D.h2("Algorithm 5: Explanation in the Same Language")
    D.code([
        "summary = [ topic sentence of language L ]",
        "FOR each type IN [PERSON, PLACE, DYNASTY, DEITY, TEXT, DATE, ASTRO]:",
        "    IF found: add the sentence for that type with the names",
        "FOR each old word, from the end of the text to the start:",
        "    insert its simpler word in brackets after it",
        "RETURN summary, text with simpler words, word meanings",
    ])

    m = OCR["mean_cer_aged"]
    fresh = LID["fresh"]
    right = fresh["n"] - len(fresh["wrong"])
    D.h1("Experimental Results")
    D.p("**Objective:** To measure each module separately and compare it with a standard method.")
    D.h2("Test data")
    D.numbered([
        "**Pages:** 9 page images, 3 per language. They were drawn by computer and then aged with stains, faded ink, blur and a small tilt. They are not photos of real manuscripts.",
        "**Topic texts:** 120 short texts, 40 per language and 8 per topic. A few are traditional verses. The rest, including the royal grants, were written for this project with an AI assistant and are not historical records.",
        f"**Names:** 21 sentences, 7 per language, with {NER['all']['tp'] + NER['all']['fn']} marked names. They are not part of the topic texts.",
        f"**Language identification:** {fresh['n']} sentences, 6 per language, written after the word lists were final.",
    ], letters=False)
    D.body("The test data is small and was made for this project, so the numbers below are first estimates.")

    D.h2("Comparison with Existing Methods:")
    D.numbered([
        f"**Image cleaning:** Sauvola gives {pct(m['sauvola'])} character error, better than Otsu [3] at {pct(m['otsu'])}. Keeping the page in grayscale was slightly better than both, at {pct(m['none'])}.",
        "**Topic classification:** character TF-IDF with SVM is better than word TF-IDF with Naive Bayes, a standard baseline [14], in all three languages (Table 3).",
        "**Names:** the results are not directly comparable with [8] or [11], because those works use other data and other entity types.",
    ], letters=False)
    rows = [(SAMPLES[r["sample"]], pct(r["none"]), pct(r["otsu"]), pct(r["sauvola"]), f"{TIMING[r['sample']]:.2f} s")
            for key in SAMPLES for r in OCR["rows"] if r["image"] == "aged" and r["sample"] == key]
    rows.append(("**Mean**", f"**{pct(m['none'])}**", f"**{pct(m['otsu'])}**", f"**{pct(m['sauvola'])}**", f"**{sum(TIMING.values()) / 9:.2f} s**"))
    D.caption("Table 1: Character error rate on aged pages (lower is better) and time for the full pipeline")
    D.table(["Page", "Grayscale", "Otsu", "Sauvola (used)", "Time"], rows, [3226, 1450, 1450, 1500, 1400], size=19)
    D.body("The model often misreads the letter इ, the nasal sign in words like गाँव, and the word अछि. These are common in Bhojpuri and Maithili. The language was still "
           "identified correctly on all 9 pages.")

    D.caption("Table 2: Language identification on typed text")
    D.table(["Test set", "Sentences", "Accuracy"], [
        ("New sentences, not used while building the word lists", str(fresh["n"]), f"**{pct(fresh['accuracy'])}**"),
        ("Topic texts, seen while building the word lists", str(LID["corpus"]["n"]), pct(LID["corpus"]["accuracy"])),
    ], [5426, 1600, 2000], size=19)
    D.body(f"The fair result is the first row: {right} of {fresh['n']} correct. Two mistakes are short sentences with no "
           "typical word, such as काल्ह बाजार बंद रही, where the system falls back to Hindi. The third is a Hindi sentence "
           "with हो, a word the system counts as Bhojpuri although Hindi uses it too.")

    D.caption("Table 3: Topic classification, 4-fold cross-validation (40 texts per language)")
    D.table(["Language", "Word TF-IDF + Naive Bayes", "Character TF-IDF + SVM (proposed)", "Macro F1 (proposed)"],
            [(n, pct(C[k]["word_tfidf_nb_baseline_accuracy"]), pct(C[k]["char_ngram_svm_accuracy"]), f"{C[k]['macro_f1']:.2f}")
             for k, n in LANGS], [1800, 2500, 2700, 2026], size=19)
    D.caption("Table 4: F1-score of the proposed classifier for each topic")
    D.table(["Topic", *[n for _, n in LANGS]],
            [(lab.title(), *[f"{C[k]['per_class_f1'][lab]:.2f}" for k, _ in LANGS]) for lab in C["hi"]["labels"]],
            [3326, 1900, 1900, 1900], size=19)
    D.body("Inscriptions are easiest because words such as लगान and दान are common in them. Hindi literature was never "
           "recognised correctly. A likely reason is that its couplets look like the religious couplets, and there are only 8 examples per topic. "
           "Random guessing would give 20% accuracy.")

    D.caption("Table 5: Names found in 21 test sentences")
    D.table(["Language", "Precision", "Recall", "F1-score", "Correct / wrong / missed"], [
        (n, f"{NER[k]['precision']:.2f}", f"{NER[k]['recall']:.2f}", f"{NER[k]['f1']:.2f}",
         f"{NER[k]['tp']} / {NER[k]['fp']} / {NER[k]['fn']}") for k, n in [*LANGS, ("all", "Overall")]],
        [1900, 1500, 1500, 1500, 2626], size=19)
    D.body(f"No wrong names were reported. All {NER['all']['fn']} missed names, such as केशवदास, लोरिक and नान्यदेव, are "
           "not in the dictionary. Adding more names would improve recall.")

    D.h2("Results Obtained:")
    D.numbered([
        f"**OCR:** {pct(m['sauvola'])} average character error on aged pages.",
        f"**Language:** {pct(fresh['accuracy'])} on new sentences.",
        f"**Topic:** {', '.join(pct(C[k]['char_ngram_svm_accuracy']) + ' (' + n + ')' for k, n in LANGS)}.",
        f"**Names:** precision {NER['all']['precision']:.2f}, recall {NER['all']['recall']:.2f}, F1-score {NER['all']['f1']:.2f}.",
        "**Software tests:** all 9 automatic tests pass.",
    ], letters=False)

    D.h2("Snapshots")
    D.image(os.path.join(FIG, "preprocessing.png"), width_in=5.2)
    D.caption("Figure 1: An aged Hindi page, after Otsu and after Sauvola")
    D.image(os.path.join(FIG, "results.png"), width_in=6.0)
    D.caption("Figure 2: OCR error and topic accuracy")
    D.image(os.path.join(FIG, "home.png"), width_in=6.1)
    D.caption("Figure 3: Start page with the nine samples")
    D.image(os.path.join(FIG, "bhojpuri.png"), width_in=6.1)
    D.caption("Figure 4: Result for the Bhojpuri tax waiver page")
    D.image(os.path.join(FIG, "maithili.png"), width_in=6.1)
    D.caption("Figure 5: Result for typed Maithili text, with endings joined to the names")
    D.body("The texts of the nine sample pages are also in the topic training data. Their topic results in the "
           "snapshots are a demonstration, not a test.")

    D.h1("System Execution")
    D.table(["Command", "Purpose"], [
        ("python app.py", "Starts the web page at http://127.0.0.1:5050."),
        ("python cli.py samples/bho_lagan.png", "Analyses a page image in the terminal."),
        ("python cli.py --text \"…\"", "Analyses typed text. Add --json for JSON output."),
        ("python cli.py samples/hi_doha.png --english", "Adds an English translation. Needs a Gemini key and sends the text to Google."),
        ("python evaluate.py", "Runs all measurements and saves them in eval/results.json."),
        ("python -m pytest -q", "Runs the 9 automatic tests."),
    ], [3900, 5126], size=19)
    D.h2("Project layout:")
    D.code([
        "ami/script.py    language identification, Unicode cleaning, sentences and words",
        "ami/ocr.py       image cleaning, Tesseract, character error rate",
        "ami/ner.py       dictionary search with word endings, dates",
        "ami/classify.py  character TF-IDF and SVM, cross-validation",
        "ami/simplify.py  summary and simpler words in the same language",
        "ami/english.py   English summary, optional translation",
        "ami/pipeline.py  joins all modules",
        "ami/data/        dictionaries: Hindi 106, Bhojpuri 106, Maithili 108 entries; 120 texts",
        "app.py cli.py evaluate.py templates/ static/ samples/ eval/ tests/ models/",
    ])

    D.h1("Conclusion & Future Scope")
    D.p("**Conclusion:** The system takes a Devanagari page or typed text, decides whether it is Hindi, Bhojpuri or "
        "Maithili, finds names and old words, suggests a topic and explains the text in the same language. It runs on a "
        f"laptop in about {sum(TIMING.values()) / 9:.1f} seconds per page. Word-ending rules find joined Maithili names "
        "without any training. Character features work better than whole words for topics, but the topic results are still "
        "weak because the training data is very small.")
    D.p("**Limitations:** The test pages are computer-made. The dictionaries and most texts have not yet been checked by "
        "Bhojpuri and Maithili speakers. Other languages in the same script, such as Marathi, are wrongly given one of the "
        "three names.", after=120)
    D.p("**Future Enhancements:**", after=60)
    D.numbered([
        "**Better reading:** try the Hindi Tesseract model, then train a model on Bhojpuri and Maithili text.",
        "**Real manuscripts:** test on photos of real pages and add the Kaithi and Tirhuta scripts.",
        "**More data:** collect checked texts from published sources and the corpora of [7], and compare the language step with [5].",
        "**More names:** grow the dictionaries and compare with a trained entity model [8].",
    ], letters=False)
    D.h2("References")
    used = {3, 5, 7, 8, 11, 14}
    references(D, [(i, r) for i, r in enumerate(LIT, 1) if i in used])
    return D


# ====================================================================== figures
def figures():
    import make_figures as mf
    from app import app
    os.makedirs(FIG, exist_ok=True)
    mf.FIG = FIG
    mf.preprocessing()
    mf.results()
    css = open(os.path.join(ROOT, "static", "style.css"), encoding="utf-8").read()
    client = app.test_client()
    typed = "जनकपुरमे सीताक विवाह रामसँ भेल। ई कथा रामायणमे अछि।"
    shots = [("home", None, 830), ("bhojpuri", {"source": "sample", "sample": "bho_lagan.png", "lang": "auto"}, 900),
             ("maithili", {"source": "text", "text": typed, "lang": "auto"}, 1060)]
    for name, data, height in shots:
        html = (client.post("/", data=data) if data else client.get("/")).get_data(as_text=True)
        html = html.replace('<link rel="stylesheet" href="/static/style.css">', f"<style>{css}</style>")
        html = html.replace('src="/samples/', f'src="file://{ROOT}/samples/')
        if data:  # show only the result
            html = re.sub(r"<form.*?</form>|<header>.*?</header>", "", html, flags=re.S).replace("<main", '<main style="padding-top:24px"')
        page = os.path.join(FIG, f"_{name}.html")
        open(page, "w", encoding="utf-8").write(html)
        subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                        "--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size=1120,{height}",
                        f"--screenshot={os.path.join(FIG, name + '.png')}", "file://" + page],
                       capture_output=True, timeout=60, check=True)
        os.remove(page)


if __name__ == "__main__":
    figures()
    jobs = [
        ("ABL-1", T1, [(s, s) for s in ["Abstract", "Literature Survey", "Limitations of the Existing Works",
                                        "Novelty of the Proposed Work", "Problem Statement", "Objectives", "Proposed Design"]],
         [("References", "References")], abl1),
        ("ABL-2", T2, [("Software and Hardware Environment used for implementation", "Software and Hardware Environment"),
                       ("Any Exposure to the new tool/s? If so mention", "Any Exposure to New Tools"),
                       ("Pseudocode for the modules implemented", "Pseudocode for the Modules"),
                       ("Experimental Results : This include comparison of the results obtained with the results of the existing work and snapshots.", "Experimental Results")],
         [("System Execution", "System Execution"), ("Conclusion & Future Scope", "Conclusion & Future Scope")], abl2),
    ]
    for name, tpl, toc, extra, fn in jobs:
        docx = os.path.join(OUT, f"Ancient_Manuscript_{name}_Report.docx")
        pages, missing, pdf = build(tpl, docx, OUT, TITLE, STUDENTS, toc, extra, fn)
        print(name, pages, "MISSING:" if missing else "", missing or "", "->", pdf)
