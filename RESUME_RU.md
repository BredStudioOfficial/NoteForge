# Продолжение NoteForge

Обновлено: 08.12.2026 15:55 (Europe/Saratov).
Первый приватный Pre-release опубликован: https://github.com/BredStudioOfficial/NoteForge/releases/tag/v0.1.0-alpha.1.
Репозиторий PRIVATE: https://github.com/BredStudioOfficial/NoteForge.
Тег v0.1.0-alpha.1 → 51b337b3f211c87bbb66631b780c3a455fdf08cc.
Release workflow48051494440: success (checks/build/publish).
main/develop интегрированы без force push, CI успешен. Последний HEAD отчёта:
смотреть git log, поскольку он может следовать после неизменяемого тега.

## Готовые файлы

- dist/release/NoteForge_0.1.0-alpha.1_Portable.zip, 32637484 байт.
- dist/release/SHA256SUMS.txt, PACKAGE_TEST_REPORT.json, WORK_REPORT_RU.md.
- dist/NoteForge_0.1.0-alpha.1_Portable/NoteForge.exe (весь каталог нужен рядом).
- SHA-256 ZIP: b6a0af9baa24c1f011fb479fdb34daa8c44c223d4e3c8f59836d5ba999fdc11f.

Все файлы скачаны из Release, SHA256SUMS/GitHub digests совпали. Локальные
41 native files/notices audit и финальный EXE smoke прошли. reports/published-*.json
содержат локальную диагностику. CI51passed/9skipped, nativepackage1passed.
Без Python/Tcl/venv в PATH, реальный CPU OAF/Spleeter/FFT/MIDI/XML/SQLite/Tk.
Installer не проверен и не публиковался. Не создавать фиктивный Setup.exe.

## Проверенные сценарии

EXE: импорт/анализ/play/seek/stop/editor/undo/redo, Save/OpenProject, PDF1/4 страницы
(все просмотрены), отмена после OAF40% на собственном WAV900с без частичного
результата/errors.log. Пять WAV/MP3/FLAC/M4A/OGG с русскими именами импортированы
реальным native CLI: exit0, JSON/MIDI по7 событий, MIDI прочитан независимо.
Критерии/ограничения: docs/ALPHA_ACCEPTANCE_RU.md, WORK_REPORT_RU.md.

## Следующий этап

1. Не перемещать опубликованный тег и не подменять assets Alpha1.
2. Продолжить качество разделения/распознавания на разнообразных разрешённых
   данных; не скачивать чужие песни для fixture. Пользовательские композиции не даны.
3. По ROADMAP: встроенный нотный просмотр, светлая тема, dragdrop/недавние проекты;
   новые зависимости/веса только после полного коммерческого аудита.
4. Feature/fix ветки, targeted tests → исправления → отчёт → commit/push → CI.

F1 на4 E-GMD фрагментах: isolated .9048, own mix direct .8855, Spleeter .8303.
Это не общая точность на песнях. Peak361.65MiB — общая Python-серия, не EXE/Ryzen5500.
Темп постоянный, OAF общие классы; PDF требует внешнего hash-проверенного MuseScore.
Нет installer/полного нотного редактора/публичного update channel.

## Локальные ресурсы

Не удалять .tools: approved NumPy wheel, OAF/Spleeter, MuseScore, разрешённые
E-GMD fixtures, diagnostics и прошлые Portable. Они не входят в Git/дистрибутив.
Пути тестовой среды: .tools/native-userdata-ca7348b/settings.json. Для UI-проверки
использовать отдельный NOTEFORGE_DATA_DIR; MCI вне sandbox (require_escalated).
EXE через Python subprocess.run с абсолютными путями; PowerShell GUI-subsystem
вызов может вернуться раньше завершения. Свежие Sky handles получать после idle.
Открытой лицензии NoteForge нет; нет запрещённых noncommercial моделей/токенов.
