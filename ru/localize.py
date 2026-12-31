"""Apply reviewed display strings to an isolated, clean Flipper source tree."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

import display
import fonts

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent
# Treat character constants and comments as opaque. An escape is part of its literal.
TOKEN = re.compile(
    r"""//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|"(?P<text>(?:\\.|[^"\\\n])*)""" + '"',
    re.S,
)
SPEC = re.compile(
    r"%(?:%|[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh|ll|[ztjLlh])?[diuoxXaAeEfFgGcspn])"
)
CONTROL = re.compile(r"\\(?:e.|x[0-9a-fA-F]+|[0-7]{1,3}|r)")
BUBBLE = re.compile(r"^Text: (.*)$", re.M)
LOCATION = re.compile(r"^@(\d+):(.*)$", re.S)
RISK = re.compile(
    r"\b(?:FURI_LOG_\w|strcmp|strncmp|strcasecmp|strncasecmp|memcmp|strstr|furi_string_cmp\w*|furi_crash|EXT_PATH|INT_PATH|ANY_PATH|rpc_system_app_set_error_text|flipper_format_\w+)\s*\("
)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key!r}")
        result[key] = value
    return result


def read_catalog(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def check(original, replacement):
    if not replacement and original != "s":
        raise ValueError(f"empty translation: {original!r}")
    if not TOKEN.fullmatch('"' + replacement + '"'):
        raise ValueError(f"invalid literal: {replacement!r}")
    if (
        SPEC.findall(original) != SPEC.findall(replacement)
        or original.count("%") != replacement.count("%")
        or CONTROL.findall(original) != CONTROL.findall(replacement)
    ):
        raise ValueError(f"format or control changed: {original!r} -> {replacement!r}")
    visible = CONTROL.sub("", replacement).replace(r"\n", "\n").replace(r"\t", " ")
    visible = visible.replace(r"\"", '"')
    for ch in visible:
        if ord(ch) > 127 and ch not in fonts.metrics("secondary"):
            raise ValueError(f"no glyph for {ch!r} in {replacement!r}")


def selector(source, token, values):
    key = token["text"]
    if key is not None:
        if key in values:
            return key
        if key in values.specific:
            return f"@{source.count(chr(10), 0, token.start()) + 1}:{key}"
    return None


class Entries(dict):
    def __init__(self, values):
        super().__init__(values)
        self.specific = set()
        for key, value in values.items():
            location = LOCATION.match(key)
            original = location[2] if location else key
            if location:
                self.specific.add(original)
            check(original, value)


def candidate_counts(source):
    return Counter(
        t["text"]
        for t in TOKEN.finditer(source)
        if t["text"] and re.search("[A-Za-z]{2}", t["text"])
    )


def translate(source, entries, file, reference):
    found = Counter()
    baseline = Counter()
    contexts = Counter()

    def context(text, token):
        start = text.rfind("\n", 0, token.start()) + 1
        end = text.find("\n", token.end())
        line = text[start : end if end != -1 else None]
        return " ".join(line.split())

    for token in TOKEN.finditer(reference):
        key = selector(reference, token, entries)
        if key in entries:
            baseline[key] += 1
            contexts[context(reference, token)] += 1

    def replace(token):
        key = selector(source, token, entries)
        if key not in entries:
            return token[0]
        line = source[source.rfind("\n", 0, token.start()) + 1 : token.start()]
        if RISK.search(line) or re.match(r"\s*#\s*(include|define\s+TAG\b)", line):
            raise ValueError(f"{file}: unsafe context for {key!r}: {line}")
        location = context(source, token)
        if not contexts[location]:
            raise ValueError(f"{file}: review changed display context: {location}")
        contexts[location] -= 1
        found[key] += 1
        return '"' + entries[key] + '"'

    result = TOKEN.sub(replace, source)
    if found != baseline or set(entries) != set(found):
        raise ValueError(
            f"{file}: review missing or duplicated literals: "
            f"{set(entries) - found.keys()}, {baseline - found}, {found - baseline}"
        )
    return result, sum(found.values())


def apply_catalog(changes, report):
    for catalog in sorted((HERE / "catalog").glob("*.json")):
        for name, mapping in read_catalog(catalog).items():
            file = Path(name)
            if (
                not name.startswith(("applications/", "lib/"))
                or file.suffix not in {".c", ".h"}
                or ".." in file.parts
                or file in changes
                or not file.resolve().is_relative_to(Path.cwd())
            ):
                raise ValueError(f"invalid catalog path: {name}")
            changed, count = translate(
                file.read_text(), Entries(mapping), file, (REFERENCE / file).read_text()
            )
            changes[file] = changed
            report["occurrences"] += count
            report["entries"] += len(mapping)
    report["catalog_files"] = len(changes)


def dialogues(changes, report):
    lines = read_catalog(HERE / "dolphin.json")
    found = Counter()

    def bubble(match):
        key = match[1]
        if key not in lines:
            return match[0]
        value = lines[key]
        check(key, value)
        if len(value.encode()) > 100 or not value:
            raise ValueError(f"invalid bubble: {value}")
        found[key] += 1
        return "Text: " + value

    for file in sorted(Path("assets/dolphin").rglob("meta.txt")):
        source = file.read_bytes().decode("utf-8")
        new = BUBBLE.sub(bubble, source)
        if new != source:
            changes[file] = new
        for key in set(BUBBLE.findall(source)) - lines.keys():
            if (
                not (REFERENCE / file).is_file()
                or key not in (REFERENCE / file).read_text()
            ):
                report["new_strings"].append([str(file), key])
    if set(lines) != set(found):
        raise ValueError(f"missing animation text: {lines.keys() - found.keys()}")
    report["bubble_entries"] = len(found)
    report["bubbles"] = sum(found.values())


def drift(report):
    for root in (
        "applications/main",
        "applications/services",
        "applications/settings",
        "applications/system",
        "lib",
    ):
        for path in sorted(Path(root).rglob("*")):
            if path.suffix not in (".c", ".h", ".fam") or not path.is_file():
                continue
            if root == "lib" and path.parts[1] not in (
                "lfrfid",
                "nfc",
                "subghz",
                "ibutton",
                "infrared",
            ):
                continue
            previous = REFERENCE / path
            old = previous.read_bytes() if previous.is_file() else b""
            current = path.read_bytes()
            if old == current:
                continue
            additions = candidate_counts(
                current.decode(errors="replace")
            ) - candidate_counts(old.decode(errors="replace"))
            for key in sorted(additions):
                report["new_strings"].append([str(path), key])


def prepare():
    report = {"entries": 0, "occurrences": 0, "new_strings": []}
    changes = {}
    drift(report)
    apply_catalog(changes, report)
    dialogues(changes, report)
    display.edit(changes)
    report["app_names"] = len(display.NAMES)
    report["app_paths"] = len(display.APP_PATHS)
    report["shared_messages"] = len(display.STORAGE) + len(display.UPDATER)
    return report, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report, changes = prepare()
    if not args.check:
        if REFERENCE == Path.cwd() or subprocess.check_output(
            ["git", "status", "--porcelain"]
        ):
            sys.exit("Apply only to a separate clean checkout of the official tag.")
        fonts.main()
        for file, result in changes.items():
            file.write_bytes(result.encode("utf-8"))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print({k: v if k != "new_strings" else len(v) for k, v in report.items()})
    if report["new_strings"]:
        print(
            "::warning::Review new source strings in translation.json. These may include non-UI text."
        )


if __name__ == "__main__":
    main()
