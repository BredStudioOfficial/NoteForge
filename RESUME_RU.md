# Alpha 2 опубликована в Releases — 09.12.2026 16:13

По прямому указанию владельца опубликован тестовый Pre-release
NoteForge 0.1.0 Alpha 2, тегv0.1.0-alpha.2 наa13efda60f6b7fca2ccf3c14f265b7c0d23b3622.
https://github.com/BredStudioOfficial/NoteForge/releases/tag/v0.1.0-alpha.2
Прямой Setup:
https://github.com/BredStudioOfficial/NoteForge/releases/download/v0.1.0-alpha.2/NoteForge_0.1.0-alpha.2_Setup.exe

GitHubRelease475131675: draft=false,prerelease=true. Все4asset загружены и
проверены по размеру и серверномуSHA256digest: Setup,SHA256SUMS,WORK_REPORT_RU,
PACKAGE_TEST_REPORT. SHA Setup4fe4f2e76ac3f0e65626eae82f47d111ff75a98d5097c955c1ade51de942f4e4,
59735384байта. Анонимный GET Setup вернул200, размер совпадает, заголовок MZ;
вход GitHub для этого прямого скачивания не требуется.

Это отдельное разрешение владельца на тестовую публикацию до полной приёмки
на втором чистом ПК. Не записывать clean_windows_accepted=true и не менять
release-readiness false: проверка не выполнялась. Автоматический барьер не ослаблен.
Release notes и свежий внешний WORK_REPORT явно указывают этот статус.
Alpha1/tag/assets не изменялись. Исходный Setup не пересобирался и не менялся.

Инструкция для второгоПК обновлена на Releases/прямойSetup; Actions больше не
является основным способом получения этой версии. Ждём фактический результат
установки/подготовки/GUI/нот на отдельномПК, затем остальные сценарии приёмки.

# Готовая сборка для второго ПК — 09.12.2026 15:49

Репозиторий Public: https://github.com/BredStudioOfficial/NoteForge.
Анонимный доступ проверен. Лицензия NoteForge не менялась.
Windows build48291685595 завершена success, sourcea13efda60f6b7fca2ccf3c14f265b7c0d23b3622.
Скачать: https://github.com/BredStudioOfficial/NoteForge/actions/runs/48291685595/artifacts/16277339110

В windows-candidate находятся NoteForge_0.1.0-alpha.2_Setup.exe (59735384байта),
SHA256SUMS.txt, PACKAGE_TEST_REPORT.json, WORK_REPORT_RU.md. Все три SHA локально
сверены после скачивания, совпадают. SHA Setup:
4fe4f2e76ac3f0e65626eae82f47d111ff75a98d5097c955c1ade51de942f4e4.
Это тестовый установщик, не Portable. Для скачивания Actions нужен вход GitHub.

CI:72passed/15skipped/0failures, отдельно2nativeNSISprobes passed и настоящий
packaged CPU/GUI/MIDI/MusicXML/SQLite/Spleeter smoke passed. Последний docsCI
48294606171 (8413520) также success. Локальные исправленные install/reinstall/
uninstall/repair результаты описаны ниже и в docs/INSTALLER_AUDIT_RU.md.

Пользователь подтвердил отдельный ПК и попросил сборку на GitHub. Ссылка уже дана.
Инструкция: docs/ALPHA2_SECOND_PC_RU.md. Следующий шаг зависит от реальной
установки на втором ПК: получить версию Windows, чистоту окружения, результат
подготовки/запуска/распознавания/нот, затем остальные сценарии. Не считать
наличие второгоПК доказательством чистоты. Все release-readiness флаги остаются
false, Alpha2 Release/тег не создавались. Alpha1 tag/assets не изменялись.

Машиночитаемые сведения: docs/builds/alpha2-a13efda.json. Локальные оригинальные
артефакты: .tools/alpha2-build-48291685595/release и diagnostics. Исходная ветка
feature/alpha2-installation-and-ux. На текущем ПК ещё открыто тестовое приложение
через StartMenu ярлык, диалог выбора аудио; его дальнейший UI-test не завершён.

# GitHub и передача на второй ПК — 09.12.2026 15:44

По прямому указанию владельца BredStudioOfficial/NoteForge переведён в Public.
GitHub CLI подтвердил PUBLIC; анонимный GET GitHub API вернул200/private=false.
До переключения проверены все refs/история:501 уникальный blob,5071977байт;
явных credential patterns, приватных ключей, запрещённых данных/бинарников,
персональных Windows-путей не выявлено. Author email domains:users.noreply.github.com.
Полный локальный результат:.tools/pre-public-audit.json. Лицензия NoteForge не менялась.

