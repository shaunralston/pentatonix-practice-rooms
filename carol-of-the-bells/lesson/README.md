# Render the optional video workshop

The [practice room](../web/) runs independently. These scripts generate a chaptered, 76-second MP4 with a live opening, three synthesized rehearsal exercises and a second live excerpt. The picture, guide notes and piano roll use one timeline. The live annotations follow selected vocal lines by ear. Some practice rhythms and holds have been simplified.

## Local inputs

Use a recording you have permission to edit of [Pentatonix performing “Carol of the Bells” on Hallmark Channel’s *Home & Family*](https://www.hallmarkchannel.com/home-and-family/videos/pentatonix-perform-carol-of-the-bells). The script expects a local file with both video and sound. The title frame comes from that file. Keep the original media and the rendered video outside the checkout. Check your distribution rights before sharing a render.

The timing assumes the Hallmark cut, with the first low G pulse at about 1.01 seconds and the returning bell figure at 34.48 seconds. The two cuts span 0.10–9.90 and 34.42–45.12 seconds. Leave at least 46 seconds of media. If your file includes a two-second slate, append `--offset 2` to the render command. For a different edit or performance, revisit the cue times and credits.

Supply the following static font files in one local directory. The script ignores filename case.

- Open Sans in `OpenSans-Regular.ttf`, `OpenSans-SemiBold.ttf` and `OpenSans-Bold.ttf`
- DejaVu in `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf` and `DejaVuSansMono.ttf`
- Cormorant Garamond in `CormorantGaramond-SemiBold.ttf`
- Bravura music symbols in `Bravura.otf` or `Bravura.ttf`

## Build

Use Python 3.12 and FFmpeg on your PATH with the libx264 and AAC encoders and the ebur128 filter. Allow about 2 GB of free temporary storage. From the `carol-of-the-bells` directory, install the Python dependencies in a virtual environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r lesson/requirements.txt
```

Run the following command with your paths. Choose a new filename in an existing directory.

```sh
python lesson/build.py \
  --media "$HOME/Movies/broadcast.mp4" \
  --fonts "$HOME/Fonts" \
  --output "$HOME/Movies/bells-workshop.mp4"
```

The renderer works locally and removes intermediate clips and audio on exit. The output is 1920 × 1080 at 30 fps with stereo audio and seven chapter markers. Review the first attacks near 4.9 and 60.1 seconds in the finished video before relying on the overlays.

## Editing the lesson

- [build.py](build.py) extracts the two video segments and coordinates rendering.
- [cues.py](cues.py) defines live note events in broadcast seconds. [viz.py](viz.py) sets the corresponding scene times, count marks, captions, credits and drawing layout.
- [mix.py](mix.py) blends the live excerpts, synthesized parts and opening and closing chimes. The guide uses the same [synthesizer](../source/render.py) as the web exercises.
- [chapters.txt](chapters.txt) sets chapter titles and boundaries in milliseconds.

When editing [bars.json](../data/bars.json), run `python source/plan.py` before rendering to refresh [score.json](../data/score.json). Check the interval labels and coaching text in `viz.py` against any changed notes. The current layout assumes three groups of eight bars including warm-ups, in 3/4 at 96 BPM.
