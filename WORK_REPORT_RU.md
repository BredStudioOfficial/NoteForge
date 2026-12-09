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

## Исторический отчёт Alpha1

# Отчёт о разработке NoteForge

Обновлено: 08.12.2026 15:55 (Europe/Saratov).
Разработчик: Bred Studio. Версия: 0.1.0-alpha.1 (Python: 0.1.0a1).
Приватный репозиторий: https://github.com/BredStudioOfficial/NoteForge.
Открытая лицензия для NoteForge не предоставлена.

## Текущее состояние

Опубликован **NoteForge 0.1.0 Alpha 1**, приватный Pre-release (не Draft).
Релиз: https://github.com/BredStudioOfficial/NoteForge/releases/tag/v0.1.0-alpha.1.
Тег v0.1.0-alpha.1, commit `51b337b3f211c87bbb66631b780c3a455fdf08cc`.
Workflow полностью успешен: https://github.com/BredStudioOfficial/NoteForge/actions/runs/48051494440.
main/develop интегрированы обычным fast-forward, CI обеих веток успешен.

Опубликованные assets:

- NoteForge_0.1.0-alpha.1_Portable.zip — 32637484 байт.
- SHA256SUMS.txt.
- PACKAGE_TEST_REPORT.json.
- WORK_REPORT_RU.md (снимок отчёта, включённый в версионную сборку).

SHA-256 Portable: `b6a0af9baa24c1f011fb479fdb34daa8c44c223d4e3c8f59836d5ba999fdc11f`.
Все файлы скачаны из самого Release, проверены SHA256SUMS и GitHub asset digests.
Распакованный финальный EXE: dist/NoteForge_0.1.0-alpha.1_Portable/NoteForge.exe.
Локальные native audit (41 файл/все notices) и smoke из temp/System32-only PATH
повторно прошли. Отчёты: reports/published-package-audit.json,
reports/published-native-smoke.json; они остаются локально, в Git не включаются.
Установщик не публиковался: installer_verified=false, установка/удаление не проверены.

## Что реализовано

- Приватный GitHub, main/develop, feature/fix ветки, коммиты и push по этапам;
  русская документация, шаблоны issues/PR, CI, Windows build и Pre-release по тегу.
- Локальное декодирование WAV/MP3/FLAC/M4A/OGG независимыми FFmpeg/ffprobe.
- Настоящее разделение Spleeter ONNX на drums/bass/vocals/other/backing,
  сегменты с контекстом, SHA-256 кэш stems.
- Настоящая CPU-транскрипция OAF Drums ONNX, неизменяемые исходные события,
  diagnostic JSON, waveform, отдельное квантование и постоянная темповая сетка.
- MIDI (канал 10), MusicXML с тактами/паузами/группировкой, PDF через независимый
  MuseScore 4.7.8. Проверяются точные SHA-256 внешнего рендерера и результат PDF.
- Русский тёмный Tkinter GUI, фоновый worker, progress, реальный счётчик времени,
  отмена, waveform, единый Windows MCI player, seek/stop/volume.
- Редактор времени/инструмента/силы удара, undo/redo, страницы событий;
  SQLite .nforge с исходными, редактированными и квантованными событиями.
- Менеджер двух проверенных моделей с загрузкой отдельно от Git/дистрибутива;
  SHA-256, настройки путей, локальные журналы с ротацией.
- Контракт приватных обновлений без встроенного GitHub-токена; публичный канал
  и автоматическая установка не включены.

## Проверки приложения

Критерии раздела 23 ТЗ и границы доказательств: docs/ALPHA_ACCEPTANCE_RU.md.

Видимый EXE: выбор локального аудио, full mix анализ, waveform, воспроизведение
барабанов, seek к 2 с, stop к 0 с. Изменение силы удара 55→70, undo→55, redo→70;
проект сохранён и повторно открыт через штатные диалоги, правка сохранилась.
Кнопка PDF создала реальную читаемую страницу из модельного результата.
Отдельный проект из 1024 собственных событий экспортирован тем же EXE в PDF
на 4 страницах A4: все страницы растеризованы и визуально проверены.
Не используется чужая композиция в качестве распространяемого fixture.

Native full mix CLI на собственном 4-секундном миксе создал stems/JSON/MIDI/XML.
4 TP / 0 FP / 5 FN, F1=0.6154 — совпало с исходниками. Самостоятельный EXE smoke
прошёл из временной директории: PATH только System32, без PYTHONPATH/PYTHONHOME,
venv/Tcl-путей; CPUExecutionProvider, реальный inference двух моделей,
FFT, чтение MIDI/XML, SQLite и Tk. Python socket/DNS/urllib запрещены audit hook,
ORT telemetry отключена. Это не сетевой firewall для всех native DLL.

