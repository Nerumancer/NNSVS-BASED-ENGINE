# Making a voicebank for the NNSVS-based engine

A voicebank for this engine is a **packed NNSVS model**: a folder with the
time-lag, duration and acoustic models, their scalers and the question set.
Neutron calls such a folder a "neural" voicebank.  Drop the folder into
Neutron's `models/` folder (or add its parent folder in Settings → Voicebanks)
and it appears in the voice menu.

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
   voice name you want, for example `models/my-voice/`.
5. Start Neutron (or press Rescan in Settings → Voicebanks).  The voice is
   listed as `my-voice (neural)`.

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
venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.16.0
```

(Use the wheel index that matches your driver; `cu128` works for RTX 50
series cards.  CPU rendering works without this.)

## Voicebank licence

NNSVS itself is MIT-licensed.  The model you train belongs to you, but the
recordings you train it on keep their own licence: check that you may
redistribute a model trained on them before you share it.
