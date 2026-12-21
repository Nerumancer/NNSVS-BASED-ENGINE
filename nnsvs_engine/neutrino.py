"""Render full-context HTS labels with a packed NNSVS model.

Command line (compatible with NEUTRINO's ``neutrino``)::

    neutrino full.lab timing.lab f0 melspec wav model_dir [options]

Neutron calls it with two kinds of jobs:

* **Plan** -- ``-i phrases.txt --skip-f0 --skip-melspec --skip-wav``.
  The engine writes an empty phrase list and exits.  Neutron then renders
  the score in one pass.
* **Render** -- no skip flags.  The engine predicts timing, writes
  ``timing.lab``, predicts f0 and spectral features, and writes the f0
  curve (float32, 10 ms frames, as Neutron reads it) and the WAV file.

Options::

    -n N          CPU threads (0 = library default)
    -m            use the GPU when CUDA is available; CPU otherwise
    -p N          render only phrase N (0-based, for NEUTRINO-style callers)
    -i FILE       write a phrase list to FILE (empty: one pass)
"""

from __future__ import annotations

import argparse
import os
import sys
import time

# Files a packed NNSVS model (a recipe's stage 99 / packed_models folder)
# needs before the engine can load it.
_REQUIRED_MODEL_FILES = (
    "config.yaml",
    "qst.hed",
    "timelag_model.yaml",
    "timelag_model.pth",
    "duration_model.yaml",
    "duration_model.pth",
    "acoustic_model.yaml",
    "acoustic_model.pth",
)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="neutrino",
        description="Render HTS labels with a packed NNSVS model (NNSVS-based engine)",
    )
    p.add_argument("labels", help="input: full-context HTS labels (.lab)")
    p.add_argument("timing", help="output: monophone timing labels (.lab)")
    p.add_argument("f0_out", help="output: f0 curve (float32, 10 ms frames)")
    p.add_argument(
        "melspec_out",
        help="accepted for NEUTRINO compatibility; the engine does not write it",
    )
    p.add_argument("wav_out", help="output: WAV file (model sample rate, mono)")
    p.add_argument("model_dir", help="folder of a packed NNSVS model")
    p.add_argument("-n", "--num-threads", type=int, default=0, help="CPU threads")
    p.add_argument(
        "-m",
        "--gpu",
        action="store_true",
        help="use the GPU when CUDA is available (CPU otherwise)",
    )
    p.add_argument(
        "-p",
        "--phrase",
        type=int,
        default=-1,
        help="render only this phrase (0-based); -1 renders the whole score",
    )
    p.add_argument(
        "-i",
        "--phrases",
        default=None,
        help="write a NEUTRINO phrase list to this file",
    )
    p.add_argument("--skip-f0", action="store_true", help="do not write f0")
    p.add_argument("--skip-melspec", action="store_true", help="accepted, no-op")
    p.add_argument("--skip-wav", action="store_true", help="do not write the WAV")
    return p


def _model_problem(model_dir: str) -> str | None:
    """Why ``model_dir`` cannot be used as an NNSVS model, or None when it can."""
    missing = [
        name
        for name in _REQUIRED_MODEL_FILES
        if not os.path.isfile(os.path.join(model_dir, name))
    ]
    if not missing:
        return None
    if os.path.isfile(os.path.join(model_dir, "p.bin")):
        return (
            f"{model_dir} is a NEUTRINO voice library (p.bin). "
            "This engine renders packed NNSVS model folders instead: "
            "they hold config.yaml, qst.hed and the *_model.pth files."
        )
    return (
        f"{model_dir} is not a packed NNSVS model folder: "
        f"missing {', '.join(missing)}"
    )


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)

    # Plan pass: the caller asks for a phrase list only.  No phrase split:
    # the score is rendered in one pass, which keeps the timing exact.
    if args.phrases:
        parent = os.path.dirname(os.path.abspath(args.phrases))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.phrases, "w", encoding="utf-8") as f:
            f.write("")
    if args.skip_f0 and args.skip_melspec and args.skip_wav:
        return 0

    problem = _model_problem(args.model_dir)
    if problem:
        print(f"[engine] {problem}", file=sys.stderr)
        return 1
    if not os.path.isfile(args.labels):
        print(f"[engine] label file not found: {args.labels}", file=sys.stderr)
        return 1

    # NNSVS prints warnings for older models that are harmless here.
    import warnings

    warnings.filterwarnings("ignore")

    import numpy as np
    import torch
    from nnmnkwii.io import hts
    from nnsvs.io.hts import full_to_mono
    from nnsvs.svs import NEUTRINO

    if args.num_threads > 0:
        torch.set_num_threads(args.num_threads)

    device = "cpu"
    if args.gpu:
        if torch.cuda.is_available():
            device = "cuda"
        else:
            print(
                "[engine] CUDA is not available; rendering on the CPU "
                "(the Python environment has a CPU build of torch)",
                file=sys.stderr,
            )

    started = time.time()
    try:
        engine = NEUTRINO(args.model_dir, device=device, verbose=0)
    except Exception as e:
        print(
            f"[engine] cannot load the model in {args.model_dir}: {e}",
            file=sys.stderr,
        )
        return 1

    try:
        full_labels = hts.load(args.labels)
        full_labels.frame_shift = int(round(engine.config.frame_period * 1e4))

        # Timing: the duration and time-lag models decide where each phoneme
        # sits inside the note boundaries of the score.
        timing_full = engine.predict_timing(full_labels)
        timing_mono = full_to_mono(timing_full)
        with open(args.timing, "w", encoding="utf-8") as f:
            f.write(str(timing_mono) + "\n")

        phrase = args.phrase if args.phrase is not None and args.phrase >= 0 else -1
        f0, mgc, bap = engine.predict_acoustic(
            full_labels, timing_mono, phrase_num=phrase
        )
        wav = engine.predict_waveform(f0, mgc, bap, vocoder_type="world")
    except Exception as e:
        print(f"[engine] rendering failed: {e}", file=sys.stderr)
        return 1

    sample_rate = int(engine.sample_rate)

    if not args.skip_f0:
        # Neutron reads f0 as little-endian float32 with 10 ms frames
        # (100 frames per second).  NNSVS works at 5 ms frames.
        f0_10ms = np.ascontiguousarray(f0[::2], dtype="<f4")
        parent = os.path.dirname(os.path.abspath(args.f0_out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.f0_out, "wb") as f:
            f.write(f0_10ms.tobytes())

    if not args.skip_wav:
        from scipy.io import wavfile

        pcm = np.asarray(wav)
        if pcm.dtype != np.int16:
            # WORLD output can pass +-1.0 slightly; postprocess_waveform then
            # returns the waveform as float instead of int16 (up to 10.0).
            # Scale it to int16 range and keep a peak above 1.0 inside it.
            pcm = np.asarray(pcm, dtype=np.float64)
            peak = float(np.max(np.abs(pcm))) if pcm.size else 0.0
            if peak <= 10.0:
                pcm = pcm * (32767.0 / max(peak, 1.0))
            pcm = np.clip(pcm, -32768, 32767).astype(np.int16)
        parent = os.path.dirname(os.path.abspath(args.wav_out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        wavfile.write(args.wav_out, sample_rate, pcm)
        print(
            f"wav length: {len(pcm) / float(sample_rate):.3f} s "
            f"({sample_rate} Hz)",
            flush=True,
        )

    print(f"rendered in {time.time() - started:.1f} s on {device}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
