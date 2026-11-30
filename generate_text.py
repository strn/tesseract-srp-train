#!/usr/bin/env python3

import os
import sys
import random

# 1. Define the complete Serbian Cyrillic character set (30 uppercase + 30 lowercase)
SERBIAN_UPPER = "АБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ"
SERBIAN_LOWER = "абвгдђежзијклљмнњопрстћуфхцчџш"
DIGITS = "0123456789"
PUNCTUATION = '.,!?-:;()„“–/%'

FULL_CHARSET = SERBIAN_UPPER + SERBIAN_LOWER + DIGITS + PUNCTUATION


def generate_tesseract_srp_corpus(
    output_dir: str = "tesstrain_srp_ground_truth",
    samples_per_char: int = 300,
    min_word_len: int = 3,
    max_word_len: int = 9,
    target_line_len: int = 55,
    seed: int = 42
):
    """
    Generates one text file with line containing uniform distribution of characters
    """
    random.seed(seed)
    os.makedirs(output_dir, exist_ok=True)

    # Create exact uniform character pool
    char_pool = list(FULL_CHARSET) * samples_per_char
    random.shuffle(char_pool)

    # Build variable-length words so Tesseract learns realistic word segmentation
    words = []
    idx = 0
    while idx < len(char_pool):
        w_len = random.randint(min_word_len, max_word_len)
        words.append("".join(char_pool[idx : idx + w_len]))
        idx += w_len

    # Pack words into ~55-character lines (optimal width for Tesseract LSTM)
    lines = []
    current_line = []
    current_len = 0

    for word in words:
        if current_len + len(word) + 1 > target_line_len and current_line:
            lines.append(" ".join(current_line))
            current_line = [word]
            current_len = len(word)
        else:
            current_line.append(word)
            current_len += len(word) + 1

    if current_line:
        lines.append(" ".join(current_line))

    # Write Tesseract 5 .gt.txt files AND a combined training_text.txt
    combined_path = os.path.join(output_dir, "srp_ocr_training.txt")

    with open(combined_path, "w", encoding="utf-8") as combined_f:
        for i, line in enumerate(lines):
            combined_f.write(line + "\n")

    print(f"Unique characters in vocabulary: {len(FULL_CHARSET)}")
    print(f"Total lines / .gt.txt files created: {len(lines)}")
    print(f"Combined text saved to: {combined_path}")


if __name__ == "__main__":
    
    if len(sys.argv) == 1:
        print("[ERROR] Output dir was not specified")
        exit(1)
    elif not os.path.exists(sys.argv[1]):
        print(f"[ERROR] Output dir '{sys.argv[1]}' does not exist")
        exit(1)
    else:
        out_path = sys.argv[1]

    generate_tesseract_srp_corpus(out_path, samples_per_char=1300)