Пользователь подтвердил наличие отдельного ПК и попросил скачать Setup с GitHub.
Новая Windows build48291685595,a13efda выполняется: CIуспешен,72passed/15skipped,
плюс обязательные2 настоящие NSIS-пробы прошли перед упаковкой. Windows EXE пока
компилируется. Нельзя считать артефакт доступным до его фактической загрузки.

Подготовлена docs/ALPHA2_SECOND_PC_RU.md с установкой и первым циклом проверки.
Репозиторий открывается без входа; скачивание Actions artifacts через GitHub UI
требует аккаунта GitHub (проверено по официальной документации). Публичного
Alpha2 Release пока нет: чистая Windows ещё не проверена. Сборка для передачи —
именно windows-candidate, внутриSetup,checksums иотчёты, не Portable.

Свежая локальная установка c144013 + исправленныйNSIS в новойпапке с отсутствующим
renderer прошла53.86с. Модели и оригинальный MSI SHA-кэш были заранее скопированы,
renderer создан автоматически; реальный health завершился за7.08с. Не clean test.
Отчёт:.tools/installer-test-c144013/host-first-renderer-install.json.

Установленный EXE запущен через настоящий StartMenuярлык. Home осмотрен. Открыт
диалог выбора аудио; дальнейший GUI-тест отложен по приоритету передачи Setup
на другой ПК. Его не считать завершённым. Последний core-native payloadc144013,
текущийисправленныйuninstaller а13efda. Пока ожидаем GitHubbuild, затем скачать/
проверитьточныйSetup/SHA и датьссылкунаartifact. ИсходныеAlpha1tag/assetsнеизменялись.

# Проверка исправленного удаления — 9 декабря 2026, 15:29

Локальный Setup .tools/alpha2-nsis-fix-v2, nativec144013, SHA256
1951a2c956f0247dec6638810b01d559abbfa0335502b20df61e6af98305e1e2.
Две последовательные установки: exit0,19.98с/17.94с. Удаление проверило3339
записей файлов трёх версий, осталось0. Регистрация снята, три авторских SQLite-
проекта сохранены с исходным SHA/содержимым, userdata не удалена. Модели/renderer
были готовы. Локальный отчёт:.tools/installer-test-bc5f393/host-fixed-install-uninstall.json.

Ранее также прошёл ремонт испорченного FFmpeg внутри установленного EXE23.86с,
с реальным CPU/export/PDF health и сохранением проекта. Два NSIS integration
probe passed; четыре installer payload/acceptance теста passed, Ruff чистый.
Следом commit/push/Actions и свежая managed-renderer установка на c144013 с
проверенным MSI-кэшем; затем GUI через ярлык. Чистая Windows не подтверждена.

# Продолжение разработки — 9 декабря 2026, 15:27

Доступ к локальному runtime восстановлен после сбоя запуска PowerShell/Node.
Рабочая ветка feature/alpha2-installation-and-ux; дерево до продолжения чистое,
HEADc144013. CI и Windows build48259393863 успешны. Setup59735862байта,
SHA256b50e828f563afdc2b867168620e7b97aa996241c316ab8e5ce172b2bd53cd7b8.
Артефакты скачаны, все три опубликованных в Actions checksum проверены.
Alpha2 в GitHub Releases не публиковалась, readiness=false.

На прежнем установленном EXE85fe10a намеренно повреждён только тестовый
components/ffmpeg/bin/ffmpeg.exe. prepare-runtime --silent восстановил его из
встроенного резерва, затем прошёл CPU/MIDI/MusicXML/PDF/system-PDF health за23.86с.
Реальный авторский SQLite-проект QA_проект.nforge внутри папки приложения
сохранил SHA и содержимое. Компоненты моделей/renderer уже были локально готовы.

Реальное удаление обнаружило дефект: rootфайлы удалялись, вложенные оставались
из-за прямых слешей в install-files.txt. Старый uninstaller убрал регистрацию,
поэтому этот тест НЕ успешный. Проект и userdata сохранились. Исходные списки
из точного85fe10a payload восстановлены только в тестовой папке для повторной
проверки исправления, пользовательский проект не менялся.

