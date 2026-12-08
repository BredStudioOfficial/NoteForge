# Текущая рабочая запись NoteForge

Обновлено: 8 декабря 2026, 15:05 (Europe/Saratov). Разработка продолжается.
Приватный репозиторий: https://github.com/BredStudioOfficial/NoteForge.
Ветка следующего исправления fix/project-source-binding (от feature/windows-distribution).
Последний подтверждённый build — 3883397.
Текущий Windows build: https://github.com/BredStudioOfficial/NoteForge/actions/runs/48007919607
Build успешен. Архив скачан и проверен локально в .tools/portable-3883397;
локальные native smoke/package audit прошли. Это внутренний кандидат, не Release.

## Выполнено

CPU OAF/Spleeter, кэш stems, MIDI/MusicXML/PDF, SQLite, Tkinter GUI/worker,
единый Windows player, редактор/undo/redo, grid offset/quantization persistence.
Аудит 25 пакетов / 2 моделей, hash-lock, оригинальные notices, отдельный Nuitka 2.7.12
build-lock. MSVC 14.3 на windows-2022, без MinGW/ccache/Dependency Walker downloads.
Собственная SVG/ICO-иконка без чужих шрифтов/ресурсов. Полные Windows-runtime notices
и 38 исходных CPython DLL/PYD зарегистрированы; неизвестный native файл блокирует ZIP.

## Нативная сборка

Run 48003216381 не нашёл MSVC на windows-latest. Исправлен runner/VC environment.
Run 48004741064 создал NoteForge.exe, встроенный self-test завершился с кодом 0
(CPU OAF/Spleeter, FFT, MIDI/MusicXML, SQLite и создание GUI). Внешний harness
ошибочно проверял sys.executable: Nuitka 2.7.12 подставляет <dist>/python.exe.
3883397 проверяет настоящее имя процесса через GetModuleFileNameW и сохраняет JSON
до assert. В него также вошли полный runtime audit и иконка. Повторный build успешно завершён, 41 native-файл и все notices проверены.
Portable ZIP подтверждён, установщика/Release пока нет, readiness остаётся false.

## Проверки и метрики

CI a1c4bb5: 47 passed / 8 skipped. Source self-test с реальными моделями прошёл.
14 затронутых тестов runtime audit/license/UI прошли, Ruff чист.
4 дополнительных E-GMD test фрагмента, 39.3502 с / 252 удара:
F1 isolated=0.9048, authored mix direct=0.8855, mix after Spleeter=0.8303.
Peak Working Set общей серии 361.65 МиБ, Intel i5-13420H, 4 inference threads.
Это маленькая выборка и простой искусственный микс, не общая точность на песнях.
События/аудио/веса в Git не включены, только агрегаты/источники/hashes.
Подробности: docs/CPU_BENCHMARK_RU.md, docs/benchmarks/2026-12-08-cpu.json.

## Текущая локальная правка

UI и tests/test_ui.py: проект сохраняет путь именно проанализированного файла,
если пользователь уже выбрал следующий input. Пути настроек worker копируются
до запуска. Добавлено реально прошедшее время, без вымышленного remaining ETA.
5 затронутых GUI-тестов прошли, включая отмену после реального inference progress.
Правка сохраняется отдельным коммитом; проверить git log. Нужны
push/CI и native build перед окончательной выдачей ZIP.
Видимое окно EXE проверено: импорт/анализ/play/seek/stop/editor/undo/redo/Save Project.
Сохранённый .tools/native-review/project-ui-3883397.nforge читается, raw 55 / edited 70.
Native PDF через кнопку и повторное открытие через UI ещё не завершены.

Не удалять .tools: модели, approved NumPy wheel, внешний MuseScore, тестовые E-GMD,
self-test fixtures, diagnostics прошлых Actions. Они не входят в Git/дистрибутив.
Публичного канала обновлений и встроенных GitHub-токенов нет. Никаких запрещённых
noncommercial моделей. Запуск из исходников: .venv/Scripts/python main.py.

Продолжение 15:20: ca7348b push/CI успешен (48047352396), build 48047352438
выполняется. Native GUI reopening проекта и одноcтраничный PDF теперь проверены.
Текущая правка — повторный PDF-export busy guard + snapshot пути MuseScore,
документация Portable и tag build.ps1 без Candidate. 6 GUI-тестов/Ruff/audit прошли.
Многостраничный fixture: .tools/native-review/own-long-score.nforge (1024 своих
события, без аудио); открыть через GUI EXE и экспортировать для визуальной проверки.
Окно EXE 3883397 запущено, .tools/native-userdata-3883397 отдельный appdata.

15:23: многостраничный PDF через EXE проверен (4 стр., SHA в acceptance doc).
Новая локальная правка: load_result закрывает прошлую дорожку/сбрасывает таймер;
release-gate тест использует собственный false-fixture вместо предположения, что
боевой readiness всегда false. 8 targeted tests прошли, Ruff чист. Требуется
commit/push/CI, затем дождаться build f301129 (48048580990), допуск/интеграция/тег.
