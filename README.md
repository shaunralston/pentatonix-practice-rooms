# Pentatonix practice rooms

Two independent studies for singers and vocal ensembles. Pick a room, press **Play**, and solo a part. Each browser player follows a short score in sync with synthesized rehearsal audio.

| [Carol of the Bells](https://bells-practice.shaunralston.chatgpt.site/) | [Hallelujah](https://hallelujah-practice.shaunralston.chatgpt.site/) |
| --- | --- |
| [![Carol of the Bells opening motif](carol-of-the-bells/web/preview.png)](https://bells-practice.shaunralston.chatgpt.site/) | [![Hallelujah common tone](hallelujah/web/preview.png)](https://hallelujah-practice.shaunralston.chatgpt.site/) |
| Try three exercises on cross-rhythm, parallel tenths and close thirds. | Try four exercises on harmony, lead transitions, timing and emotional phrasing. |
| [Project](carol-of-the-bells/) · [PDF score](carol-of-the-bells/scores/Rehearsal-score.pdf) · [MusicXML](carol-of-the-bells/scores/Carol-of-the-Bells.musicxml) | [Project](hallelujah/) · [PDF rehearsal sheet](hallelujah/web/Hallelujah-rehearsal.pdf) |

## Run the rooms locally

The players are static HTML, CSS, and JavaScript. Serve the repository from its root with any local web server. Python 3 includes one.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [Carol of the Bells](http://localhost:8000/carol-of-the-bells/web/) or [Hallelujah](http://localhost:8000/hallelujah/web/) in a current browser. The players use Web Audio and start on a user gesture. They need no accounts, API keys, microphone access, or build step.

## How to use the source

Each project keeps its complete player in `web/`. To host a single room, copy that folder to a static web host and update the canonical address and social preview links in its HTML. The project READMEs cover the musical data, audio generation and tests.

The [Carol of the Bells lesson](carol-of-the-bells/lesson/) and [Hallelujah lesson](hallelujah/lesson/) directories contain the code and chapter timing for the companion video workshops. Generating a video requires your own permitted copy of the referenced performance. Original artist recordings, footage, and rendered videos are excluded.

## Music credits

- **Carol of the Bells** draws on Mykola Leontovych’s *Shchedryk*. The listening reference is Pentatonix on Hallmark Channel’s *Home & Family*.
- **Hallelujah** was written by Leonard Cohen. The listening reference is the 2016 Pentatonix music video.

The exercises simplify selected musical passages for practice. Voice labels describe musical roles. Pitch cues are estimates from the ensemble mixes. These materials are independent of Pentatonix and the rights holders.
