---
summary: Figure bundles silently reduce a producer RGB PNG from 16 to 8 bits per channel.
issue: MolI/molsysviewer#399
status: resolved
opened: 2026-12-15
closed: 2026-12-15
severity: high
verification: reproduced
area: [export, figures]
guard: tests/test_figure_bundle_precision.py::test_rgb16_producer_low_bits_survive_and_are_verified
normative:
blocked_by: []
supersedes: []
---

# Precision of producer PNGs in figure bundles

## What

At f7276b24 on Linux with Python 3.14.10 and Pillow 13.0.0,
[the reproducer in #399](https://git.uibcdf.org/MolI/molsysviewer/issues/399)
saved three distinct 16-bit RGB PNGs with a dialanine session. All three
became 8-bit images. Red samples 4608 and 4609 produced the same RGBA
digest. A change in the high byte remained distinguishable.

## How

The old [encoder](https://git.uibcdf.org/MolI/molsysviewer/src/commit/f7276b2444c92c01e82d04ca86d8ed384fddcb89/molsysviewer/_private/figure_bundle.py)
hashed an 8-bit RGBA conversion and wrote a new PNG from Pillow's decoded
image. RGB16 already appeared as RGB8 at that boundary. Merely changing
the receipt would still lose information in the saved image.

## Why

A scientific producer can encode distinct measurements below the precision
of a displayed image. The stored figure and its verifier must retain that
difference.

## Resolution

[Figure bundles](../../molsysviewer/_private/figure_bundle.py) preserve
the encoded image chunks. Replace only the evidence entry and an explicitly
supplied description. Version 1 receipts retain the decoded RGBA check.
For 16-bit inputs, version 2 hashes the entire encoded PNG excluding the
evidence entry. A decoder that displays 8 bits cannot hide a low-bit change.
This verifies encoded identity and detects recompression. It does not add
precision to a canvas render or recover lost bits from an older output.

Run `python -m pytest --receptor=llm tests/test_figure_bundle_precision.py`.
The [guard](../../tests/test_figure_bundle_precision.py) independently
inflates both RGB16 scanlines, checks every sample and replaces the first
image data with the second valid stream and checksum. The reader rejects
the substitution. A truncated source leaves no published directory.
