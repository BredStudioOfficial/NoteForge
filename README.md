# NoteForge — Bred Studio

**[Alpha 2 — тестовый Pre-release](https://github.com/BredStudioOfficial/NoteForge/releases/tag/v0.1.0-alpha.2).** Новый интерфейс загрузки/обработки/результата, встроенный
просмотр PDF и NSIS Setup доступны для проверки. Установщик ещё не прошёл полную
проверку в чистой Windows; тестовая публикация разрешена владельцем отдельно. Полное [новое ТЗ](docs/ALPHA2_REQUIREMENTS_RU.md),
[критерии приёмки](docs/ALPHA2_ACCEPTANCE_RU.md). Portable Alpha 2 — только внутренний артефакт.

Коммерческое Windows-приложение для транскрипции барабанных партий.
Начальная версия: **0.1.0-alpha.1**. Работают CPU-транскрипция, русский GUI
и проверенный Windows EXE в портативном каталоге. Доступен [Pre-release Alpha 1](https://github.com/BredStudioOfficial/NoteForge/releases/tag/v0.1.0-alpha.1).

Целевая среда: Windows 10/11 x64, Python 3.11, обязательный CPU-режим.
Музыкальные файлы обрабатываются локально. Модели допускаются только после проверки
коммерческого использования и распространения кода и весов, включая прототип.
Реестр и условия: [LICENSE_AUDIT.md](LICENSE_AUDIT.md), [license_manifest.json](license_manifest.json).

Запуск готовой Windows-сборки без Python: [инструкция Portable](docs/PORTABLE_RU.md).

## Разработка

```powershell
./scripts/install_dev.ps1
.venv/Scripts/python scripts/check_licenses.py --installed
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m pytest tests/ --junitxml=reports/pytest.xml
```

```powershell
.venv/Scripts/python main.py
.venv/Scripts/python main.py models info
.venv/Scripts/python main.py models download
.venv/Scripts/python main.py models download --name spleeter-4stems-onnx
.venv/Scripts/python main.py analyze "C:/Music/Барабаны.wav" --output outputs/first --bpm 120
.venv/Scripts/python main.py analyze "C:/Music/Композиция.flac" --input-mode mix --output outputs/mix --bpm 120
```

Нужны внешние FFmpeg и ffprobe в PATH либо параметры `--ffmpeg` и `--ffprobe`.
Модель OAF Drums ONNX загружается отдельно после проверки Apache-2.0 и SHA-256;
после установки анализ работает без сети. Результат: исходный и квантованный MIDI,
MusicXML, диагностический JSON с событиями и waveform. Существующая папка результата
не перезаписывается. Настройки: `--time-signature 6/8`, `--quantize off|4|8|16|32`,
`--offset`, `--threads`, `--segment-seconds`, `--threshold`. Отмена CLI — Ctrl+C.

В режиме `mix` Spleeter создаёт drums/bass/vocals/other и минусовку backing.
Stems кэшируются локально с проверкой SHA-256; повторное разделение не запускается.
Изолированные барабаны обрабатываются без разделения. На первом искусственном
миксе разделение ухудшило распознавание: качество требует дальнейшей проверки.
Классы OAF сгруппированы, мелкие разновидности инструментов не заявляются.

Запуск без аргументов открывает GUI: фоновая обработка и отмена, waveform,
единый Windows-проигрыватель, редактор событий с undo/redo, SQLite-проекты,
экспорт MIDI/MusicXML/PDF. В Alpha 2 компоненты готовятся автоматически, технические
пути не задаются пользователем. PDF создаётся независимым MuseScore 4.7.8 через CLI;
оригинальный MSI загружается у издателя и проверяется целиком. Партитура отображается
внутри приложения через Windows.Data.Pdf, со страницами/масштабом/полным экраном.
FFmpeg входит в Setup в проверенном минимальном LGPL-профиле с исходниками,
рецептом сборки и локальным резервом для восстановления без сети.
Повторные удары одного инструмента на одной квантованной позиции записываются
форшлагами с предупреждением в MusicXML, исходные времена сохраняются в проекте.

Первое реальное измерение: [docs/CPU_BENCHMARK_RU.md](docs/CPU_BENCHMARK_RU.md).
Сравнение 12 новых отложенных фрагментов и ограничения модели:
[docs/ALPHA2_QUALITY_RU.md](docs/ALPHA2_QUALITY_RU.md).
Порядок работ: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
Состояние и ограничения: [WORK_REPORT_RU.md](WORK_REPORT_RU.md).

## Репозиторий и сборки

Публичный репозиторий: https://github.com/BredStudioOfficial/NoteForge.
Видимость изменена владельцем 9 декабря 2026 года; лицензия программы не менялась.
Основная ветка `main`, интеграционная `develop`, новые функции `feature/*`,
исправления `fix/*`. Отдельный коммит на завершённый этап, обычный push без
перезаписи истории.

Коммерческий стек CI проверяется на Windows x64; Linux wheels пока не допущены.
Сборка и релиз имеют обязательный барьер
готовности: без реальных экспортных и упакованных проверок публикация запрещена.
Правила публикации: [docs/RELEASING.md](docs/RELEASING.md).

Инструменты упаковки устанавливаются отдельно после обычной установки среды:
`python scripts/fetch_dependencies.py --build`, затем `python -m pip install
--no-index --find-links .tools/audited-wheels --no-build-isolation --require-hashes
-r requirements-build-windows.txt`. Проверка — `python scripts/check_licenses.py
--installed --build`. Windows build создаёт внутренний кандидат через Nuitka/MSVC,
отдельно проверяет EXE и хранит артефакт в Actions. Статус допуска и ограничения:
[docs/PACKAGING_AUDIT_RU.md](docs/PACKAGING_AUDIT_RU.md).

Открытая лицензия для NoteForge не предоставлена. Права принадлежат Bred Studio.
