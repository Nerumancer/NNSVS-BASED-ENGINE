# Making a voicebank for the NNSVS-based engine

A voicebank for this engine is a **packed NNSVS model**: a folder with the
time-lag, duration and acoustic models, their scalers and the question set.
Neutron calls such a folder a "neural" voicebank.  Copy it into Neutron's
`models/` folder or install it with the Voicebank manager (see *Install a model
in Neutron* below); it then appears in the track's singer picker.

## What a model folder holds

```
my-voice/
  config.yaml
  qst.hed
  timelag_model.yaml     timelag_model.pth
  duration_model.yaml    duration_model.pth
  acoustic_model.yaml    acoustic_model.pth
  in_timelag_scaler_min.npy    in_timelag_scaler_scale.npy
  out_timelag_scaler_mean.npy  out_timelag_scaler_var.npy  out_timelag_scaler_scale.npy
  in_duration_scaler_min.npy   in_duration_scaler_scale.npy
  out_duration_scaler_mean.npy out_duration_scaler_var.npy out_duration_scaler_scale.npy
  in_acoustic_scaler_min.npy   in_acoustic_scaler_scale.npy
  out_acoustic_scaler_mean.npy out_acoustic_scaler_var.npy out_acoustic_scaler_scale.npy
  # optional, for a neural vocoder (WORLD is used when these are absent)
  vocoder_model.yaml     vocoder_model.pth
  in_vocoder_scaler_mean.npy in_vocoder_scaler_var.npy in_vocoder_scaler_scale.npy
```

All scaler files are plain NumPy `.npy` arrays.

## How to train one

NNSVS has Kaldi-style training recipes.  The recipes train the three models,
train a vocoder if you want one, and at **stage 99** pack everything into a
model folder in the layout above.

1. Get NNSVS and its training tools.  Upstream instructions are at
   <https://nnsvs.github.io/>.  (The engine vendored the inference part of
   NNSVS; training needs the full NNSVS checkout and its dev packages.)
2. Pick a recipe in `recipes/` and prepare your singing data in the layout
   the recipe expects.  Supported public datasets include JSUT-song, PJS,
   NIT-SONG070 and Kiritan singing.  For your own recordings, follow the
   recipe's `data_prep` step: 48 kHz mono WAV files plus MusicXML or HTS
   label files (UST files can be converted with `utaupy`).
3. Run the recipe through stage 99:

   ```sh
   CUDA_VISIBLE_DEVICES=0 ./run.sh --stage 0 --stop-stage 99 \
       --timelag-model timelag_vp_mdn \
       --duration-model duration_vp_mdn \
       --acoustic-model acoustic_nnsvs_world_multi_ar_f0
   ```

   The packed folder is written to
   `packed_models/<experiment>_<timelag>_<duration>_<acoustic>/`.
4. Copy that folder into Neutron's `models/` folder and rename it to the
   voice name you want, for example `models/my-voice/`, or use the Voicebank
   manager (see *Install a model in Neutron* below).
5. Start Neutron (or press Rescan in the voicebank manager).  The folder is
   listed as `my-voice`, kind **NNSVS model**.

You can also start from an existing UTAU voicebank with the community
ENUNU Training Kit or `recipes/namine_ritsu_utagoe_db`-style recipes; the
result is the same packed model folder.

## Testing without Neutron

```sh
# 1. score -> labels
bin/musicXMLtoLabel song.musicxml work/song.full.lab work/song.mono.lab

# 2. labels -> timing, f0 and WAV
bin/neutrino work/song.full.lab work/song.timing.lab \
    work/song.f0 work/song.melspec work/song.wav models/my-voice -n 8
```

`-m` asks for the GPU when the engine environment has a CUDA build of
PyTorch.  The setup scripts install the CPU build by default.  To use an
NVIDIA GPU, install a CUDA build into the engine environment:

```sh
bin/neutrino --setup
venv/bin/python -m pip install torch==2.16.0
```

On Linux, torch 2.16.0 from PyPI bundles CUDA 13.2 and runs on current
NVIDIA drivers.  For another CUDA version, use the matching wheel index
from <https://pytorch.org/get-started/locally/> and drop or adjust the
version pin: the indexes keep only recent releases.  CPU rendering works
without this.

## Install a model in Neutron

