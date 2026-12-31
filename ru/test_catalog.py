import unittest
from pathlib import Path
import localize
import display
import fonts


class TestCatalog(unittest.TestCase):
    def run_translation(self, source, entries, reference=None):
        return localize.translate(
            source,
            localize.Entries(entries),
            Path("case.c"),
            source if reference is None else reference,
        )

    def test_scoped_replacement(self):
        source = '// "Go"\nshow("Go");\n/* "Go" */\nkey("Go");'
        result, n = self.run_translation(source, {"@2:Go": "Пуск"})
        self.assertEqual(n, 1)
        self.assertEqual(result, source.replace('show("Go")', 'show("Пуск")'))

    def test_control_sequences(self):
        localize.check(r"\e#Delete %s?\e#\n", r"\e#Удалить %s?\e#\n")
        localize.check("%02d %lu%%", "%02d %lu%%")
        for value in ("%s %d", "%d %s", "%u %d", "%lu", "%lu %d %"):
            with self.assertRaises(ValueError):
                localize.check("%lu %d", value)
        for value in ('Строка"', "Две\nстроки", "Текст\\", "Без разметки", "🚫"):
            with self.assertRaises(ValueError):
                localize.check(r"\e#Label\e#", value)

    def test_context(self):
        for source in (
            'strcmp(s,"File")',
            'FURI_LOG_I(TAG, "File")',
            'EXT_PATH("File")',
            'flipper_format_read_string(ff, "File", dst)',
        ):
            with self.assertRaises(ValueError):
                self.run_translation(source, {"File": "Файл"})

    def test_count_changes(self):
        with self.assertRaises(ValueError):
            self.run_translation(
                'persist("Save")', {"Save": "Сохранить"}, 'view("Save")'
            )
        for source in ('view("New")', 'view("Save"); view("Save")'):
            with self.assertRaises(ValueError):
                self.run_translation(source, {"Save": "Сохранить"}, 'view("Save")')

    def test_font_coverage(self):
        for key in ("primary", "secondary", "keyboard"):
            alphabet = set("Ёё" + "".join(chr(i) for i in range(0x410, 0x450)))
            self.assertFalse(alphabet - fonts.metrics(key).keys())
        for name in display.NAMES.values():
            self.assertLessEqual(fonts.measure(name, "primary"), 109, name)
        for message in display.STORAGE.values():
            self.assertLessEqual(fonts.measure(message), 80, message)
        for message in display.UPDATER.values():
            self.assertLessEqual(fonts.measure(message, "primary"), 128, message)

    def test_menu_ids(self):
        edits = {}
        display.edit(edits)
        path = Path("applications/services/loader/loader_menu.c")
        prefix = path.read_text().split("static void loader_menu_build_menu(")[0]
        self.assertIn(prefix, edits[path])
        self.assertIn("ru_app_name(LOADER_APPLICATIONS_NAME)", edits[path])
        self.assertIn("ru_app_name(FLIPPER_APPS[i].name)", edits[path])
        self.assertIn("ru_app_name(FLIPPER_SETTINGS_APPS[i].name)", edits[path])


if __name__ == "__main__":
    unittest.main()
