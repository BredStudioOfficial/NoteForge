# Продолжение NoteForge

8 декабря 2026, 15:31 (Europe/Saratov). Разработка продолжается.
Репозиторий PRIVATE: https://github.com/BredStudioOfficial/NoteForge.
Текущая ветка feature/alpha-prerelease. Git log — источник точного HEAD.

## Выполнено

CPU OAF/Spleeter, FFmpeg import, MIDI/MusicXML/PDF, SQLite, русский Tk GUI,
worker/cancel, Windows player, editor/undo/redo, grid/subdivision persistence.
Аудит 25 пакетов / 2 моделей, hash-lock/notices и Nuitka2.7.12/MSVC standalone.
Собственная иконка. Ни весов, ни внешних FFmpeg/MuseScore в дистрибутиве нет.

Windows builds успешны: 48007919607 (3883397), 48047352438 (ca7348b),
48048580990 (f301129). ca7348b скачан в .tools/portable-ca7348b и локально прошёл
SHA256SUMS + 41 native files/notices audit + smoke из temp с System32-only PATH.
Локальные отчёты reports/local-native-smoke-ca7348b.json и package-audit.
CI aa79dcc (48049535232) и e5c6a8d (48050092636) успешны.

Через EXE 3883397 проверены open/analyze/play/seek/stop/editor/undo/redo,
Save/Open Project и PDF на 1/4 страницах. Все PDF-страницы просмотрены.
Критерии: docs/ALPHA_ACCEPTANCE_RU.md, актуальный отчёт WORK_REPORT_RU.md.
Readiness prototype/redistribution/windows=true по доказательствам, installer=false.

## Ближайшее действие

15:33: в видимом EXE ca7348b отменён 900-секундный own WAV после OAF40%.
«Обработка отменена», таймер0:12, results пуст/errors.log0. CI 8c249bf успешен
(48050627230). Документальные доказательства обновлены перед интеграцией/тегом.

Сохранить текущую документацию/готовность, push и дождаться CI. Обычным ff-only
интегрировать историю в develop/main, создать и push v0.1.0-alpha.1 (тега ещё нет).
Release workflow сам повторяет CI/build/native audit/smoke/SHA и публикует только
Pre-release. После успеха проверить assets и их SHA, обновить запись точным run/hash.
Не публиковать Setup.exe: установка/удаление не проверены, Inno не допущен.

## Локальные ресурсы

Не удалять .tools: approved NumPy wheel, OAF/Spleeter, внешний MuseScore,
E-GMD CC BY fixtures, diagnostics и portable builds. Пользовательских песен нет.
.tools/native-userdata-3883397/settings.json содержит отдельные тестовые пути;
можно использовать NOTEFORGE_DATA_DIR для UI-проверок без изменения глобальных.
Старое окно EXE может быть открыто; получать свежую inventory Sky, старые handles
после idle недействительны. MCI звук проверять вне sandbox (require_escalated).
Для subprocess EXE использовать Python subprocess.run с абсолютными путями;
PowerShell GUI-subsystem invocation может вернуться до окончания обработки.

## Ограничения

F1 на 4 E-GMD фрагментах: isolated .9048, own mix direct .8855, after Spleeter .8303.
Не общая точность на песнях. Peak361.65MiB относится к общей Python-серии,
не к EXE/целевому Ryzen5500. Постоянный темп, общие OAF классы.
Нет installer/inline score/light theme/dragdrop/recent projects/public updates.
Дальше улучшение качества/полировки по ROADMAP. Открытой лицензии NoteForge нет.
