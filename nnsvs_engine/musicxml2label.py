"""Convert a MusicXML score to HTS full-context and monophone labels.

Command line (compatible with NEUTRINO's ``musicXMLtoLabel``)::

    musicXMLtoLabel score.musicxml full.lab mono.lab [-x DIC_DIR]

The labels are the Sinsy-style context labels that NNSVS models are trained
on.  The ``-x`` dictionary folder of NEUTRINO is accepted and ignored: the
Japanese pronunciation dictionary comes from pysinsy.
"""

from __future__ import annotations

import argparse
import os
import sys


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="musicXMLtoLabel",
        description="Convert a MusicXML score to HTS labels (NNSVS-based engine)",
    )
    p.add_argument("musicxml", help="input MusicXML file")
    p.add_argument("full_lab", help="output: full-context HTS labels")
    p.add_argument("mono_lab", help="output: monophone HTS labels")
    p.add_argument(
        "-x",
        "--dic-dir",
        default=None,
        help="NEUTRINO dictionary folder (accepted for compatibility, not used)",
    )
    return p


def _write_labels(path: str, labels) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(str(labels) + "\n")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not os.path.isfile(args.musicxml):
        print(f"[engine] MusicXML file not found: {args.musicxml}", file=sys.stderr)
        return 1

    import pysinsy
    from nnmnkwii.io import hts
    from nnsvs.io.hts import full_to_mono

    try:
        contexts = pysinsy.extract_fullcontext(args.musicxml)
    except Exception as e:  # pysinsy raises RuntimeError on a bad score
        print(f"[engine] cannot read {args.musicxml}: {e}", file=sys.stderr)
        return 1
    if not contexts:
        print(f"[engine] {args.musicxml} has no notes to sing", file=sys.stderr)
        return 1

    full = hts.HTSLabelFile.create_from_contexts(contexts)
    mono = full_to_mono(full)
    try:
        _write_labels(args.full_lab, full)
        _write_labels(args.mono_lab, mono)
    except OSError as e:
        print(f"[engine] cannot write labels: {e}", file=sys.stderr)
        return 1

    print(
        f"labels: {len(mono)} phones, {full.end_times[-1] / 1e7:.2f} s",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
