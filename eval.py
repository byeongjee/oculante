import struct
import subprocess
import time
import zlib
from pathlib import Path

from evaluation.benchmark import Benchmark, Parameter

IMAGES = "oculante-images"
IMAGE_COUNT = 30
WIDTH = 6000
HEIGHT = 4000
RIGHT_KEY_CODE = 124
Q_KEY_CODE = 12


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


def press(pid: int, key_code: int) -> None:
    subprocess.run(
        [
            "osascript",
            "-e",
            'tell application "System Events"',
            "-e",
            f"set frontmost of (first process whose unix id is {pid}) to true",
            "-e",
            f"key code {key_code}",
            "-e",
            "end tell",
        ],
        check=True,
    )


def drive(pid: int, parameters: dict[str, Parameter]) -> None:
    time.sleep(float(parameters["startup_s"]))
    for _ in range(int(parameters["keys"])):
        press(pid, RIGHT_KEY_CODE)
        time.sleep(float(parameters["interval_s"]))
    press(pid, Q_KEY_CODE)


BENCHMARK = Benchmark(
    crate="oculante",
    manifest="benchmarks/oculante/Cargo.toml",
    inputs={IMAGES: write_images},
    parameters={"startup_s": 3.0, "keys": 8, "interval_s": 1.5},
    args=args,
    drive=drive,
)
