"""Extract local title frames and cache only the five excerpts used by the video."""

import subprocess

from paths import BUILD, RECORDING
from timeline import FPS, cuts


def extract(seconds, path, frames, *filters):
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-threads",
        "2",
        "-ss",
        str(seconds),
        "-i",
        str(RECORDING),
        "-map",
        "0:v:0",
        "-an",
        "-frames:v",
        str(frames),
        *filters,
        str(path),
    ]
    subprocess.run(cmd, check=True)
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing frame at {seconds} seconds")


def main():
    BUILD.mkdir(exist_ok=True)
    for name, t in [("wide", 120.10), ("last", 262.00)]:
        extract(t, BUILD / f"{name}.png", 1)
    for i, (a, b, offset) in enumerate(cuts):
        filename = BUILD / f"v{i}.bgra"
        count = round((b - a) * FPS)
        extract(
            offset,
            filename,
            count,
            "-vf",
            f"fps={FPS},scale=1096:578:flags=lanczos",
            "-threads",
            "2",
            "-pix_fmt",
            "bgra",
            "-f",
            "rawvideo",
        )
        if filename.stat().st_size != count * 1096 * 578 * 4:
            raise ValueError(f"Incomplete clip at source second {offset}")


if __name__ == "__main__":
    main()
