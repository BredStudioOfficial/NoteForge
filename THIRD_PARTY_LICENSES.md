# Уведомления о сторонних компонентах

NoteForge — закрытый коммерческий продукт Bred Studio. Этот файл не предоставляет
открытую лицензию на NoteForge. Лицензии сторонних компонентов действуют отдельно.

Точные версии, источники, SHA-256 и список обязательных документов:
[license_manifest.json](license_manifest.json). Условия допуска:
[LICENSE_AUDIT.md](LICENSE_AUDIT.md). Полные тексты находятся в `licenses/`;
весь этот каталог должен сопровождать дистрибутив.

- OAF Drums ONNX: Apache-2.0. Copyright The Magenta Authors. Конвертация
  checkpoint model.ckpt-569400 в ONNX с включённым log-mel препроцессингом;
  сохранены восемь выходных классов onset и velocity. Подробности и авторство
  находятся в `licenses/oaf-drums/NOTICE.md`.
- Lee Callender, Curtis Hawthorne, Jesse Engel. Improving Perceptual Quality
  of Drum Transcription with the Expanded Groove MIDI Dataset, 2020,
  arXiv:2004.00188. Обучающие данные E-GMD 1.0.0 — Google LLC, CC BY 4.0;
  сам датасет не поставляется.
- ONNX Runtime: MIT и полный `licenses/packages/onnxruntime/1.22.0/onnxruntime/ThirdPartyNotices.txt`.
  Сохранены условия и информация о доступности исходников MPL-компонентов.
- NumPy: только одобренная сборка MSVC без внешнего BLAS; BSD-3-Clause и полные
  уведомления встроенных компонентов в manifest. Обычный PyPI wheel не допускается.
- Mido, coloredlogs, humanfriendly: MIT. FlatBuffers: Apache-2.0.
  Protobuf, SymPy, mpmath, pyreadline3: BSD-3-Clause. Packaging: Apache-2.0 OR BSD-2-Clause.
- Инструменты разработки и сборки перечислены отдельно в manifest;
  сохранение их notices не означает включение инструментов в приложение.
- Spleeter ONNX 4stems wide fp16: веса Deezer SA — MIT, конвертация — Apache-2.0.
  Сохранены `licenses/spleeter/MIT-Deezer.txt`, `Apache-2.0.txt`, `NOTICE.txt` и model card.
  Пакет конвертации © Brendan Fitzpatrick, Matthew Bae, с upstream атрибуцией Xiaomi.
  NoteForge не изменяет графы; STFT и overlap-add реализованы отдельно.

- CPython/Tcl/Tk: PSF-2.0/Python-2.0 и TCL, оригинальные уведомления в
  `licenses/python-tk`, версии/источники/hashes — в `platform_components` реестра.
- MuseScore 4.7.8: GPL-3.0, только независимый внешний процесс, отдельная установка.
  Исходник и лицензия зафиксированы в `external_programs` и `licenses/external-musescore`.

FFmpeg и MuseScore — независимые внешние программы, в этот дистрибутив
не включены. Шрифты, сторонние иконки, музыкальные записи не поставляются.
Товарные знаки принадлежат их владельцам. Изменения сторонних файлов при их
появлении должны быть явно отмечены; сейчас они сохраняются без изменений.


Упаковка: Nuitka 2.7.12 — Apache-2.0, runtime helpers и их исходные уведомления
сохранены в licenses/packager/nuitka. Встроенные компоненты MIT/BSD/PSF/Zlib/CC0/
Unlicense и build-only tqdm MPL-2.0/MIT описаны отдельно в лицензионном реестре.
ordered-set 4.1.0 — MIT; zstandard 0.23.0 и встроенный Zstd — BSD-3-Clause.
Это инструменты сборки, в приложение их Python-модули не включаются.

Windows CPython runtime: оригинальные PSF/Windows-условия и дополнительные
уведомления stdlib сохранены в `licenses/python-tk`. OpenSSL 1.1.1q использует
OpenSSL/SSLeay; libffi — MIT; Expat — MIT; libmpdec — BSD-2-Clause; zlib — Zlib;
bzip2 — bzip2-1.0.6; SQLite и liblzma — public domain; Unicode data — Unicode License.
XZ CLI, getopt и GPL/LGPL-скрипты XZ не поставляются. DLL Microsoft поставляются
неизменёнными только для Microsoft Windows и под их собственными условиями;
они не передают открытой лицензии на NoteForge. Условия Microsoft относятся
только к соответствующим компонентам, а не к собственному коду NoteForge.

This product includes software developed by the OpenSSL Project for use in the
OpenSSL Toolkit (http://www.openssl.org/).
This product includes cryptographic software written by Eric Young (eay@cryptsoft.com).
This product includes software written by Tim Hudson (tjh@cryptsoft.com).


## FFmpeg audio component 9.1 (Alpha 2)

NoteForge запускает отдельные ffmpeg/ffprobe; не линкуется с их библиотеками.
This software uses libraries from the FFmpeg project under LGPLv2.1 or later.
Copyright (c) 2000-2026 the FFmpeg developers.
Исходники соответствуют binaries и включены полностью, без изменения:
components/ffmpeg/ffmpeg-9.1.tar.xz. Там же BUILD_RECIPE.sh и оригинальные лицензии.
Исходный источник: https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz.
Включены только разрешённые аудиодекодеры; network/GPL/nonfree отключены.
Права на FFmpeg принадлежат его авторам. NoteForge не ограничивает исследование,
модификацию или замену независимого компонента под его собственными условиями;
автоматическая проверка целостности относится к поддерживаемому профилю установки.
Microsoft CRT из исходного CPython-пакета поставляется без изменений под ранее
сохранёнными Windows-условиями; он не перелицензируется под LGPL.
GNU Make 4.4.1 (GPLv3+) используется только отдельной программой на build runner,
не входит в устанавливаемый пакет. Полный текст лицензии сохранён отдельно.

## Автоматический независимый нотный движок

MuseScore Studio 4.7.8 скачивается непосредственно у оригинального издателя
и подготавливается отдельным компонентом, вне программного пакета NoteForge.
MSI и его содержимое не включены в Setup. Используются только CLI и стандартные
MusicXML/PDF-файлы. GPL и ссылка на соответствующие исходники сохраняются рядом
с компонентом; исходные notices не удаляются. Полный аудит и закреплённые версии:
docs/MANAGED_RENDERER_AUDIT_RU.md, license_manifest.json.

## Установщик NSIS 3.13

Copyright (C) 1999-2026 Contributors. Штатные Unicode zlib stub, Modern UI 2
и системные плагины — Zlib/libpng. Полный исходный COPYING и MUI License
сохранены в licenses/nsis/3.13. BZip2/LZMA-модули в Setup не используются.
Компилятор применяется только при сборке. Подробнее: docs/INSTALLER_AUDIT_RU.md.
