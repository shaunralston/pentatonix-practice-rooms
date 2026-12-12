"""Validate the web score, links, diagrams, and WAVs with the standard library."""
import json
import struct
import wave
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

WEB = Path(__file__).resolve().parent / 'web'


class Assets(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for attr in ('src', 'href'):
            url = attributes.get(attr, '')
            if url.startswith('./'):
                assert (WEB / url).is_file(), url
        if tag == 'button':
            assert 'id' in attributes or 'data-lesson' in attributes


Assets().feed((WEB / 'index.html').read_text())
for path in WEB.glob('*.svg'):
    ET.parse(path)

notes = json.loads((WEB / 'score.js').read_text().split('const notes = ')[1].rstrip(';\n'))
assert len(notes) == 4
n_tracks = 0
for i, (parts, length) in enumerate(zip(notes, [4, 4, 4.5, 4]), start=1):
    for part, events in parts.items():
        previous = 0
        for start, end, midi in events:
            assert previous <= start < end <= length
            assert 0 < midi < 128
            previous = end
    for name in list(parts) + (['even'] if i == 4 else []):
        with wave.open(str(WEB / 'audio' / f'{i}-{name}.wav')) as wav:
            count = wav.getnframes()
            assert wav.getframerate() == 24000
            assert count == 24000 * length
            assert wav.getsampwidth() == 2 and wav.getnchannels() == 1
            samples = struct.unpack(f'<{count}h', wav.readframes(count))
        assert samples[0] == samples[-1] == 0
        assert max(abs(n) for n in samples) < 32767
        for start, end, _ in parts['0' if name == 'even' else name]:
            assert max(abs(n) for n in samples[round(start*24000):round(end*24000)]) > 200
        n_tracks += 1
assert n_tracks == 14
print('Verified the local assets, four scores, and 14 synthesized tracks.')
