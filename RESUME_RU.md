# Точка продолжения NoteForge

Обновлено: 8 декабря 2026, 10:03 (Europe/Saratov). Разработка возобновлена пользователем.
Автоматизация вчерашних отчётов завершена по сроку и не возобновлялась.

Приватный репозиторий: https://github.com/BredStudioOfficial/NoteForge.
Ветка `feature/cli-transcription`. До текущего GUI-этапа последний push —
`a5aa8895ca1cefa770eba179fca81cc4e34c3610`, CI успешен:
https://github.com/BredStudioOfficial/NoteForge/actions/runs/47825774308.
Текущий этап GUI/PDF подготовлен к отдельному commit/push; сверять `git log` и Actions.

## Сохранено и проверено

- OAF CPU, Spleeter ONNX, hash-кэш stems, MIDI/MusicXML, SQLite и метрики F1.
- Tkinter GUI, worker, waveform, редактор/undo/redo, проекты, настройки, журналы.
- Единый Windows MCI player: play/pause/seek/stop/close фактически проверены.
- Независимый MuseScore PDF: визуально проверены 1 и 4 страницы.
- 49 тестов прошли; после локальной правки прокрутки — 2 затронутых GUI-теста.
  Ruff и installed audit успешны, 22 пакета/2 модели. Полные notices в licenses.
- Условия коммерческого ТЗ обязательны: никаких ADTOF/Demucs/noncommercial компонентов.
  NumPy — только допущенный MSVC wheel без BLAS, см. LICENSE_AUDIT.md.

## Ограничения и следующий шаг

EXE/установщик/релиз отсутствуют, readiness false. Упаковщик не выбран и не допущен.
Nuitka текущей версии AGPL; cx_Freeze рассматривался, но у freeze-core есть cabarchive
LGPL. Нужен полный аудит инструментов/бинарных файлов ДО установки и распространения.
Встроенного нотного редактора нет; PDF открывается во внешней программе. Сквозной
GUI-тест длинного микса не завершён. Разделение ухудшило F1 на первом искусственном
миксе (0.6154), прямой OAF изолированных барабанов дал 0.9412 на 4 с/9 ударах.
Это не общая оценка качества. Подробности — WORK_REPORT_RU.md/CPU_BENCHMARK_RU.md.

Запуск: `.venv/Scripts/python main.py`.
Проверки: `.venv/Scripts/python scripts/check_licenses.py --installed`,
`.venv/Scripts/python -m ruff check .`, `.venv/Scripts/python -m pytest tests/`.
Для продолжения сначала проверить git status/log и CI, затем аудит упаковщика.
Не терять `.tools` (игнорируется Git): модели, одобренный NumPy wheel, внешний MuseScore,
разрешённые контрольные аудио, PDF и preview_ui.py. Модели/аудио/настройки в Git не добавлять.