Исправление пока в рабочем дереве: UninstallFiles.nsh нормализует слеши,
проверяет reparsepoints всех родительских папок и сохраняет списки/регистрацию
при занятом файле для повторной попытки. Общий код использован в двух настоящих
NSIS integration probes: Unicode/nested/проект/внешняя junction/traversal и
locked-file/retry. 2passed за1.02с. Пробы не ставят приложение/модели и не меняют
HKCU/ярлыки. Добавлен обязательный early gate в Windows build workflow.

Собирается локальный исправленный Setup на неизменённом аудированном native
payloadc144013: .tools/alpha2-nsis-fix-v2. Следом install/reinstall/uninstall
на тестовом applicationroot с реальным проектом; затем docs/commit/push/Actions
и проверка настоящего GUI через ярлык. Чистая Windows по-прежнему отдельный
непройденный барьер. Никакие флаги приёмки не выставлены.

# Состояние Alpha 2 — 9 декабря 2026, 12:10

Нативная сборка 48253252366 (85fe10a) успешна, CI 48253228582 зелёный.
Кандидат Setup: 59735878 байт; SHA-256
e551da7a64f86ec373a6aa72c8200e9212fb9952487232899965ac348451a1f6.
Артефакты: .tools/alpha2-build-48253252366. Исходный пакет распакован для
диагностики в .tools/alpha2-native-85fe10a. Публикации Alpha2 нет.

Первая установка bc5f393 в пустую папку данных НЕ прошла. Все 5 ONNX файлов
были скачаны и проверены. Загрузка MSI оказалась долгой; тестовый родитель
остановил Setup через 900с. Дочерняя подготовка затем сообщила ошибку MSI.
Успех/ярлыки/регистрация не созданы. Этот результат не считать приёмкой.

Ошибка воспроизведена отдельно и диагностирована по полному MSI log:
1603 / Error1304, путь одного QML-файла достиг260 символов. Это ограничение
Windows Installer, не нейросети/лицензий/DLL. Проверка гипотезы DLL-пути дала
exit0, поэтому сброс DLL search path в продукт не добавлялся.

Исправлено в исходниках (ещё НЕ в скачанном Setup): извлечение MSI в короткую
системную временную папку, затем проверка, копия рядом с целевым каталогом,
повторная проверка и атомарная замена. Старые пользовательские файлы сохраняются.
Проверенный MSI кэшируется по SHA для повторной попытки. Полный системный log и
код возврата сохраняются локально. Запас места увеличен до2ГБ для временных копий.
На том же длинном пути реальная подготовка успешно прошла (MSI exit0), все2397
файлов проверены; использован заранее проверенный локальный MSI-кэш.

Сейчас запущена установка второго Setup на текущем хосте с уже подготовленными
моделями/renderer, чтобы независимо проверить NSIS/copy/health/ярлыки/удаление.
Это не чистая установка и не тест автоматической загрузки. Папка:
.tools/installer-test-bc5f393, отдельный userdata. Результат ещё ожидается.

Независимые quality-метрики и ограничения сохранены в docs/ALPHA2_QUALITY_RU.md.
Главный экран осмотрен при876×633: кнопки доступны. DND-жест/финальныйresult нового
EXE ещё не проверены. Подготовлен fail-closed promotion точного проверенного
Setup вместо публикации пересобранного бинарника; код пока не закоммичен.

Далее: targeted tests исправления, документация, commit/push/CI, новый Setup;
реальные install/reinstall/uninstall/repair и сохранение проектов. Чистая Windows
по-прежнему недоступна, readiness=false. Alpha1/tag/assets не менять.

# Alpha 2: сборка и измерения — 9 декабря 2026, 11:33

Native build48250019096 успешен, sourcebc5f393. Setup45674955bytes,
SHA1e24ef81124be8ed8a8bbed07727d569925b969799935981306074b2f8be0fa7.
Это внутренний кандидат, без последних offline repair/hybrid изменений.
Артефакты скачиваются в .tools/alpha2-build-48250019096; self-test внутриEXE
CPU/GUI/MIDI/XML/SQLite/Spleeter прошёл наGHA приSystem32-onlyPATH безсети.
Первый actualSetup gate: открытыйsourceNoteForge удерживаетmutex; silentSetup
вернул1, папка не создана, HKCUрегистрация неизменна. Рабочее приложение не убито.

