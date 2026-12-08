import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

from evaluation.benchmark import Benchmark, Parameter

IMAGES = "oculante-images"
IMAGE_COUNT = 30
WIDTH = 6000
HEIGHT = 4000
MACOS_KEY_CODES: dict[str, int] = {"Right": 124, "q": 12}


def chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data))
    )


def write_png(path: Path, index: int) -> None:
    row: bytes = b"\x00" + bytes(
        (x * (index + 1) + channel * 85) % 256
        for x in range(WIDTH)
        for channel in range(3)
    )
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * HEIGHT))
        + chunk(b"IEND", b"")
    )


def write_images(path: Path) -> None:
    path.mkdir()
    for index in range(IMAGE_COUNT):
        write_png(path / f"{index:02d}.png", index)


def args(
    inputs: dict[str, Path], sink: Path, parameters: dict[str, Parameter]
) -> list[str]:
    return [str(inputs[IMAGES] / "00.png")]


def press_macos(pid: int, key: str) -> None:
    subprocess.run(
        [
            "osascript",
            "-e",
            'tell application "System Events"',
            "-e",
            f"set frontmost of (first process whose unix id is {pid}) to true",
            "-e",
            f"key code {MACOS_KEY_CODES[key]}",
            "-e",
            "end tell",
        ],
        check=True,
    )


def press_linux(pid: int, key: str) -> None:
    window: str = subprocess.run(
        ["xdotool", "search", "--onlyvisible", "--pid", str(pid)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    subprocess.run(["xdotool", "windowfocus", "--sync", window, "key", key], check=True)


def press(pid: int, key: str) -> None:
    if sys.platform == "darwin":
        press_macos(pid, key)
    else:
        press_linux(pid, key)


def drive(pid: int, parameters: dict[str, Parameter]) -> None:
    time.sleep(float(parameters["startup_s"]))
    for _ in range(int(parameters["keys"])):
        press(pid, "Right")
        time.sleep(float(parameters["interval_s"]))
    press(pid, "q")


BENCHMARK = Benchmark(
    crate="oculante",
    manifest="benchmarks/oculante/Cargo.toml",
    inputs={IMAGES: write_images},
    parameters={"startup_s": 3.0, "keys": 8, "interval_s": 1.5},
    args=args,
    drive=drive,
    trigger_at_s=9.0,
)
