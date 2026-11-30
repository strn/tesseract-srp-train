#!/usr/bin/env python3

import os
import sys
import logging
from fontTools.ttLib import TTFont
from fontTools.misc.cliTools import makeOutputFileName

logger = logging.getLogger()
logging.basicConfig(level=logging.INFO, format="%(message)s")

WINDOWS_ENGLISH_IDS = 3, 1, 0x409
MAC_ROMAN_IDS = 1, 0, 0

FAMILY_RELATED_IDS = dict(
    LEGACY_FAMILY=1,
    TRUETYPE_UNIQUE_ID=3,
    FULL_NAME=4,
    POSTSCRIPT_NAME=6,
    PREFERRED_FAMILY=16,
    WWS_FAMILY=21,
)

def get_current_family_name(table):
    family_name_rec = None
    for plat_id, enc_id, lang_id in (WINDOWS_ENGLISH_IDS, MAC_ROMAN_IDS):
        for name_id in (
            FAMILY_RELATED_IDS["PREFERRED_FAMILY"],
            FAMILY_RELATED_IDS["LEGACY_FAMILY"],
        ):
            family_name_rec = table.getName(
                nameID=name_id,
                platformID=plat_id,
                platEncID=enc_id,
                langID=lang_id,
            )
            if family_name_rec is not None:
                break
        if family_name_rec is not None:
            break
    if not family_name_rec:
        raise ValueError("family name not found; can't add suffix")
    return family_name_rec.toUnicode()


def insert_suffix(string, family_name, suffix):
    # check whether family_name is a substring
    start = string.find(family_name)
    if start != -1:
        # insert suffix after the family_name substring
        end = start + len(family_name)
        new_string = string[:end] + suffix + string[end:]
    else:
        # it's not, we just append the suffix at the end
        new_string = string + suffix
    return new_string


def rename_record(name_record, family_name, suffix):
    string = name_record.toUnicode()
    new_string = insert_suffix(string, family_name, suffix)
    name_record.string = new_string
    return string, new_string


def rename_file(filename, family_name, suffix):
    filename, ext = os.path.splitext(filename)
    ps_name = family_name.replace(" ", "")
    if ps_name in filename:
        ps_suffix = suffix.replace(" ", "")
        return insert_suffix(filename, ps_name, ps_suffix) + ext
    else:
        return insert_suffix(filename, family_name, suffix) + ext


def add_family_suffix(font, suffix):
    table = font["name"]

    family_name = get_current_family_name(table)
    logger.info(f"  Current family name: '{family_name}'")

    # postcript name can't contain spaces
    ps_family_name = family_name.replace(" ", "")
    ps_suffix = suffix.replace(" ", "")
    for rec in table.names:
        name_id = rec.nameID
        if name_id not in FAMILY_RELATED_IDS.values():
            continue
        if name_id == FAMILY_RELATED_IDS["POSTSCRIPT_NAME"]:
            old, new = rename_record(rec, ps_family_name, ps_suffix)
        elif name_id == FAMILY_RELATED_IDS["TRUETYPE_UNIQUE_ID"]:
            # The Truetype Unique ID rec may contain either the PostScript
            # Name or the Full Name string, so we try both
            if ps_family_name in rec.toUnicode():
                old, new = rename_record(rec, ps_family_name, ps_suffix)
            else:
                old, new = rename_record(rec, family_name, suffix)
        else:
            old, new = rename_record(rec, family_name, suffix)
        logger.info(f"    {rec}: '{old}' -> '{new}'")

    return family_name

def bake_serbian_features(input_font, output_dir, enable_salt=True):
    font = TTFont(input_font)
    cmap = font.getBestCmap()

    family_name = add_family_suffix(font, "SRB")
    logger.info(f"family_name: {family_name}")

    if "GSUB" not in font:
        print("No GSUB table found in font.")
        return

    gsub = font["GSUB"].table
    
    # 1. Find Serbian ('SRB ') locl feature indices
    srb_feature_indices = set()
    for script_record in gsub.ScriptList.ScriptRecord:
        if script_record.ScriptTag == "cyrl":
            for lang_record in script_record.Script.LangSysRecord:
                if lang_record.LangSysTag == "SRB ":
                    for feat_idx in lang_record.LangSys.FeatureIndex:
                        if gsub.FeatureList.FeatureRecord[feat_idx].FeatureTag == "locl":
                            srb_feature_indices.add(feat_idx)

    # 2. Find 'salt' feature indices (if requested)
    salt_feature_indices = set()
    if enable_salt:
        for idx, feat_record in enumerate(gsub.FeatureList.FeatureRecord):
            if feat_record.FeatureTag == "salt":
                salt_feature_indices.add(idx)

    target_features = srb_feature_indices | salt_feature_indices

    # 3. Collect Lookup indices used by those features
    target_lookups = []
    for feat_idx in target_features:
        target_lookups.extend(gsub.FeatureList.FeatureRecord[feat_idx].Feature.LookupListIndex)

    # 4. Extract single/alternate substitutions and update cmap
    substitutions = {}
    for lookup_idx in target_lookups:
        lookup = gsub.LookupList.Lookup[lookup_idx]
        for subtable in lookup.SubTable:
            # LookupType 1: Single Substitution (standard for locl)
            if lookup.LookupType == 1:
                substitutions.update(subtable.mapping)
            # LookupType 3: Alternate Substitution (common for salt)
            elif lookup.LookupType == 3:
                for orig_glyph, alt_list in subtable.alternates.items():
                    if alt_list:
                        substitutions[orig_glyph] = alt_list[0]  # Picks 1st alternate

    # Apply new glyph names to the Unicode cmap tables
    for table in font["cmap"].tables:
        if table.isUnicode():
            for codepoint, glyph_name in list(table.cmap.items()):
                if glyph_name in substitutions:
                    table.cmap[codepoint] = substitutions[glyph_name]

    font_name, font_ext = os.path.splitext(os.path.basename(input_font))
    output_font = os.path.join(output_dir, f"{font_name}-SRB{font_ext}")
    font.save(output_font)
    logging.info(f"Saved {output_font} with {len(substitutions)} glyph substitutions baked in.")

if __name__ == "__main__":
    # Run on both Upright and Italic font files
    if not os.path.isdir(sys.argv[2]):
        logger.error(f"Parameter '{sys.argv[2]}' must be a directory")
        exit()
    bake_serbian_features(sys.argv[1], sys.argv[2], enable_salt=True)