Сравнение12 новыхtestE-GMD,309.38с/2495ударов завершено, frozenplan7c3be07.
MicroF1direct.3605/separated.3704/hybrid.3615. Основной путьseparated сохранён
по заранее принятому правилу. Качество на сложныхkits невысокое, многоhi-hatFN;
не обещать общую точность на песнях. На прежних4миксах повторены точно старые
TP/FP/FN: direct205/6/47,separated181/3/71. Подгонки поэталонунебыло.
Полные метрики/условия: docs/ALPHA2_QUALITY_RU.md и docs/benchmarks/.
Аудио/MIDI/транскрипционные события вGitне добавлены.

UIsource перезапущен, обновлённыйhome осмотрен: graphite/purple, roundedbuttons,
минимумконтролов. Уменьшена ширина до876px, горизонтальных обрезанийhomeнет;
высота/итоговыйresult/DNDgesture ещё требуют проверки. Сейчасsourceapp открыт,
перед actualSetupположительнымтестомзакрытьегообычнометодом.

Следом установка Setup на текущем хосте с отдельнымdata_root, проверка download/
health/ярлыков/reinstall/uninstall/проектов, новыйкандидатпоследнегокода.
ТекущийхостнечистаяWindows. CleanVMнедоступна, readiness=false, релизаAlpha2нет.

# Alpha 2: автономный ремонт аудиокомпонента — 9 декабря 2026, 11:16

Добавлен встроенный детерминированный резервный ZIP всех14 одобренных файлов
FFmpeg; SHA bd59b06aa3cef5ce6fccc191c69c00cf69d90d9772fabfc1add7f01fd469b990.
Сборка создаёт его из проверенного artifact, package audit проверяет SHA.
При повреждении компонент восстанавливается локально, без GitHub-токена/сети,
с проверкой состава/каждого SHA до замены. Прежняя папка сохраняется, отмена
до замены не портит её. Проверен настоящий 14-file recovery после намеренного
повреждения копии ffmpeg.exe. 7 focused tests passed/1 opt-in skipped; Ruff чистый.
Self-test освобождает уничтоженный Tk root до запуска следующего ML worker.
CI48249998098 успешен, native build48250019096 выполняется на bc5f393 без
последнего ремонта (после успешной проверки потребуется новый кандидат).

# Alpha 2: NSIS Setup candidate — 9 декабря 2026, 11:15

Подготовлены installer/NoteForge.nsi и scripts/build_installer.py. NSIS3.13
Unicode/zlib, оригинальные licenses и hashes зарегистрированы. Компиляция с
искусственным неработающим payload прошла без warnings: это ТОЛЬКО syntax/stub
проверка, не рабочая установка. Нативного нового payload пока нет.

Per-user, Win10/11x64, disk check, staged prepare-runtime, отдельные папки версий,
повторный health check из конечного пути до ярлыков/registry, optional desktop,
Start menu/uninstall. App marker просит закрыть приложение без принудительного
завершения. Uninstall по точным Unicode-спискам, только пустые RMDir, data_root
и неизвестные пользовательские файлы не удаляются. Реальные сценарии ещё нужны.

9 installer/package/release-gate tests passed, Ruff чистый. Legacy6 UI tests
прошли отдельно. Объединённый процесс снова воспроизвёл Tcl failure после
первого root; используется уже проверенная CI изоляция GUI процессов.

Native build48248834258 остановлен на license audit до сборки: Git преобразовал
CRLF в LF в JSON-индексе MuseScore. Индекс теперь записан каноническими LF,
его SHA пересчитан; следующий CI/build должен подтвердить исправление.

Alpha2 build теперь создаёт Setup; InternalCandidate ZIP только diagnostics
Actions, не пользовательский release. Release требует отчёт чистой Windows и
SHA точного Setup; отсутствующий/чужой SHA/неполные проверки блокируют публикацию.
Никакие readiness-флаги не выставлены. Alpha1/tag/assets не менялись.

Следом настоящий native build/Setup и функциональные проверки, локальное
восстановление FFmpeg, independent direct/separated/hybrid comparison,
окончательный Windows UI review. Чистая Windows по-прежнему отдельный блокер.

# Alpha 2: автоматическая подготовка runtime — 9 декабря 2026, 11:05

CI48247578197 успешен: разделены процессы core/studio и legacy-editor, все
тесты остаются обязательными. Предыдущий сбой повторного Tk не маскируется
исключением тестов. Коммит e76e2b0 загружен.

