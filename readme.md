# Ancient Manuscript Intelligence System (Hindi / Bhojpuri / Maithili)

NLP microproject (ABL-1, S7CCSI03). Give it a page image or typed text, and it produces:

1. **Text (OCR):** cleans the image (median filter, background flattening, Sauvola black-and-white) and reads it with Tesseract
2. **Language:** Hindi, Bhojpuri or Maithili. All three use the Devanagari script, so they are told apart by small words and endings (`है` Hindi, `बा` / `भइल` Bhojpuri, `अछि` / `भेल` Maithili)
3. **Names and old words (NER):** looks words up in a dictionary and allows known endings. Maithili joins endings to the word, e.g. `मिथिला` + `क` = "of Mithila"
4. **Topic:** Religion, Medicine, Astronomy, Literature or Inscription, using character TF-IDF (2 to 5 letters) and a linear SVM
5. **Explanation:** a summary and the meaning of old words in the same language, plus an English summary

Optional: a full English translation and a rewrite in simple words, both by Google Gemini. These send the
text to Google and need `GEMINI_API_KEY` in `.env` (see `.env.example`). Everything else runs on this computer.

## Setup
```bash
brew install tesseract            # Ubuntu: sudo apt install tesseract-ocr
pip install -r requirements.txt
```

## Run
```bash
python app.py                                        # web app at http://127.0.0.1:5050
python cli.py samples/hi_daan.png                    # image -> full analysis
python cli.py --text "गाँव के लगान माफ कइल गइल।"         # typed text
python cli.py samples/bho_lagan.png --json
python cli.py samples/mai_vidyapati.png --english    # full translation (Gemini)
```

## Test and evaluate
```bash
python -m pytest -q                 # 9 tests
python evaluate.py                  # all numbers below -> eval/results.json
python scripts/make_samples.py      # make the sample images again (needs pango-view)
python scripts/make_figures.py      # makes figures in docs/figures
```

## Results

| | Hindi | Bhojpuri | Maithili |
|---|---|---|---|
| OCR character error, aged images (3 each) | 6.3% | 6.6% | 5.0% |
| Topic accuracy, 4-fold cross-validation (40 texts each) | 65% | 70% | 57.5% |
| Same, word TF-IDF + Naive Bayes | 47.5% | 52.5% | 47.5% |
| Names: precision / recall (7 sentences each) | 100% / 71% | 100% / 72% | 100% / 71% |

Language detection: **83% on 18 new sentences** (15 right). It gets 97.5% on the 120 corpus texts, but the word
lists were adjusted after looking at mistakes there, so 83% is the fair number. Guessing topics at random gives 20%.

## Where the data comes from

- Most of the 120 texts, all test sentences and all dictionary meanings were **written by an AI assistant (Claude)**
  for this project. The grants and inscriptions are made-up examples, not historical records.
- A few are traditional verses (Kabir, Rahim, Vidyapati, Ghagh), typed from memory and not checked against an edition.
- The sample pages are computer-made images with added stains and blur, not photos of real manuscripts.
- A Bhojpuri and a Maithili speaker should check the wording before this is presented as correct.

## Weaknesses

- **OCR:** Tesseract has no Bhojpuri model, so the Sanskrit Devanagari model (`san`) reads all three languages. It
  knows the letters but not the words, and often misreads `इ`, `ँ` and `अछि`. If `hin.traineddata` is put in
  `models/tessdata/`, it is used instead. On these samples, skipping the black-and-white step was
  slightly better (5.3% error against 6.0%).
- **Scripts:** old Bhojpuri was often written in Kaithi and Maithili in Tirhuta. This project reads only Devanagari.
- **Language:** short sentences without a typical word fall back to Hindi. Any other Devanagari language,
  such as Sanskrit or Marathi, is also given one of these three names.
- **Topic:** only 8 texts per topic. Hindi Literature is never recognised in cross-validation (F1 = 0), because
  its verses look like the Religion verses.
- **Names:** names missing from the dictionary are not found. That is where the lost recall comes from.

## Layout
```
ami/            script.py (language)  ocr.py  ner.py  classify.py  simplify.py  english.py  pipeline.py
ami/data/       lexicon_hi.json  lexicon_bho.json  lexicon_mai.json  corpus.json (120 labelled texts)
app.py cli.py evaluate.py   templates/ static/   samples/   eval/
docs/reports/hindi_bhojpuri_maithili/   new ABL-1 and ABL-2 reports (Word and PDF)
```
