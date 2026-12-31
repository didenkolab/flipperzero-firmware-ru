"""Translate generated labels at the display boundary, without renaming apps or files."""

from pathlib import Path
import json
import os

NAMES = {
    "Apps": "Приложения",
    "LCD and Notifications": "Экран и сигналы",
    "Storage": "Память",
    "Power": "Питание",
    "Desktop": "Рабочий стол",
    "Passport": "Паспорт",
    "System": "Система",
    "Expansion Modules": "Модули расширения",
    "Clock & Alarm": "Часы и будильник",
    "About": "Об устройстве",
    "Archive": "Архив",
    "Infrared": "ИК-пульты",
    "125 kHz RFID": "RFID 125 кГц",
    "Remote": "Пульт",
    "Snake Game": "Змейка",
    "U2F Token": "Токен U2F",
}
APP_PATHS = {
    "/ext/apps/Bluetooth/hid_ble.fap": "Пульт",
    "/ext/apps/USB/hid_usb.fap": "Пульт",
    "/ext/apps/Games/snake_game.fap": "Змейка",
    "/ext/apps/Games": "Игры",
    "/ext/apps/Infrared": "ИК-пульты",
    "/ext/apps/Infrared/infrared.fap": "ИК-пульты",
    "/ext/apps/RFID/lfrfid.fap": "RFID 125 кГц",
}
STORAGE = {
    "unknown error": "Неизвестная\nошибка",
    "filesystem not ready": "ФС не готова",
    "file/dir already exist": "Уже существует",
    "file/dir not exist": "Не найдено",
    "invalid parameter": "Неверный\nпараметр",
    "access denied": "Доступ запрещён",
    "invalid name/path": "Ошибка имени\nили пути",
    "internal error": "Внутренняя\nошибка",
    "function not implemented": "Нет такой\nфункции",
    "file is already open": "Файл уже открыт",
}
UPDATER = {
    "Invalid manifest name or location": "Путь к манифесту\nневерен",
    "Update folder not found": "Нет папки\nобновления",
    "Invalid manifest data": "Ошибка манифеста",
    "Missing Stage2 loader": "Нет Stage2",
    "Corrupted Stage2 loader": "Stage2 повреждён",
    "Failed to create update pointer file": "Сбой создания\nуказателя",
    "Update pointer file error (corrupted FS?)": "Ошибка указателя\nПроверьте ФС",
    "Hardware target mismatch": "Другая плата",
    "Update package is too old": "Пакет устарел",
    "Need more free space in internal storage": "Мало внутренней\nпамяти",
    "Unknown error": "Неизвестная ошибка",
}


def function(name, mapping, argument="name"):
    fallback = "fallback" if argument == "path" else argument
    arguments = f"const char* {argument}" + (
        ", const char* fallback" if argument == "path" else ""
    )
    lines = [f"static inline const char* ru_{name}({arguments}) {{"]
    for key, value in mapping.items():
        lines.append(
            f'    if(strcmp({argument}, "{key}") == 0) return {json.dumps(value, ensure_ascii=False)};'
        )
    lines.append(f"    return {fallback};\n}}")
    return "\n".join(lines)


def edit(changes):
    def replace(name, pairs, use_header=True):
        path = Path("applications") / name
        text = changes.get(path, path.read_text())
        if use_header:
            include = os.path.relpath(
                "applications/services/gui/ru_labels.h", path.parent
            )
            text = f'#include "{include}"\n' + text
        for old, new, count in pairs:
            if text.count(old) != count:
                raise ValueError(f"{path}: expected {count} occurrence(s) of {old!r}")
            text = text.replace(old, new)
        changes[path] = text

    changes[Path("applications/services/gui/ru_labels.h")] = (
        "#pragma once\n#include <string.h>\n\n"
        + "\n\n".join(
            [
                function("app_name", NAMES),
                function("storage_error", STORAGE),
                function("update_error", UPDATER),
                function("path_label", APP_PATHS, "path"),
            ]
        )
        + "\n"
    )
    labels = [
        "FLIPPER_EXTERNAL_APPS[i].name",
        "FLIPPER_APPS[i].name",
        "FLIPPER_SETTINGS_APPS[i].name",
        "LOADER_APPLICATIONS_NAME",
    ]
    replace(
        "services/loader/loader_menu.c",
        [(f" {label},", f" ru_app_name({label}),", 1) for label in labels],
    )
    replace(
        "settings/desktop_settings/scenes/desktop_settings_scene_favorite.c",
        [
            (
                "furi_string_cat_str(full_name, name);",
                "furi_string_cat_str(full_name, ru_app_name(name));",
                1,
            )
        ],
    )
    replace(
        "main/archive/views/archive_browser_view.c",
        [
            (
                '        } else {\n            furi_string_set(str_buf, "---");',
                """            const char* original = furi_string_get_cstr(str_buf);
            const char* label = file->is_app ?
                                    ru_app_name(original) :
                                    ru_path_label(furi_string_get_cstr(file->path), original);
            if(label != original) furi_string_set_str(str_buf, label);
        } else {
            furi_string_set(str_buf, "---");""",
                1,
            )
        ],
    )
    replace(
        "services/gui/modules/file_browser.c",
        [
            (
                "furi_string_set(filename, item->display_name);",
                """furi_string_set_str(
                filename,
                ru_path_label(
                    furi_string_get_cstr(item->path), furi_string_get_cstr(item->display_name)));""",
                1,
            )
        ],
    )
    for scene, count in (("internal_info", 1), ("formatting", 1), ("unmounted", 2)):
        replace(
            f"settings/storage_settings/scenes/storage_settings_scene_{scene}.c",
            [
                (
                    "storage_error_get_desc(error)",
                    "ru_storage_error(storage_error_get_desc(error))",
                    count,
                )
            ],
        )
    result = "update_operation_describe_preparation_result(updater->preparation_result)"
    replace(
        "system/updater/scenes/updater_scene_error.c",
        [(result, f"ru_update_error({result})", 1)],
    )
