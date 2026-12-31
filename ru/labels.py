#!/usr/bin/env python3
"""Install a host-side text layer between the stock XBM and heatshrink stages."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fonts

HERE = Path(__file__).resolve().parent
ASSETS = Path("assets")
ICON = Path("scripts/flipper/assets/icon.py")
HOST = Path("build/ru-labels")


# Inclusive rectangles in screen coordinates. y is the first baseline.
# Default is left aligned, R right, C centered, B bold, I inverse, T tiny.
def rows(x, right, y, labels, flags=""):
    result = []
    for i, text in enumerate(labels):
        base = y + 11 * i
        result.append((x, base - 8, right, base + 1, base, flags, text))
    return result


def layouts():
    slides = [
        rows(78, 118, 31, ["Привет!", "Нажми →"], "C"),
        rows(3, 55, 28, ["Расскажу", "о себе →"]),
        rows(58, 122, 25, ["Я Флиппер,", "кибердельфин", "из твоего", "кармана →"]),
        rows(66, 120, 25, ["Чем чаще", "мы вместе,", "тем я", "умнее →"]),
        rows(3, 68, 25, ["Читай, пиши", "и эмулируй", "со мной →"]),
        rows(3, 65, 25, ["Мой уровень", "и настроение", "смотри в", "«Паспорте»"]),
    ]
    # Also clear the leading, interline and trailing ink on the old slides.
    for i, labels in enumerate(slides):
        x, _, right = labels[0][:3]
        top, bottom = [(20, 52), (16, 50), (17, 60), (17, 60), (17, 50), (17, 60)][i]
        yield f"slideshow/first_start/frame_{i:02}.png", 128, 64, [
            (x, top, right, bottom, top, "", ""),
            *labels,
        ]
    yield "slideshow/update_default/frame_00.png", 128, 64, [
        (54, 14, 127, 23, 22, "R", "Обновление"),
        (85, 26, 125, 35, 35, "CBI", "Готово"),
    ]
    more = (89, 34, 112, 43, 42, "C", "Ещё")
    notices = {
        "NewMail": (4, [*rows(82, 125, 15, ["Новое", "письмо!"], "CB"), more]),
        "NoDb": (4, [*rows(42, 122, 15, ["На SD-карте", "нет баз данных"], "R"), more]),
        "SdBad": (2, rows(42, 122, 15, ["Не удалось", "подключить SD"], "R")),
        "SdOk": (4, rows(42, 122, 15, ["Данные будут", "храниться на SD"], "R")),
        "Url": (4, [(66, 6, 122, 15, 14, "R", "Перейди на")]),
    }
    for name, (count, labels) in notices.items():
        for i in range(count):
            yield f"dolphin/blocking/L0_{name}_128x51/frame_{i}.png", 128, 51, labels
    yield "icons/ErasePin/Erase_pin_128x64.png", 128, 64, [
        *rows(57, 127, 9, ["Стереть PIN и", "внутр. память?"], "C"),
        (59, 26, 98, 35, 34, "R", "Выход ="),
        (59, 52, 118, 62, 61, "CI", "Сброс: держи"),
    ]
    for state, flags in [("", "C"), ("Selected", "CI")]:
        yield f"icons/Keyboard/KeySave{state}_24x11.png", 24, 11, [
            (1, 1, 22, 9, 7, flags, "сохр")
        ]
    for i in range(2):
        yield f"dolphin/internal/L1_BadBattery_128x47/frame_{i}.png", 128, 47, [
            (2, 39, 64, 43, 44, "CTI", "СРОЧНЫЕ НОВОСТИ"),
            (69, 40, 126, 44, 45, "CT", "МИСС БАТАРЕЯ"),
        ]
    for name, width, height, y, text in [
        ("power_text_24x5", 24, 5, 0, "ПИТ."),
        ("mute_text_19x5", 19, 5, 0, "ТИХО"),
        ("play_text_19x5", 19, 5, 0, "ПУСК"),
        ("pause_text_23x5", 23, 5, 0, "ПАУЗА"),
        ("prev_text_19x5", 19, 5, 0, "ПРЕД."),
        ("next_text_19x6", 19, 5, 0, "СЛЕД."),
        ("off_text_12x5", 12, 5, 0, "ВЫК"),
        ("dry_text_15x5", 15, 5, 0, "СУШ."),
        ("ch_text_31x34", 31, 34, 14, "КАНАЛ"),
        ("vol_ac_text_30x30", 30, 30, 12, "ГРОМК."),
        ("vol_tv_text_29x34", 29, 34, 14, "ГРОМК."),
        ("cool_30x51", 30, 51, 29, "ХОЛОД"),
        ("heat_30x51", 30, 51, 29, "ТЕПЛО"),
    ]:
        margin = 2 if name.startswith(("cool_", "heat_")) else 0
        yield f"icons/Infrared/{name}.png", width, height, [
            (margin, y, width - margin - 1, y + 4, y + 5, "CT", text),
        ]
    for state, flags in [("", "CT"), ("_hover", "CTI")]:
        yield f"icons/Infrared/max{state}_24x23.png", 24, 23, [
            (2, 13, 21, 17, 18, flags, "МАКС"),
        ]


def tiny_face():
    """Five-pixel captions are smaller than any regular firmware typeface.

    Encode a separate host-only face with the same u8g2 encoder. The masks are
    base-32 row values, highest occupied bit on the left.
    """
    masks = {
        "А": "25755",
        "Б": "74656",
        "В": "65656",
        "Г": "74444",
        "Д": "EAAVH",
        "Е": "74647",
        "З": "61216",
        "И": "99BD9",
        "К": "55655",
        "Л": "35555",
        "М": "HRLHH",
        "Н": "55755",
        "О": "25552",
        "П": "75555",
        "Р": "65564",
        "С": "34443",
        "Т": "72222",
        "У": "55224",
        "Х": "55255",
        "Ч": "55711",
        "Ш": "LLLLV",
        "Ы": "99DBD",
        "Я": "35355",
    }
    # 8-bit space and full stop precede the Unicode lookup.
    data = bytearray(
        [
            len(masks) + 2,
            0,
            3,
            2,
            4,
            4,
            1,
            4,
            5,
            5,
            5,
            0,
            0,
            5,
            0,
            5,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
        ]
    )
    for char, advance, row in [(" ", 2, 0), (".", 2, 1)]:
        payload = fonts.encode(data, (1, 1, 0, 0, advance), [row])
        data.extend((ord(char), len(payload) + 2))
        data.extend(payload)
    data.extend(b"\0\0")
    data[21:23] = (len(data) - fonts.HEADER).to_bytes(2, "big")
    data.extend(b"\0\4\xff\xff")
    for char, encoded in sorted(masks.items()):
        bits = [int(c, 32) for c in encoded]
        width = max(bits).bit_length()
        payload = fonts.encode(data, (width, 5, 0, 0, width + 1), bits)
        data.extend(ord(char).to_bytes(2, "big"))
        data.append(len(payload) + 3)
        data.extend(payload)
    data.extend(b"\0\0")
    return "static const uint8_t small_font[] = {" + ", ".join(map(str, data)) + "};"


def header(folder, entries):
    source = fonts.SOURCE.read_bytes().decode("latin-1")
    definitions = []
    for face in ("primary", "secondary"):
        match, _ = fonts.extract(source, face)
        definitions.append(match[0])
    definitions.append(tiny_face())
    table = []
    for index, (_, width, height, labels) in enumerate(entries):
        lines = []
        for label in labels:
            lines.append(
                "    {"
                + ", ".join(json.dumps(v, ensure_ascii=False) for v in label)
                + "},"
            )
        definitions.append(
            f"static const Label lines{index}[] = {{\n" + "\n".join(lines) + "\n};"
        )
        table.append(f"    {{{width}, {height}, {len(labels)}, lines{index}}},")
    definitions.append(
        "static const Layout layouts[] = {\n" + "\n".join(table) + "\n};"
    )
    (folder / "layouts.h").write_text("\n".join(definitions) + "\n", encoding="utf-8")


def build(executable, entries):
    lib = fonts.SOURCE.parent
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        header(folder, entries)
        subprocess.run(
            [
                "cc",
                "-std=c11",
                "-ffunction-sections",
                "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections",
                "-I",
                folder,
                "-I",
                lib,
                HERE / "labels/compose.c",
                lib / "u8g2_font.c",
                lib / "u8x8_8x8.c",
                "-o",
                executable,
            ],
            check=True,
        )
    subprocess.run([executable], check=True)


def main():
    entries = list(layouts())
    names = {path: i for i, (path, *_) in enumerate(entries)}
    if len(names) != len(entries):
        raise ValueError("Duplicate UI resource definition")
    for path in names:
        asset = ASSETS / path
        if asset.read_bytes() != (HERE.parent / asset).read_bytes():
            raise ValueError(f"{asset} changed, review text regions before building")
    source = ICON.read_text()
    hook = "    data_bin = bytearray.fromhex(data_str)\n"
    if source.count(hook) != 1 or "ru-labels" in source:
        raise ValueError(f"Unexpected asset compiler: {ICON}")
    HOST.parent.mkdir(exist_ok=True)
    build(HOST, entries)
    driver = """
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    target = Path(file).resolve()
    if target.is_relative_to(root / "assets"):
        idx = RU_STATIC_LABELS.get(target.relative_to(root / "assets").as_posix())
        if idx is not None:
            data_bin = subprocess.check_output(
                [root / "build/ru-labels", str(idx), str(width), str(height)], input=data_bin
            )
"""
    ICON.write_text(
        source.replace(hook, hook + driver)
        + "\n\nRU_STATIC_LABELS = "
        + json.dumps(names, indent=4)
        + "\n"
    )
    print(f"Static UI text layers ready for {len(names)} assets")


if __name__ == "__main__":
    main()
