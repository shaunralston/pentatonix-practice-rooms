# Hallelujah

[Open the practice room](https://hallelujah-practice.shaunralston.chatgpt.site/) · [Print the one-page rehearsal sheet](web/Hallelujah-rehearsal.pdf) · [View the reference recording](https://music.apple.com/us/music-video/hallelujah/1167750688)

The four loops follow the vocal lessons in the 1:54 workshop. Each link opens the selected exercise. Press **Play** to hear the full mix, **Solo** to learn one line, or the speaker button to mute a part and sing it yourself. **Full mix** restores all voices. Tap the score or drag the playhead to seek.

| Exercise | Lesson | What to try |
| --- | --- | --- |
| [Harmony](https://hallelujah-practice.shaunralston.chatgpt.site/#harmony) | 0:13 | Hold B♭3 on “oo” while the chord changes from E♭ major to G minor. |
| [Lead handoff](https://hallelujah-practice.shaunralston.chatgpt.site/#handoff) | 0:46 | Answer on count 4 as the bass keeps moving. Listen for the space between Scott’s last vowel and Avi’s entrance. |
| [Timing](https://hallelujah-practice.shaunralston.chatgpt.site/#timing) | 1:08 | Follow Kirstin’s pickup. Enter before the bass and arrive together on F4 over B♭2. |
| [Phrasing](https://hallelujah-practice.shaunralston.chatgpt.site/#phrasing) | 1:26 | Solo the lead and switch between **Even** and **Shaped**. Hear the swell and the space left after G4. |

## Local playback and checks

From this directory, run the following command. Open [localhost:8000](http://localhost:8000).

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory web
```

Use Python 3 and Node.js 18 or later for the following checks. They require no packages.

```sh
python3 check_room.py
node test-player.cjs
```

The Python check validates the score and all 14 synthesized audio files. The Node test simulates the DOM and audio clock to exercise the player controls. Browser playback still depends on the visitor’s device and sound settings.

## Editing the music

[score.js](web/score.js) stores onsets, releases and MIDI pitches in seconds relative to each loop. [player.js](web/player.js) maps those events to voice controls and the shared audio clock. The timing exercise expands its first half-second visually. The shaped release leaves 0.45 seconds for a breath. The even lead extends its last note to 3.94 seconds.

The [lesson generator](lesson/) uses the same rehearsal notes. Run `python3 lesson/export_score.py` to refresh the chart after editing the timeline. For audio, follow the generator’s Python setup and run `python3 lesson/export_web.py --output web/audio`. If you change the exercise structure, also check the voice labels, chart geometry, filename mapping and phrasing comparison in the player.

The listening reference is Pentatonix’s 2016 recording of Leonard Cohen’s “Hallelujah.” The web audio is original synthesis. The parts are short practice reductions based on listening to the mixed recording. The display lettering uses Cormorant Garamond and the notation uses Bravura.