1. Put the model folder in Neutron's `models/` folder, next to the Neutron
   program (a system-wide RPM install keeps it in
   `~/.local/share/neutron/models/`).  Or put the folder anywhere and add its
   parent folder with **Link folder…**.
2. Start Neutron (or press **Rescan** in the voicebank manager).  **Tools >
   Voicebank manager…** lists the folder as an *NNSVS model*:

   ![Voicebank manager with an installed NNSVS model](img/voicebank-manager.png)

   *Install folder…* copies a model folder into `models/` for you, *Install
   .zip…* unpacks a downloaded archive, and *Delete voicebank…* removes an
   installed model again.  *Use on selected track* sets it as the singer of
   the current track.
3. Click the singer button in a track strip and choose the voice from the
   list (the search box filters by name):

   ![Singer picker with the NNSVS model](img/singer-picker.png)

   A neural voice needs the NNSVS engine: **Settings > Engine > Download
   NNSVS engine** fetches `nnsvs-engine.zip` from the latest release of this
   repository and sets it up.
4. Press **Render**.  The mix is written to `output/`.

A `character.yaml` next to `config.yaml` is optional.  With it the voicebank
manager shows name, author, voice, web page and version, and an `image:` file
is used as the portrait:

```yaml
name: My voice
author: My name
voice: synthetic voice
web: https://example.com/my-voice
version: 1.0
```

## A voicebank built without recordings

The *Neutron* voice is an original synthetic voicebank, built from sine
waves only: no recordings, no real singer.  Its source is in the Neutron
repository under `voice/`.  The steps, in the order they were done:

1. **Unit bank.**  `python3 voice/synth_voice.py` writes the five vowels as
   24 stacked sine harmonics at G#3 (207.65 Hz).  `python3 voice/build_bank.py`
   builds all 107 moras (gojuon, voiced, semi-voiced, the v row and the
   contracted sounds) with `oto.ini` and `character.yaml` into
   `voice/bank/Neutron/`.  The harmonic levels follow numbers measured on a
   free UTAU bank; no audio is copied.  Neutron's own singer renders this
   bank with `neutron --sing`.
2. **Corpus.**  100 short scores (mora sequences with 0.5 to 2 beat notes,
   rests and tempos from 96 to 132 BPM) are rendered with the unit bank.
   Each score is written to MusicXML in the layout Neutron writes, converted
   to HTS labels with `musicXMLtoLabel` (pysinsy), and the align labels split
   each note at the vowel onset the renderer uses.  Takes are capped at 29 s
   and split 88 train / 6 dev / 6 eval.
3. **Features.**  `nnsvs-prepare-features` with the 48 kHz WORLD static
   config (`nnsvs_contrib_static_only`, `coarse_coding`, one window):
   86 input dimensions, 67 output dimensions.  Inputs are min-max scaled,
   outputs standardized.
4. **Training.**  `nnsvs-train` with `timelag_vp_mdn`, `duration_vp_mdn` and
   `acoustic_nnsvs_world_multi_ar_f0` (+ `data=world`, 48 kHz; no vocoder is
   trained, WORLD is the vocoder): 100 epochs each, about two hours for the
   acoustic model on one 8 GB laptop GPU.
5. **Pack.**  The best checkpoints, `config.yaml` (feature_type world,
   use_world_codec true, 48 kHz, frame period 5 ms), `qst.hed` and the 15
   scaler `.npy` files (converted with `scaler_joblib2npy.py`) form the model
   folder described above.
6. **Install.**  Copy the folder to `models/` as described in *Install a
   model in Neutron*.  The voice is listed as *Neutron*, NNSVS model.

Notes from the run:

* Short notes can get a negative predicted duration from the duration model.
  The engine still renders them: it warns and shares the note time evenly
  between the phonemes (0 to 9 notes per take in the test set).
* The WORLD waveform can pass +-1.0 on loud renders.  `postprocess_waveform`
  in `vendor/nnsvs/gen.py` then returns a float array; the engine's
  `nnsvs_engine/neutrino.py` scales that output to 16-bit PCM (engine 0.1.1
  and later).  Older engines wrote a near-silent WAV for such models.

## Voicebank licence

NNSVS itself is MIT-licensed.  The model you train belongs to you, but the
recordings you train it on keep their own licence: check that you may
redistribute a model trained on them before you share it.
