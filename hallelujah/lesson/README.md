# Hallelujah lesson generator

Build the 114-second lesson or regenerate the four practice loops. The exercises use an original vocal synthesizer and timed note data. No Pentatonix recordings, stills, fonts or third-party binaries are included.

Run the commands from this folder using Python 3.12 in a virtual environment. The reference build used NumPy 2.3.5, SciPy 1.17.0 and skia-python 144.1.

## Practice audio

Only NumPy and SciPy are needed for this route.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python check.py
python export_web.py
```

The exporter writes 14 synchronized, 24 kHz mono PCM WAVs to `build/audio/`. Choose another folder with `--output`. Each filename combines the exercise number with the zero-based voice index in `timeline.py`. All parts in an exercise start together, including any leading rests. The exporter tapers the loop boundaries and checks peak levels for every combination of voices.

| Exercise | Lesson time in seconds | Parts | Loop length |
| --- | --- | --- | --- |
| Common tone | 21–25 | 1, 2, 3 | 4 s |
| Bass and replies | 54–58 | 0, 1, 2, 3 | 4 s |
| Pickup | 72.5–77 | 0, 2, 3 | 4.5 s |
| Expressive release | 94–98 | 0, 1, 3 | 4 s |

For an even delivery of the last melody, play `4-even.wav` from seconds 86–90 in place of `4-0.wav`. The optional command `python timeline.py` writes the full event list to `build/notes.json`.

## Video lesson

The edit uses the 2016 Pentatonix music video of Leonard Cohen’s “Hallelujah”. Supply a copy you have permission to use, with its original timing and stereo audio. The time map assumes the approximately 5:05 cut at 1920 × 1012 and 24000/1001 frames per second. An additional bumper, an edited opening or a different performance will shift the annotations. Confirm the first phrase against the cue at 37.53 seconds before rendering.

Install FFmpeg and FFprobe on your system path. FFmpeg needs the libx264 and AAC encoders and the ebur128 filter with true peak measurement. Allow at least 4 GB of free space for the local frame cache and outputs.

Use your own licensed font files. The display face in the reference build is Cormorant Garamond at weight 560. A static instance near that weight also works. Bravura supplies the music symbols and can be either `Bravura.otf` or `Bravura.ttf`.

```text
inputs/
  recording.mp4
  fonts/
    OpenSans-Regular.ttf
    OpenSans-Semibold.ttf
    OpenSans-Bold.ttf
    DejaVuSans.ttf
    DejaVuSans-Bold.ttf
    DejaVuSansMono.ttf
    CormorantGaramond.ttf
    Bravura.otf
```

After installing NumPy and SciPy as above, prepare the local media and check sample frames.

```sh
python -m pip install skia-python==144.1
python check.py --inputs
python prepare.py
python mix.py
python movie.py still 2.5 7.4 22 55.25 92.5 111.3
```

Inspect the JPEGs in `build/`, especially the staff glyphs, caption widths and vocal entrances. Then render and verify the movie.

```sh
python movie.py render
python check.py --output
```

The result is `build/Hallelujah.mp4`, a 1920 × 1080, 24 fps video with 11 chapters and 48 kHz stereo audio. Rerunning the scripts overwrites their generated files. Git ignores `inputs/` and `build/`. Keep any sharing of the finished media within the scope of your permissions.

## Editing the lesson

- `timeline.py` defines the source offsets, exercise windows and 81 rehearsal notes. The score uses MIDI note numbers and absolute lesson seconds.
- `analysis_data.py` contains selected pitch estimates from the finished recording, the teaching text and the layout of each exercise. Vocal lines can overlap in the mix, so some assignments are approximate.
- `chapters.txt` contains FFmpeg chapter metadata in milliseconds. Keep the chapter boundaries aligned with the lesson timeline.
- `render.py` synthesizes each voice from harmonics, vowel resonances and time-varying dynamics. `synth.py` arranges these voices. `mix.py` adds the two original bell cues and the supplied stereo excerpts.
- `prepare.py` extracts the five excerpts and two title frames. `movie.py` draws the panels, score, pitch lanes and level displays. The level displays during performance excerpts measure the combined stereo mix.
