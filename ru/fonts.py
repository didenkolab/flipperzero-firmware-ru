#!/usr/bin/env python3
"""Extend the stock Flipper u8g2 fonts without replacing their Latin glyphs."""

import ast
from functools import lru_cache
from itertools import groupby
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().with_name("fonts")
SOURCE = Path("lib/u8g2/u8g2_fonts.c")
FONTS = {
    "primary": "helvB08_tr",
    "secondary": "haxrcorp4089_tr",
    "keyboard": "profont11_mr",
}
HEADER = 23  # u8g2_font.c, through start_pos_unicode


def masks(font):
    seen = set()
    for line in (HERE / "letters.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        char, descent, normal, *variants = line.split()
        if char in seen or len(char) != 1:
            raise ValueError(f"Invalid or duplicate character: {char}")
        seen.add(char)
        mono, bold = (variants + ["-", "-"])[:2]
        rows = list(
            bytes.fromhex(mono if mono != "-" and font == "keyboard" else normal)
        )
        y = -int(descent)
        if font == "primary" and bold != "-":
            rows = list(bytes.fromhex(bold))
        elif font == "primary":
            # Thicken stems and match the 8/6-pixel cap and lowercase heights.
            rows = [r | (r << 1) for r in rows]
            if char.isalpha() and len(rows) + y < 8:
                rows.insert(1, rows[1])
        w = max(rows).bit_length()
        advance = w + 1
        if font == "keyboard":
            # Keep every glyph inside ProFont's 6x11 mono cell.
            if w > 5:
                raise ValueError(f"Missing mono mask: {char}")
            rows = (
                [0] * (9 - len(rows) - y) + [r << (6 - w) for r in rows] + [0] * (2 + y)
            )
            w, y, advance = 6, -2, 6
        yield ord(char), (w, len(rows), 0, y, advance), rows
    expected = set("Ёё" + "".join(chr(c) for c in range(0x410, 0x450)))
    if not expected <= seen:
        raise ValueError(f"Missing letters: {expected - seen}")


def encode(header, metrics, rows):
    """Write a u8g2 glyph. Its pixels use alternating zero/one run lengths."""
    w, h, _, y, _ = metrics
    bottom = int.from_bytes(header[12:13], "big", signed=True)
    if w > header[9] or h + y > header[10] + bottom or y < bottom:
        raise ValueError(f"Glyph exceeds stock font dimensions: {metrics}")
    stream = pos = 0

    def put(value, bits):
        nonlocal stream, pos
        if not 0 <= value < 1 << bits:
            raise ValueError(f"{value} does not fit {bits} bits")
        stream |= value << pos
        pos += bits

    for i, value in enumerate(metrics):
        bits = header[4 + i]
        put(value + ((1 << (bits - 1)) if i >= 2 else 0), bits)
    zeros, ones = header[2:4]
    pixels = "".join(f"{r:0{w}b}" for r in rows)
    runs = []
    offset = 0
    while offset < len(pixels):
        a = b = 0
        while offset < len(pixels) and pixels[offset] == "0" and a < (1 << zeros) - 1:
            a += 1
            offset += 1
        while offset < len(pixels) and pixels[offset] == "1" and b < (1 << ones) - 1:
            b += 1
            offset += 1
        runs.append((a, b))
    for (a, b), group in groupby(runs):
        put(a, zeros)
        put(b, ones)
        n = len(list(group))
        put((1 << (n - 1)) - 1, n)
    return stream.to_bytes((pos + 7) // 8, "little")


def extend(data, font):
    # 8-bit glyphs are followed by two zero bytes and the Unicode index.
    offset = HEADER + int.from_bytes(data[21:23], "big")
    if data[offset - 2 :] != b"\0\0\0\4\xff\xff\0\0":
        raise ValueError(f"{font}: expected the unmodified stock ASCII font")
    result = bytearray(data[: offset - 2])
    groups = []
    block = bytearray()
    for code, metrics, rows in sorted(masks(font)):
        payload = encode(data, metrics, rows)
        if code < 256:
            result.extend((code, len(payload) + 2))
            result.extend(payload)
        else:
            if len(block) > 160:
                groups.append((previous, block))
                block = bytearray()
            block.extend(code.to_bytes(2, "big"))
            block.append(len(payload) + 3)
            block.extend(payload)
            previous = code
        result[0] += 1
    groups.append((0xFFFF, block))
    result.extend(b"\0\0")
    result[21:23] = (len(result) - HEADER).to_bytes(2, "big")
    delta = 4 * len(groups)
    for last, glyphs in groups:
        result.extend(delta.to_bytes(2, "big") + last.to_bytes(2, "big"))
        delta = len(glyphs)
    return bytes(result) + b"".join(g for _, g in groups) + b"\0\0"


def extract(source, font):
    name = "u8g2_font_" + FONTS[font]
    match = re.search(
        rf'const uint8_t {name}\[(\d+)\] U8G2_FONT_SECTION\(\s*"{name}"\) =\s*'
        r'((?:"(?:\\.|[^"\\])*"\s*)+);',
        source,
    )
    if not match:
        raise ValueError(f"Can't find {name} in {SOURCE}")
    parts = re.findall(r'"(?:\\.|[^"\\])*"', match[2])
    data = b"".join(ast.literal_eval("b" + part) for part in parts) + b"\0"
    if len(data) != int(match[1]):
        raise ValueError(f"{name}: declaration and data size differ")
    return match, data


@lru_cache(maxsize=3)
def metrics(font):
    """Get glyph advances and their right edges, including the stock ASCII."""
    _, data = extract(SOURCE.read_text(encoding="latin-1"), font)
    result = {}
    offset = HEADER
    while data[offset + 1]:
        char, length = data[offset : offset + 2]
        value = int.from_bytes(data[offset + 2 : offset + length], "little")
        fields = []
        for i, bits in enumerate(data[4:9]):
            raw = value & ((1 << bits) - 1)
            fields.append(raw - ((1 << (bits - 1)) if i >= 2 else 0))
            value >>= bits
        width, _, x, _, advance = fields
        result[chr(char)] = advance, width + x if width else advance
        offset += length
    for code, (width, _, x, _, advance), _ in masks(font):
        result[chr(code)] = advance, width + x
    return result


def measure(text, font="secondary"):
    """Return max pixel width of plain lines per u8g2_GetUTF8Width."""
    table = metrics(font)
    lines = text.split("\n")
    return max(
        (sum(table[c][0] for c in s[:-1]) + table[s[-1]][1] if s else 0) for s in lines
    )


def main():
    # Read as Latin-1 to preserve existing font copyright headers byte for byte.
    source = SOURCE.read_bytes().decode("latin-1")
    for font in FONTS:
        match, original = extract(source, font)
        data = extend(original, font)
        encoded = [f"\\{b:03o}" for b in data[:-1]]
        literals = "\n    ".join(
            '"' + "".join(encoded[i : i + 24]) + '"' for i in range(0, len(encoded), 24)
        )
        source = (
            source[: match.start(1)]
            + str(len(data))
            + source[match.end(1) : match.start(2)]
            + literals
            + source[match.end(2) :]
        )
        if extract(source, font)[1] != data:
            raise ValueError(f"{font}: generated C data did not round-trip")
        print(f"{FONTS[font]}: {len(original)} -> {len(data)} bytes")
    subprocess.run(["git", "apply", str(HERE / "utf8.patch")], check=True)
    SOURCE.write_bytes(source.encode("latin-1"))


if __name__ == "__main__":
    main()