Официальный MuseScore MSI: прямой publisher download, SHA1c0e0b3d...c12dad,
134897664 байта. Системное /a /qn /norestart извлекает административный образ
без регистрации второй программы и без UAC. Проверены 2397 файлов по SHA,
кириллица/пробелы, сохранение прежней папки с user-project.nforge и реальныйPDF.
3 component tests passed27.26s. PortableApps /S не работает автоматически,
отказались от этого варианта; тест остановлен по таймауту180с.

Реализован prepare-runtime (GUI retry/cancel/реальные bytes, silent для CI),
общая автоматическая подготовка/восстановление моделей и нотного движка.
Настоящий health check: FFmpeg decode + Spleeter/OAF CPU на авторской тишине,
MIDI/MusicXML/PDF + Windows.Data.Pdf page. На текущем хосте прошёл за3.58с.
Это не метрика распознавания музыки и не clean-Windows acceptance.

NSIS3.13 оригинальный архив SHA проверен, извлечён только в .tools/nsis.
Уведомления сохранены, Setup ещё предстоит реализовать/собрать/проверить.
Следом NSIS zlib per-user installer, сохранение проектов и прежней установки,
native build, independent quality comparison, clean-Windows gate.
Чистая Windows по-прежнему недоступна, Alpha2 не опубликована, readiness=false.

# Alpha 2: управляемый аудиокомпонент — 9 декабря 2026, 10:52

Завершён аудит FFmpeg build48243161827: SHA всех файлов, PE imports (только
локальные FFmpeg/CRT и системные Windows DLL), пять реальных форматов при
System32-only PATH. В реестре допущены ровно 14 файлов: 9 EXE/DLL, полный
неизменённый исходный архив, рецепт сборки и 3 исходных уведомления. Сборка
копирует только whitelist после проверки всех SHA, без .lib/headers/examples.
Добавлены экран лицензий и адаптация home к высоте окна.

Локально: Ruff чистый; license audit passed; 12 license/staging тестов прошли;
7 UI/editor тестов прошли, 1 интеграционный пропущен без opt-in.
CI48245029289: 54 passed/10 skipped/6 errors, повторное создание Tk не прочитало
init.tcl на Python3.11.9. Локально не воспроизведено. CI закреплён на проверенном
runtime3.11.0, как native build; повторный CI ещё нужен, причина не объявлена
исправленной. NSIS уведомления подготовлены, installer ещё не реализован.
MuseScore официальный asset URL/size/digest подтверждены через GitHub API.
Следом audit managed install + bootstrap, NSIS Setup, independent evaluation.
Чистая Windows недоступна: обязательный блокер релиза Alpha2 остаётся.

# Alpha 2: новый пользовательский интерфейс — 9 декабря 2026

Реализован новый default GUI (studio.py): отдельные home/process/result, минимум
главных элементов, технические параметры/редактор/диагностика отдельно. Автоматически
читаются теги/название/длительность/предварительный BPM/реальная waveform.
Основная кнопка запускает реальный Spleeter+OAF CPU и MusicXML/PDF до атомарного
завершения результата. Ноты отображает Windows.Data.Pdf внутри ScoreViewer:
страницы, масштаб, полноэкранное окно. PDF-export больше не запускает viewer.
Есть экспорт drums/backing WAV и Save/OpenProject с повторным созданием нот
именно из сохранённых edited events (не из оригинального массива).

Вне sandbox прошли 3 реальных UI/score теста за7.51с: модельный результат,
embedded PDF, экспортPDF/backing, изменение/сохранение/повторное открытие проекта,
страницы/масштаб/fullscreen. Старые6 editor/UI тестов и3 transcription прошли.
Исправлены таймеры закрытия и привязка Tk PhotoImage; тесты освобождают Tk объекты
в главном потоке, без PytestUnraisableExceptionWarning. Обычный pyreadline cleanup
под sandbox может печатать свой Console.__del__, это не ошибка приложения.

Через реальное Windows UI осмотрены home и result. В source app выбран разрешённый
4-секундный synthetic_mix, metadata прочитаны, нажата единственная кнопка, получен
результат: waveform, playback controls и настоящая партитура внутри окна.
Позже доработаны стили scrollbar/combobox/progress и waveform выбранного файла
на home (новый запуск/визуальная проверка этих последних правок ещё нужны).
Подключены системные Windows DPI/FileDrop API без сторонней библиотеки; сам
жест перетаскивания через Explorer ещё не подтверждён, не считать проверенным.