Релизный CI 51b337b: 51 passed / 9 skipped, Ruff и license audit
успешны (run 48051494440). Отдельно native package test: 1 passed. Пропуски обусловлены отсутствием внешних программ,
специальных runtime-fixtures либо EXE в обычном CI; native тест выполняется
отдельно после компиляции. После последней локальной правки: 8 целевых GUI и
release-gate тестов прошли, Ruff чист. Полный suite повторяется в обязательном CI.

Регрессии: привязка проекта к фактически проанализированному исходнику после выбора
следующего аудио; сохранение offset/subdivision; отмена реального inference после
progress на собственной 90-секундной тишине без частичного результата; повторный
PDF-экспорт не меняет вход работающего рендерера; новый проект закрывает старую
дорожку и сбрасывает таймер. Дополнительно в видимом EXE ca7348b отменён
900-секундный собственный WAV после реального OAF progress 40%: состояние
«Обработка отменена», кнопка анализа доступна, таймер 0:12. Results пуст,
errors.log 0 байт. CI допуска 8c249bf (48050627230) также успешен.

## Точность и производительность

Подробные условия: docs/CPU_BENCHMARK_RU.md и docs/benchmarks/2026-12-08-cpu.json.
4 дополнительных E-GMD test фрагмента, 39.3502 с / 252 удара, окно ±50 мс:

| Режим | TP / FP / FN | micro-F1 |
|---|---|---|
| Изолированные барабаны | 209 / 1 / 43 | 0.9048 |
| Собственный искусственный микс напрямую | 205 / 6 / 47 | 0.8855 |
| Тот же микс после Spleeter | 181 / 3 / 71 | 0.8303 |

Intel i5-13420H, 4 inference threads, CPU; суммарный pipeline соответственно
1.4196 / 1.5849 / 8.2244 с. Peak Working Set всей Python-серии 361.65 МиБ;
это не отдельный замер EXE и не измерение на целевом Ryzen 5500.
Небольшая выборка и простой искусственный аккомпанемент не доказывают качество
на произвольных песнях. Разделение ухудшало часть kick/tom; это не скрывается.

## Лицензии и упаковка

Допущены 25 закреплённых пакетов и 2 модели. Полные исходные уведомления и SHA-256:
LICENSE_AUDIT.md, license_manifest.json, THIRD_PARTY_LICENSES.md, licenses/.
OAF Apache-2.0, Spleeter MIT/Apache-2.0, E-GMD CC BY 4.0. Запрещённые
noncommercial/research-модели не используются. Модели/аудио/пользовательские проекты,
секреты, сторонние непроверенные бинарники и виртуальная среда не входят в Git/ZIP.

Nuitka 2.7.12 Apache-2.0 и build-зависимости проверены отдельно; автоматически
обновлять нельзя. NumPy 2.2.6 собран MSVC без BLAS/LAPACK/GCC runtime. Windows build
использует hosted Windows-2022/MSVC 14.3, без загрузки MinGW/ccache/Dependency Walker.
Все native-файлы сверяются с реестром, любое неизвестное DLL/PYD блокирует пакет.
Windows-runtime CPython, Tcl/Tk, OpenSSL, Microsoft и другие notices сохранены
полностью. Подробности: docs/PACKAGING_AUDIT_RU.md.

FFmpeg/ffprobe и MuseScore — независимые внешние программы, в ZIP не включаются.
Собственные SVG/ICO созданы без сторонних шрифтов/ресурсов. Python отдельно
для Portable не нужен. Инструкция: docs/PORTABLE_RU.md.

## Ограничения и дальнейшая работа

- Установщик не проверен и не публикуется; доступен только проверенный Portable.
- Точность требует проверки слухом. OAF объединяет разновидности ударных в общие
  классы; мелодическая транскрипция пока не реализована.
- Постоянный темп, без полной карты темпа. Совпадающие квантованные удары одного
  инструмента представлены форшлагами с предупреждением; исходные времена сохранены.
- PDF открывается внешним просмотрщиком. Встроенного нотного редактора, светлой
  темы, drag-and-drop, недавних проектов и автоматических обновлений пока нет.
- Проект хранит ссылки на аудио/каталог анализа; для переноса нужны эти файлы/stems.
- Подпись EXE не настроена. Проверки не заменяют испытаний на всех версиях Windows.
- Треки Californication, Sonne, «Белые крылья» пользователь не предоставил;
  они не скачивались и не использовались для заявлений о качестве.

## Продолжение работы

Текущая запись для возобновления: RESUME_RU.md. Периодические снимки:
docs/progress/. Версионный тег не перемещать, опубликованные файлы не подменять.
Следующий этап — качество разделения и распознавания на разнообразных разрешённых
данных, затем полировка интерфейса по ROADMAP. Новые функции feature/*,
исправления fix/*; targeted tests, отчёт, отдельный commit/push и проверка CI.
