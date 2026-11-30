#!/usr/bin/env python3

import os
import random
import subprocess
import cv2
import numpy as np

CORPUS_FILE = "./data/srp_ocr_training.txt"
FONTS_DIR = "./fonts"
OUTPUT_DIR = "./data/srp-ground-truth"
MAX_LINES = 3000
DPI       = 300
LANG_CODE = "srp"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# FONTS = [
#     os.path.splitext(f)[0]
#     for f in os.listdir(FONTS_DIR)
#     if f.lower().endswith((".ttf", ".otf",))
# ]
# # Point sizes to generate
# FONT_SIZES = [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36]

FONTS = ["AdwaitaMono-BoldItalic-SRB"]
FONT_SIZES = [14]

print(f"{len(FONTS)*len(FONT_SIZES)} lines will be generated")

def apply_scan_degradation(img_path):
    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return

    h, w = img.shape

    # 1. Slight random rotation/skew (-1.2 to +1.2 degrees)
    angle = random.uniform(-1.2, 1.2)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    img = cv2.warpAffine(
        img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )

    # 2. Random Gaussian blur (simulates scanner out-of-focus)
    if random.random() < 0.6:
        ksize = random.choice([3, 5])
        img = cv2.GaussianBlur(img, (ksize, ksize), 0)

    # 3. Morphological erosion/dilation (simulates ink bleed or faint toner)
    if random.random() < 0.5:
        kernel = np.ones((2, 2), np.uint8)
        if random.random() < 0.5:
            img = cv2.erode(img, kernel, iterations=1)  # Thicker/bleeding ink
        else:
            img = cv2.dilate(img, kernel, iterations=1)  # Thinner/faint ink

    # 4. Salt-and-pepper scanner dust + Gaussian noise
    noise = np.random.normal(0, random.uniform(3, 12), img.shape)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)

    # 5. Uneven contrast / brightness shift
    alpha = random.uniform(0.85, 1.15)  # Contrast
    beta = random.randint(-15, 15)      # Brightness
    img = cv2.convertScaleAbs(img, alpha=alpha, beta=beta)

    cv2.imwrite(img_path, img)


def generate_data():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not os.path.exists(CORPUS_FILE):
        raise FileNotFoundError(
            f"Missing '{CORPUS_FILE}'. Create it with sample lines of text."
        )

    with open(CORPUS_FILE, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    total_generated = 0
    os.environ["FONTCONFIG_FILE"]=os.path.realpath(os.path.join(os.curdir, "fonts.conf"))
    print(os.environ["FONTCONFIG_FILE"])
    
    for font in FONTS:
        safe_font_name = font.replace(" ", "_")
        for size in FONT_SIZES:
            for idx, text in enumerate(lines):
                base_name = f"{LANG_CODE}.{safe_font_name}.pt{size}.exp{idx}"
                unsafe_font_name = safe_font_name.replace("-", " ")
                
                out_prefix = os.path.realpath(os.path.join(OUTPUT_DIR, base_name))
                gt_txt_path = os.path.realpath(os.path.join(OUTPUT_DIR, f"{base_name}.gt.txt"))
                tif_path = os.path.realpath(os.path.join(OUTPUT_DIR, f"{base_name}.tif"))

                # 1. Write the single-line ground truth text file
                with open(gt_txt_path, "w", encoding="utf-8") as gt_file:
                    gt_file.write(text + "\n")

                # Vary exposure (-1 = lighter, 0 = normal, 1 = darker)
                exposure = random.choice([-1, 0, 0, 1])
                    
                # 2. Run text2image to produce .tif and .box files
                cmd = [
                    "text2image",
                    f"--text={gt_txt_path}",
                    f"--outputbase={out_prefix}",
                    f"--font='{unsafe_font_name}'",
                    f"--fonts_dir={os.path.realpath(FONTS_DIR)}",
                    f"--ptsize={size}",
                    "--strip_unrenderable_words",
                    "--degrade_image=true",
                    f"--resolution={DPI}",
                    "--char_spacing=0.0",
                    f"--exposure={exposure}",
                    "--box_padding=2"
                ]
                
                try:
                    subprocess.run(cmd, check=True, capture_output=True, text=True)
                    apply_scan_degradation(tif_path)
                    total_generated += 1
                except subprocess.CalledProcessError as e:
                    print(f"[Error] Failed for {font} @ {size}pt: {e.stderr.strip()}")
                    # Clean up orphaned .gt.txt if rendering failed
                    if os.path.exists(gt_txt_path):
                        os.path.unlink(gt_txt_path)

    print(f"Done. Generated {total_generated} training samples in '{OUTPUT_DIR}/'.")

print("Degraded Serbian ground truth generation complete.")


if __name__ == "__main__":
    generate_data()
