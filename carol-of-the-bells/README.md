# Carol of the Bells

[Open the practice room](https://bells-practice.shaunralston.chatgpt.site/) · [Print the rehearsal score](scores/Rehearsal-score.pdf) · [Edit the MusicXML](scores/Carol-of-the-Bells.musicxml)

An independent a cappella study of the opening of [Pentatonix performing on Hallmark Channel’s *Home & Family*](https://www.hallmarkchannel.com/home-and-family/videos/pentatonix-perform-carol-of-the-bells). Choose a four-bar exercise, press **Play**, then select a part to hear it alone. **All parts** restores the ensemble. Each loop lasts 7.5 seconds at 96 BPM in 3/4.

| Exercise | Bars | Broadcast cue | What to practice |
| --- | --- | --- | --- |
| A · Two against three | 1–4 | 0:01 | Count six equal subdivisions. Place the three Gs on 1, 3 and 5 and the two “ts” attacks on 1 and 4. |
| B · Parallel tenths | 5–8 | 0:04 | Sing each line alone. Rejoin at bar 7 and turn together on F4 above D3. |
| C · Close thirds | 9–12 | 0:08 | Tune B-natural up to C in the lower line. Match vowel changes as the bass enters in bar 11. |

The score uses concert pitch in C minor. The five labels describe musical roles. The practice reduction simplifies rhythms and extends some holds. The guide synthesizes every sound locally during generation. It contains no samples from the broadcast.

## Run locally

From the `carol-of-the-bells` directory, serve the static files with any HTTP server. For example, with Python 3 installed, run

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory web
```

Open [localhost:8000](http://localhost:8000). The browser starts Web Audio on the first press of **Play**. A part that rests throughout the current exercise is disabled. On small screens the stave scrolls with playback.

The entire [web folder](web/) can also be served from a subdirectory. Keep its files together. Local scripts, CSS and the icon use relative paths. The canonical URL and share-card metadata point to the published practice room. Update them in [index.html](web/index.html) for a different public address.

## Edit or regenerate the room

No build step is needed to play. [player.js](web/player.js) controls transport, soloing, highlighting and the playhead. Edit the interface in [index.html](web/index.html) and [style.css](web/style.css). Keep manual edits outside the two generated score markers.

[Bars](data/bars.json) are the editable musical input. Each bar holds five lists in upper, lower, pulse, bass and percussion order. Entries pair a MIDI pitch with a duration in quarter beats. A null pitch is a rest. MIDI 42 represents the short “ts.” Each part totals three beats per bar.

To change notes, install the optional generator dependencies in a virtual environment. The following commands use Python 3.12 and a POSIX shell.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r source/requirements.txt
python source/build.py
python source/test_web.py
```

- [plan.py](source/plan.py) adds warm-ups and repeated bars and writes the timed [lesson events](data/score.json).
- [render.py](source/render.py) synthesizes pitched voices and percussion. [notation.py](source/notation.py) writes MusicXML and uses Verovio to engrave the SVG.
- [build.py](source/build.py) updates the MusicXML, lesson events, embedded SVG and `web/practice-data.js`. That generated file contains playhead coordinates and five mono tracks at 24 kHz. Each track contains all three loops, with long stretches of silence omitted from the stored data.
- [test_web.py](source/test_web.py) checks relative assets, timing, highlights, audio and rests using the Python standard library.

The existing score layout, web player and lesson cues assume three four-bar exercises at 96 BPM. If you change the form or tempo, revise these together. Review the exercise instructions and static preview image after musical edits.

## Optional print and video outputs

The checked-in PDF is ready to print. To regenerate it, install Inkscape on your PATH and supply a local font directory with the variable Cormorant Garamond file named `CormorantGaramond.ttf` plus `OpenSans-Regular.ttf`, `OpenSans-Semibold.ttf` and `OpenSans-Bold.ttf`. After installing the generator dependencies, run

```sh
python -m pip install reportlab fonttools pymupdf
python source/print_score.py --fonts "$HOME/Fonts"
```

The [video lesson instructions](lesson/README.md) cover the optional 76-second workshop, which uses your own local copy of the aligned performance. Check the cut and cue times against your recording.

## Credits and assets

The traditional Ukrainian melody is heard in Mykola Leontovych’s *Shchedryk*. The listening reference is Pentatonix on Hallmark Channel’s *Home & Family*. The broadcast cues identify selected phrases by ear. This study is independent of the performers and broadcaster.

The repository includes the original practice reduction, synthesized guides, code, notation and a typographic share card. Performance footage, original audio, artist stills, standalone font files and third-party tools are excluded. Obtain any permissions needed for your own use or distribution of a rendered lesson.
