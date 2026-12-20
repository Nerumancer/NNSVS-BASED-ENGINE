# NNSVS-based engine

A singing voice synthesis engine for
[Neutron](https://github.com/Nerumancer/Neutron), built on
[NNSVS](https://github.com/nnsvs/nnsvs).  It reads the same MusicXML scores
Neutron writes and renders them with **NNSVS models**.  It does not contain
or need NEUTRINO.

Neutron can download this engine from the app: **Settings → Engine → Download
NNSVS engine**.  The button fetches `nnsvs-engine.zip` from the latest
[release](../../releases/latest) of this repository, unpacks it into
`engine/nnsvs/` next to the editor and sets up its Python environment.

## What is in here

```
bin/                      launchers named like the NEUTRINO programs
  neutrino                label renderer (POSIX sh)
  musicXMLtoLabel         score-to-label converter (POSIX sh)
  neutrino.cmd            the same for Windows
  musicXMLtoLabel.cmd
  setup.sh / setup.cmd    create the Python environment by hand
nnsvs_engine/             the engine's Python code
  musicxml2label.py       MusicXML -> HTS full-context + monophone labels
  neutrino.py             timing + acoustic prediction + WORLD vocoder
vendor/nnsvs/             vendored NNSVS 0.1.2.dev0 (MIT, see vendor/README.md)
requirements.txt          pinned Python packages
engine-version.txt        bumps when the setup scripts need to run again
docs/VOICEBANKS.md        how to train and install a voicebank
```

## How the engine runs

The launchers keep a private Python 3.12 environment in `venv/` inside the
engine folder.  On first use they:

1. find [uv](https://docs.astral.sh/uv/) (or download it into `tools/uv/`),
2. create `venv/` with Python 3.12 (uv downloads Python if needed),
3. install CPU PyTorch and the packages in `requirements.txt` (about 1.4 GB
   installed, 2-5 minutes on the first run), and
4. remember the setup so later renders start at once.

The environment is rebuilt when `requirements.txt` or `engine-version.txt`
changes (for example after an engine update).

## Command line

```sh
bin/musicXMLtoLabel score.musicxml full.lab mono.lab [-x DIC_DIR]

bin/neutrino full.lab timing.lab f0 melspec wav model_dir \
    [-n THREADS] [-m] [-p PHRASE] [-i PHRASES] \
    [--skip-f0] [--skip-melspec] [--skip-wav]
```

* `musicXMLtoLabel` converts a MusicXML score to Sinsy-style HTS labels with
  `pysinsy`.  `-x` (NEUTRINO's dictionary folder) is accepted and ignored.
* `neutrino` loads a packed NNSVS model folder, predicts timing (writes
  `timing.lab`), predicts f0 and spectral features, and uses the WORLD
  vocoder (or the model's neural vocoder when one is packed in and
  available).  `f0` is written as little-endian float32 with 10 ms frames.
* `-m` uses CUDA when the environment has a CUDA build of PyTorch, and
  falls back to the CPU otherwise.
* `-i FILE` writes an empty phrase list: the score is rendered in one pass,
  which keeps note timing exact.  `-p` is accepted for NEUTRINO-style
  callers.
* `bin/neutrino --setup` creates or repairs the Python environment without
  rendering anything.  Neutron runs it right after the download.

## Voicebanks

A voicebank is a packed NNSVS model folder: `config.yaml`, `qst.hed`, the
`*_model.yaml` / `*_model.pth` pairs and the `*.npy` scalers.  Put it in
Neutron's `models/<name>/` folder.  NNSVS recipes write exactly this folder
at stage 99 into `packed_models/`.  See
[docs/VOICEBANKS.md](docs/VOICEBANKS.md) for the full steps.

## Releasing

The release workflow runs on version tags.  It checks that the tag matches
`nnsvs_engine.__version__`, builds `nnsvs-engine.zip` with `git archive` and
publishes it on a GitHub release:

```sh
git tag v0.1.0
git push origin v0.1.0
```

Neutron always downloads `nnsvs-engine.zip` from the latest release, so a
new tag is all it takes to ship an engine update.

The `Sync vendored NNSVS` workflow (`vendor.yml`) fills `vendor/nnsvs/` from
the pinned upstream commit when the folder is missing (for example after the
repository was filled through the GitHub API, which cannot carry the
upstream tree in one commit).

## Licence

GPL-3.0-or-later.  The vendored NNSVS package is MIT-licensed
(`vendor/LICENSE.nnsvs`); NNSVS's dependency licences apply to the installed
Python packages.
