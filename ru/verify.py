"""Inspect an F7 update package in memory. Do not extract or execute it."""

import argparse
from pathlib import Path, PurePosixPath
import tarfile
import zlib


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(package, version, built=False):
    data = {}
    root = "f7-update-" + version
    with tarfile.open(package, "r:gz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if member.isdir() and str(path) == root:
                continue
            require(
                member.isfile()
                and path.parent == PurePosixPath(root)
                and path.name not in data
                and 0 < member.size <= 32 * 1024**2,
                f"unexpected package member: {path}",
            )
            data[path.name] = archive.extractfile(member).read()
    names = {
        "update.fuf",
        "firmware.dfu",
        "updater.bin",
        "radio.bin",
        "resources.ths",
        "splash.bin",
    }
    require(data.keys() == names, f"unexpected files: {names ^ data.keys()}")
    info = {}
    for line in data["update.fuf"].decode().splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        require(key not in info, f"duplicate manifest field {key}")
        info[key] = value
    expected = {
        "Filetype": "Flipper firmware upgrade configuration",
        "Target": "7",
        "Info": version,
        "Firmware": "firmware.dfu",
        "Loader": "updater.bin",
        "Radio": "radio.bin",
        "Resources": "resources.ths",
        "Splashscreen": "splash.bin",
    }
    for key, value in expected.items():
        require(info[key] == value, f"unexpected {key}: {info[key]}")
    for key in ("Radio", "Loader"):
        expected_crc = int.from_bytes(bytes.fromhex(info[key + " CRC"]), "little")
        require(zlib.crc32(data[info[key]]) == expected_crc, f"{key} CRC mismatch")
    dfu = data["firmware.dfu"]
    require(dfu.startswith(b"DfuSe") and zlib.crc32(dfu) == 0xFFFFFFFF, "DFU integrity")
    if version.endswith("-ru"):
        for text in ("Настройки", "Приложения", "Экран и сигналы", "Часы и будильник"):
            require(text.encode() in dfu, f"missing in DFU: {text}")
        require(
            "Ожидание SD-карты".encode() in data["updater.bin"], "updater text missing"
        )
    if built:
        for name, value in data.items():
            require(
                (package.parent / root / name).read_bytes() == value,
                f"mismatch: {name}",
            )
        tree = Path("build/f7-firmware-C/resources/apps")
        for app in ("Infrared/infrared", "NFC/nfc", "Games/snake_game", "USB/hid_usb"):
            require((tree / (app + ".fap")).is_file(), f"missing {app}")
    print(
        f"{package.name}: F7, {version}, {len(data)} files, firmware/loader/radio CRC OK"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--built", action="store_true")
    args = parser.parse_args()
    verify(args.package, args.version, args.built)
