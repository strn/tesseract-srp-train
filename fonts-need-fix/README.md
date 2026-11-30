# Fonts Needing Serbian Cyrillic Glyphs Fix

These fonts support Serbian Cyrillic specifix glyphs in italic. However, Tesseract's `text2image` command does not pass language option to Pango to activate them.

That is why Serbian italic glyphs must be "baked-in" i.e. moved from Unicode private space to "main" Cyrillic space (usually occupied by Russian glyphs).
