"""Render the 76-second workshop from a local, aligned broadcast recording."""

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "source"
sys.path.insert(0, str(SOURCE))

FPS = 30
WIDTH, HEIGHT = 1024, 576
# (broadcast in-point in seconds, length in frames)
CLIPS = ((0.10, 294), (34.42, 321))


def extract(media, offset, work):
    """Decode only the two required video clips. Keep scratch data outside the repo."""
    for number, (start, frames) in enumerate(CLIPS):
        target = work / f"clip-{number}.bgra"
        filters = (
            f"fps={FPS},scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-ss",
                str(start + offset),
                "-i",
                str(media),
                "-map",
                "0:v:0",
                "-an",
                "-vf",
                filters,
                "-frames:v",
                str(frames),
                "-f",
                "rawvideo",
                "-pix_fmt",
                "bgra",
                str(target),
            ],
            check=True,
        )
        if target.stat().st_size != WIDTH * HEIGHT * frames * 4:
            raise ValueError(
                f"Clip {number + 1} is incomplete. Check the source duration and --offset."
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--media", required=True, type=Path, help="Local broadcast with audio and video"
    )
    parser.add_argument(
        "--fonts", required=True, type=Path, help="Font folder listed in README.md"
    )
    parser.add_argument("--output", required=True, type=Path, help="New .mp4 file")
    parser.add_argument(
        "--offset", type=float, default=0, help="Seconds before broadcast zero in input"
    )
    args = parser.parse_args()

    if not args.media.is_file() or not args.fonts.is_dir():
        parser.error("Supply an existing media file and font directory.")
    if args.output.suffix.lower() != ".mp4" or args.output.exists():
        parser.error("Choose a new .mp4 path. Existing files are never replaced.")
    if not args.output.parent.is_dir():
        parser.error("The output directory does not exist.")
    if not (math.isfinite(args.offset) and args.offset >= 0):
        parser.error("The offset must be a nonnegative number of seconds.")
    if not shutil.which("ffmpeg"):
        parser.error("Install FFmpeg and make sure ffmpeg is on PATH.")

    import mix
    import viz

    with TemporaryDirectory(prefix="bells-lesson-") as folder:
        work = Path(folder)
        viz.load_fonts(args.fonts)
        extract(args.media.resolve(), args.offset, work)
        mix.master(args.media.resolve(), args.offset, CLIPS, FPS, work)
        result = work / "workshop.mp4"
        viz.render(work, CLIPS, FPS, result)
        with result.open("rb") as src, args.output.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    print(f"Saved {args.output.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
