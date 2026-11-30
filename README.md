# tesseract-srp-train

Repository for fine-tuning Tesseract 5 Serbian Cyrillic data.

All commands are executed from repository's main directory.

## Get Serbian training data

```
mkdir tessdata fonts-srb fonts-need-fix fonts
curl https://github.com/tesseract-ocr/tessdata_best/blob/main/srp.traineddata -o tessdata/srp.traineddata
```

## Create Python virtual environment

```
python3 -m venv pyvenv
source pyvenv/bin/activate
pip install -U pip
pip install opencv-python-headless numpy fonttools
```

## Fix Existing Fonts

By "fix" we mean copying Serbian glyphs to places occupied by Russian Cyrillic letters, as `text2data` program does not pass language flag to Pango.

`./bake_serbian_glyphs.py <source_font>.[otf|ttf] <destination_directory>`

This command creates new font file in `destination_directory` named `<source_font>-SRB.[otf|ttf]`.

Verify font names:

`FONTCONFIG_FILE=$PWD/fonts.conf text2image --fonts_dir=$PWD/fonts --list_available_fonts`

You should see in list with copied Serbian Cyrillic italic glyphs containing `SRB`in their names.

## Copy Fonts With Serbian Glyphs To "fonts" Directory

Copy fonts already containing Serbian Cyrillic special letters from `fonts-srb` to `fonts` directory.

## Goal To Train

- **Fine-Tuning Goal**: Multiple fonts, noisy scans, or italic Serbian forms (б, г, д, п, т)
- **Recommended Line Count**: 3,000 - 5,000 lines
- **Iterations (MAX_ITERATIONS)**: ~5,000 - 10,000
- **Notes**: Spread lines evenly across all target fonts and degradation styles (blur, skew, low DPI).

## Key Rules to Avoid Overfitting

- Start from `tessdata_best`
- **Stop on evaluation CER, not training loss**: tesstrain automatically reserves 10% of your lines for evaluation (`RATIO_TRAIN=0.90`). Stop training when the **BCER (Best Character Error Rate)** on the held-out validation set stops improving—typically around **0.1%-0.5% CER** on clean synthetic data.
- Set **samples_per_char** accordingly: Using the script from earlier (84 unique characters, ~55 chars/line), setting `samples_per_char=1300` yields **~2,000 lines** - the sweet spot for most `srp.traineddata` fine-tuning runs.

## Train On New Font Glyphs

```
make training \
  MODEL_NAME=srp_srb \
  START_MODEL=srp \
  TESSDATA=./data \
  GROUND_TRUTH_DIR=./data/srp-ground-truth \
  MAX_ITERATIONS=3000 \
  LEARNING_RATE=0.0001 \
  TARGET_ERROR_RATE=0.01
```
