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
