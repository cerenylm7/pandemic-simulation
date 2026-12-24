"""Record docs/demo.gif from the real app on a running Android emulator.

Start the API (`uv run pandemic-sim serve`), install and open the app (`flutter run`), then:

    uv run --group demo python scripts/record_demo.py --adb <path to adb>

The script taps through the app by button label and takes screenshots. Nothing is staged:
the caption shows the real elapsed time, and the GIF plays at a constant, stated speed.
"""

from __future__ import annotations

import argparse
import io
import re
import subprocess
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

APP = "com.example.pandemi_uyg"
WIDTH, CAPTION = 360, 34


class Phone:
    def __init__(self, adb: str) -> None:
        self.adb = adb

    def run(self, *args: str) -> bytes:
        return subprocess.run([self.adb, *args], check=True, capture_output=True).stdout

    def screenshot(self) -> Image.Image:
        return Image.open(io.BytesIO(self.run("exec-out", "screencap", "-p"))).convert("RGB")

    def find(self, label: str) -> tuple[int, int] | None:
        """Centre of the first element whose text or description starts with `label`."""
        self.run("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        tree = self.run("exec-out", "cat", "/sdcard/ui.xml").decode("utf-8")
        match = re.search(
            rf'(?:text|content-desc)="{re.escape(label)}[^>]*?'
            r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
            tree,
        )
        if match is None:
            return None
        left, top, right, bottom = map(int, match.groups())
        return (left + right) // 2, (top + bottom) // 2

    def wait_for(self, label: str, timeout: float = 90) -> tuple[int, int]:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                if point := self.find(label):
                    return point
            except subprocess.CalledProcessError:
                pass  # the screen was changing while it was read
            time.sleep(0.3)
        raise TimeoutError(f"{label!r} did not appear within {timeout:.0f} s")

    def tap(self, label: str) -> None:
        x, y = self.wait_for(label)
        self.run("shell", "input", "tap", str(x), str(y))

    def back(self) -> None:
        self.run("shell", "input", "keyevent", "BACK")


class Recorder(threading.Thread):
    def __init__(self, phone: Phone) -> None:
        super().__init__(daemon=True)
        self.phone = phone
        self.frames: list[tuple[float, Image.Image]] = []
        self.stopping = threading.Event()

    def run(self) -> None:
        start = time.monotonic()
        while not self.stopping.is_set():
            moment = time.monotonic() - start
            image = self.phone.screenshot()
            size = (WIDTH, round(image.height * WIDTH / image.width))
            self.frames.append((moment, image.resize(size, Image.Resampling.LANCZOS)))

    def stop(self) -> list[tuple[float, Image.Image]]:
        self.stopping.set()
        self.join()
        return self.frames


def tour(phone: Phone) -> None:
    phone.tap("Dataset")
    phone.wait_for("Patients")
    time.sleep(3)
    phone.back()
    phone.tap("Simulation")
    phone.tap("Run simulation")
    time.sleep(PLAYBACK_WAIT)
    phone.back()
    phone.tap("Explanations")
    phone.tap("Explain this patient")
    phone.tap("LIME")
    time.sleep(5)


PLAYBACK_WAIT = 45  # seconds for the page to load and play all 30 days on the emulator


def write_gif(frames: list[tuple[float, Image.Image]], speed: float, path: Path) -> None:
    font = ImageFont.load_default(size=15)
    images, durations = [], []
    for index, (moment, screen) in enumerate(frames):
        following = frames[index + 1][0] if index + 1 < len(frames) else moment + 2 * speed
        canvas = Image.new("RGB", (WIDTH, screen.height + CAPTION), "#202124")
        canvas.paste(screen, (0, CAPTION))
        text = f"Real time {moment:4.0f} s   ·   played {speed:g}x faster"
        ImageDraw.Draw(canvas).text((WIDTH / 2, CAPTION / 2), text, "white", font=font, anchor="mm")
        images.append(canvas.quantize(96, dither=Image.Dither.NONE))
        durations.append(max(20, round((following - moment) * 1000 / speed)))
    path.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        path, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=True
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--speed", type=float, default=3)
    parser.add_argument("--output", type=Path, default=Path("docs/demo.gif"))
    args = parser.parse_args()

    phone = Phone(args.adb)
    phone.run("shell", "am", "force-stop", APP)
    phone.run("shell", "am", "start", "-n", f"{APP}/.MainActivity")
    phone.wait_for("Dataset")
    recorder = Recorder(phone)
    recorder.start()
    time.sleep(2)
    try:
        tour(phone)
    finally:
        frames = recorder.stop()
    write_gif(frames, args.speed, args.output)
    megabytes = args.output.stat().st_size / 1e6
    print(f"{args.output}: {len(frames)} frames, {frames[-1][0]:.0f} s real, {megabytes:.1f} MB")


if __name__ == "__main__":
    main()
