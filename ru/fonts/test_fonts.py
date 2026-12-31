#!/usr/bin/env python3
"""Run from the root of a localized checkout. Only a host C compiler is needed."""

from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fonts import HERE, FONTS, SOURCE, extract, masks, measure


def build(folder):
    source = SOURCE.read_bytes().decode("latin-1")
    arrays = Path(folder) / "arrays.c"
    arrays.write_text(
        '#include "u8g2.h"\n' + "\n".join(extract(source, f)[0][0] for f in FONTS),
        encoding="ascii",
    )
    exe = Path(folder) / "render"
    lib = SOURCE.parent
    subprocess.run(
        [
            "cc",
            "-std=c11",
            "-ffunction-sections",
            "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections",
            "-I",
            lib,
            HERE / "render.c",
            arrays,
            lib / "u8g2_font.c",
            lib / "u8x8_8x8.c",
            "-o",
            exe,
        ],
        check=True,
    )
    return exe


def render(exe, font, strings):
    index = list(FONTS).index(font)
    result = subprocess.run(
        [exe],
        input="".join(f"{index}{s}\n" for s in strings),
        capture_output=True,
        check=True,
        encoding="utf-8",
    )
    lines = iter(result.stdout.splitlines())
    for text in strings:
        width = int(next(lines))
        assert width == measure(text, font), (font, text, width, measure(text, font))
        yield [next(lines) for _ in range(11)]


def main():
    with tempfile.TemporaryDirectory() as folder:
        exe = build(folder)
        for font in FONTS:
            samples = [
                "Настройки",
                "Ещё действия",
                "«Файл №2»",
                "ОК / Отмена",
                "12:45…",
            ]
            glyphs = list(masks(font))
            characters = [chr(c) for c, _, _ in glyphs] + [
                chr(c) for c in range(32, 127)
            ]
            images = list(render(exe, font, characters + samples))
            for (code, (width, height, _, y, _), rows), image in zip(glyphs, images):
                expected = ["." * 128 for _ in range(11)]
                for i, row in enumerate(rows):
                    mask = f"{row:0{width}b}".replace("0", ".").replace("1", "#")
                    expected[9 - height - y + i] = mask.ljust(128, ".")
                assert image == expected, (font, chr(code), image, expected)
            print(f"{font}: {len(glyphs)} masks, {len(images)} widths OK")
            if "--show" in sys.argv:
                for row in images[-len(samples)]:
                    print(
                        row.rstrip(".")
                        .replace(".", " ")
                        .replace("#", "██")
                        .replace(" ", "  ")
                    )


if __name__ == "__main__":
    main()
