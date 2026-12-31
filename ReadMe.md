# Flipper Zero на русском

Неофициальная локализация интерфейса Flipper Zero (F7). За основу взята [прошивка Flipper Devices](https://github.com/flipperdevices/flipperzero-firmware). Сборка предназначена для проверки на устройстве. Проект не связан с производителем.

## Где взять прошивку

Откройте [сборки русской версии](https://github.com/didenkolab/flipperzero-firmware-ru/actions/workflows/ru.yml) и выберите успешный запуск с выполненным этапом **firmware**. В разделе **Artifacts** скачайте архив и распакуйте ZIP. Внутри находится пакет `flipper-z-f7-update-<версия>-ru.tgz` для qFlipper. Пакет TGZ оставьте целым. Для скачивания артефактов GitHub может потребоваться вход в аккаунт.

Перед установкой сохраните копию настроек и содержимого карты microSD. В каталоге с распакованными файлами выполните `shasum -a 256 -c SHA256SUMS`. Сверьте номер версии в `source.txt`. Контрольная сумма позволяет проверить целостность скачанного пакета. Сборку выпускает этот форк, у неё нет подписи Flipper Devices.

Для установки с компьютера используйте [qFlipper](https://flipper.net/pages/downloads), карту microSD и USB-кабель с передачей данных. В обычном режиме откройте **Install from file** и выберите TGZ. В режиме восстановления qFlipper не предлагает TGZ. Для возврата к штатной версии выберите в qFlipper канал **Release** и установите официальную прошивку. [Инструкции производителя по обновлению](https://docs.flipper.net/zero/basics/firmware-update).

## Что переведено

Словари в [ru/catalog](ru/catalog) содержат подписи меню, диалоги, настройки, сообщения об ошибках и тексты штатных приложений. Реплики дельфина хранятся в [ru/dolphin.json](ru/dolphin.json). При упаковке ресурсов сборщик выводит русские надписи на экранах первого запуска, обновления, уведомлений SD и части кнопок. В системных шрифтах есть все русские буквы. При переносе и прокрутке строки интерфейс учитывает границы символов UTF-8.

Имена приложений для запуска, пути на карте, команды CLI и данные протоколов сохраняются. Часть диагностических и специализированных экранов, общие с консолью сообщения и текст сторонних приложений могут остаться на английском. Язык клавиатуры ввода не меняется. Перевод относится к экрану устройства. Он не меняет qFlipper и приложение для телефона.

## Сборка новых версий

GitHub Actions дважды в сутки, в 04:17 и 16:17 UTC, проверяет последний опубликованный стабильный релиз. При появлении нового тега или изменении его коммита запускается сборка. Сохранившийся артефакт с теми же версиями исходников и перевода позволяет пропустить повторную сборку. Также можно выбрать **Run workflow** для ветки `ru`. Артефакты хранятся до 90 дней. [GitHub может отключить расписание после 60 дней без активности](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows).

Новые строки исходников попадают в раздел `new_strings` файла `translation.json`. Там могут встречаться и технические строки. Новые тексты нужно перевести вручную. Если ожидаемая строка исчезла, изменилась кратность вхождений или не применяется патч отрисовки, сборка останавливается для проверки. При несовместимом изменении обновите соответствующие записи и запустите сборку повторно. Автоматической установки на устройство нет.

## Локальная сборка

Ветка `ru` хранит основу версии 1.5.1 и инструменты перевода. Для каждой сборки используйте отдельную чистую копию тега производителя. Скрипт изменяет файлы только в этой копии и записывает результат в каталог вывода. Обычная команда `./fbt` в корне форка соберёт исходный английский вариант.

Из корня форка на macOS или Linux с Git, Bash, Python 3.10+ и компилятором C выполните

```bash
tag=1.5.1
build_dir=$(mktemp -d)
git clone --branch "$tag" --depth 1 --recurse-submodules --jobs 4 \
  https://github.com/flipperdevices/flipperzero-firmware.git "$build_dir/firmware"
bash ru/build.sh "$build_dir/firmware" "$tag" "$build_dir/out"
ls "$build_dir/out"
```

Скрипт сверяет тег и зависимости, проверяет форматы строк и отрисовку, запускает FBT с `TARGET_HW=7 DEBUG=0 COMPACT=1`, проверяет свободное место перед областью радиомодуля и контрольные суммы пакета. На компьютере нельзя проверить, как выглядит каждый экран на физическом дисплее.

Лицензия исходного кода и изменений приведена в [LICENSE](LICENSE). Ниже сохранена документация исходного проекта.

<details>
<summary>Оригинальная документация Flipper Devices</summary>

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="/.github/assets/dark_theme_banner.png">
    <source media="(prefers-color-scheme: light)" srcset="/.github/assets/light_theme_banner.png">
    <img
        alt="A pixel art of a Dophin with text: Flipper Zero Official Repo"
        src="/.github/assets/light_theme_banner.png">
</picture>

# Flipper Zero Firmware

- [Flipper Zero Official Website](https://flipper.net) - A simple way to explain to your friends what Flipper Zero can do.
- [Flipper Zero Firmware Update](https://flipper.net/pages/downloads) - Improvements for your dolphin: latest firmware releases, upgrade tools for PC and mobile devices.
- [User Documentation](https://docs.flipper.net/zero) - Learn more about your dolphin: specs, usage guides, and anything you want to ask.
- [Developer Documentation](https://developer.flipper.net/flipperzero/doxygen) - Dive into the Flipper Zero Firmware source code: build system, firmware structure, and more.

# Contributing

Our main goal is to build a healthy and sustainable community around Flipper, so we're open to any new ideas and contributions. We also have some rules and taboos here, so please read this page and our [Code of Conduct](/CODE_OF_CONDUCT.md) carefully.

## I need help

The best place to search for answers is our [User Documentation](https://docs.flipper.net/zero). If you can't find the answer there, check our [Discord Server](https://flipp.dev/discord). If you want to contribute to the firmware development or modify it for your own needs, you can also check our [Developer Documentation](https://developer.flipper.net/flipperzero/doxygen).

## I want to report an issue

If you've found an issue and want to report it, please check our [Issues](https://github.com/flipperdevices/flipperzero-firmware/issues) page. Make sure the description contains information about the firmware version you're using, your platform, and a clear explanation of the steps to reproduce the issue.

## I want to propose a new feature

If you have a feature request or want to vote on an existing one, please use [Discussions](https://github.com/flipperdevices/flipperzero-firmware/discussions) and follow our [Discussion Guidelines](https://github.com/flipperdevices/flipperzero-firmware/discussions/4395).

## I want to contribute code

Before opening a PR, please confirm that your changes must be contained in the firmware. Many ideas can easily be implemented as external applications and published in the [Flipper Application Catalog](https://github.com/flipperdevices/flipper-application-catalog). If you are unsure, reach out to us on the [Discord Server](https://flipp.dev/discord) or the [Issues](https://github.com/flipperdevices/flipperzero-firmware/issues) page, and we'll help you find the right place for your code.

Also, please read our [Contribution Guide](/CONTRIBUTING.md) and our [Coding Style](/CODING_STYLE.md), and make sure your code is compatible with our [Project License](/LICENSE).

Finally, open a [Pull Request](https://github.com/flipperdevices/flipperzero-firmware/pulls) and make sure that CI/CD statuses are all green.

# Development

Flipper Zero Firmware is written in C, with some bits and pieces written in C++ and armv7m assembly languages. An intermediate level of C knowledge is recommended for comfortable programming. C, C++, and armv7m assembly languages are supported for Flipper applications.

## Requirements

Supported development platforms:

- Windows 10+ with PowerShell and Git (x86_64)
- macOS 12+ with Command Line tools (x86_64, arm64)
- Ubuntu 20.04+ with build-essential and Git (x86_64)

Supported in-circuit debuggers (optional but highly recommended):

- [Flipper Zero Wi-Fi Development Board](https://flipper.net/products/wifi-devboard)
- CMSIS-DAP compatible: Raspberry Pi Debug Probe and etc...
- ST-Link (v2, v3, v3mods)
- J-Link

Flipper Build System will take care of all the other dependencies.

## Cloning source code

Make sure you have enough space and clone the source code:

```shell
git clone --recursive https://github.com/flipperdevices/flipperzero-firmware.git
```

## Building

Build firmware using Flipper Build Tool:

```shell
./fbt
```

## Flashing firmware using an in-circuit debugger

Connect your in-circuit debugger to your Flipper and flash firmware using Flipper Build Tool:

```shell
./fbt flash
```

## Flashing firmware using USB

Make sure your Flipper is on, and your firmware is functioning. Connect your Flipper with a USB cable and flash firmware using Flipper Build Tool:

```shell
./fbt flash_usb
```

## Documentation

- [Flipper Build Tool](/documentation/fbt.md) - building, flashing, and debugging Flipper software
- [Applications](/documentation/AppsOnSDCard.md), [Application Manifest](/documentation/AppManifests.md) - developing, building, deploying, and debugging Flipper applications
- [Hardware combos and Un-bricking](/documentation/KeyCombo.md) - recovering your Flipper from the most nasty situations
- [Flipper File Formats](/documentation/file_formats) - everything about how Flipper stores your data and how you can work with it
- [Universal Remotes](/documentation/UniversalRemotes.md) - contributing your infrared remote to the universal remote database
- And much more in the [Developer Documentation](https://developer.flipper.net/flipperzero/doxygen)

# Project structure

- `applications`        - Applications and services used in firmware
- `applications_users`  - Place for your additional applications and services
- `assets`              - Assets used by applications and services
- `documentation`       - Documentation generation system configs and input files
- `furi`                - Furi Core: OS-level primitives and helpers
- `lib`                 - Our and 3rd party libraries, drivers, tools and etc...
- `site_scons`          - Build system configuration and modules
- `scripts`             - Supplementary scripts and various python libraries
- `targets`             - Firmware targets: platform specific code

Also, see `ReadMe.md` files inside those directories for further details.

# Links

- Discord: [flipp.dev/discord](https://flipp.dev/discord)
- Reddit: [reddit.com/r/flipperzero](https://www.reddit.com/r/flipperzero/)
- Website: [flipper.net](https://flipper.net)
- Kickstarter: [kickstarter.com](https://www.kickstarter.com/projects/flipper-devices/flipper-zero-tamagochi-for-hackers)

## SAST Tools

- [PVS-Studio](https://pvs-studio.com/pvs-studio/?utm_source=website&utm_medium=github&utm_campaign=open_source) - static analyzer for C, C++, C#, and Java code.

</details>