Runtime paths управляются автоматически. RestoreRuntime уже ремонтирует модели
с SHA/progress/cancel, но полная автоматическая установка внешних программ ещё
не закончена: нельзя утверждать, что готов installer/чистаяWindows. Все readinessfalse.

FFmpeg минимальный MSVC build48243161827 успешен (82fca4a). Artifact скачан в
.tools/ffmpeg-candidate-48243161827. Все хеши BUILD_REPORT сверены. Конфигурация
LGPL2.1+ профиль, no network/GPL/nonfree; все5 WAV/MP3/FLAC/M4A/OGG с кириллицей
реально decoded в PCM44100 mono при System32-only PATH. Нужен оставшийся аудит
DLL/imports и регистрация бинарных hashes перед включением в installer.

Текущая ветка feature/alpha2-installation-and-ux. Чистая Windows по-прежнему
не доступна/не подтверждена; это обязательный блокер публикации Alpha2.
Следом managed FFmpeg bundle + официальный автоматический MuseScore install,
NSIS installer и чистые тесты; direct/separated/hybrid на независимом наборе.
Alpha1/tag/assets не менять. Сохранены полное ТЗ и записи предыдущих этапов.




## Продолжение 9 декабря: сборка управляемого аудиокомпонента

Восстановлены ветка/два успешных CI: 48060883932 (9da4412) и 48061608607 (a7d5a1b).
Подготовлен внутренний FFmpeg9.1/MSVC build из официального SHA/PGP-проверенного
архива. Нет network/GPL/nonfree/сторонних codec libs; source/полнаяLGPL/recipe
сопровождают кандидат. scripts/build_ffmpeg.py/sh, workflowffmpeg-component.yml.
Бинарники не допущены до реального build/imports/5formats/hash-audit.
Следом встроить PDF pages/zoom в новый UI, managed components/installer NSIS.
Чистая Windows остаётся отдельным обязательным барьером, readiness=false.



## Автоматическое восстановление моделей — 8 декабря 2026

Загрузка поддерживает отмену и фактический прогресс по полученным байтам.
Повреждённый локальный файл заменяется только после полной SHA-256/size-проверки
нового файла; при сетевой ошибке/повреждении/отмене прежний файл не затрагивается,
временный .part удаляется. Проверенный файл не скачивается повторно.
Пользовательская ошибка больше не предлагает команду models download.
7 затронутых тестов модели/repair/paths/transcription прошли; следующий этап —
управляемые пути/проверка всех компонентов и новый UI, без ручной настройки.

# Alpha 2 — текущая разработка

Ветка feature/alpha2-installation-and-ux. Требования сохранены полностью в
 docs/ALPHA2_REQUIREMENTS_RU.md. Версия0.1.0-alpha.2, все readiness=false.
Новые обязательные флаги: installer_verified/clean_windows_installer_verified.
Alpha1/tag/assets не менять. Пользовательский релиз Alpha2 — только Setup.exe,
Portable исключительно внутренний. Не публиковать до реальной чистой установки.

Первый этап: собственный адаптер системного Windows.Data.Pdf, без новой сторонней
PDF-библиотеки, без внешнего viewer и без изменения execution policy. Прочитана
реальная партитура4стр., страница2 отрисована1100x1557 и визуально проверена.
Тест2 страниц/двухмасштабов/кириллицы/опасных символов и отсутствующей страницы
прошёл вне sandbox. В sandbox WindowsPDFbroker запрещает доступ (не admin app).
ОС-компонент и границы использования документированы в license_manifest.json
и licenses/system-services/WINDOWS_PDF_NOTICE.md, включены в notice audit.

Чистая Windows пока блокер приёмки: хост Win11Pro26300, HypervisorPresent=true,
нет WindowsSandbox.exe, VMware/VirtualBox/QEMU не найдены. Чтение optionalfeature
требует admin; ничего не включалось/не перезагружалось. Разработка продолжается.

Следом: автоматическая подготовка/repair компонентов с SHA/progress/retry/cancel,
новый UI загрузка/обработка/результат + embedded score, установка независимых
FFmpeg/нотного движка и моделей без ручных путей. NSIS рассматривается как
бесплатный installer; полный аудит выбранной версии до использования.
Независимо проверить direct/separated/hybrid до выбора default, без вымышленныхударов.
Подробности: docs/ALPHA2_ACCEPTANCE_RU.md. Локальные модели/инструменты .tools
сохранены; старый Alpha1 baseline .9048/.8855/.8303, не общая точность на песнях.

## Историческая запись Alpha1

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
