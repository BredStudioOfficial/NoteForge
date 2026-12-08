# Проверка упаковщика — 8 декабря 2026

Статус: Nuitka 2.7.12 и его две закреплённые зависимости допущены как инструменты
сборки и установлены. Аудит установленного окружения прошёл: 25 пакетов / 2 модели.
Аудит итогового Windows-каталога прошёл: 41 native-файл и все полные notices
сверены по SHA-256. EXE smoke прошёл в Actions и локально вне среды разработки.
Барьер прототипа/упаковки/распространения подтверждён; каждый release повторяет
проверки. Установщик не допущен. Старый шаблон PyInstaller заменён Nuitka/MSVC.

Успешные builds: 48007919607, 48047352438, 48048580990. Последний включает
защиту повторного PDF-экспорта. ca7348b скачан, SHA256SUMS/audit/smoke повторены
локально; в видимом GUI отменён реальный inference после progress на own WAV.
Финальный tag build повторяет проверку собственного EXE перед публикацией.

## Ход аудита (исторические записи)

Проверен исходный архив Nuitka 2.7.12 из PyPI:
SHA-256 `ee28e5699005904e83250ad1b3192cf2c5b46bebbf4ae12f6fc5efa4a0368c16`.
Локальная копия: `.tools/packager-audit/Nuitka-2.7.12.tar.gz` (игнорируется Git).
В архиве нет EXE/DLL/PYD/LIB/SO. Собственная лицензия этой версии — Apache-2.0:
https://github.com/Nuitka/Nuitka/blob/2.7.12/LICENSE.txt.
Текущая версия Nuitka имеет другую лицензию, автоматически обновлять нельзя.

В setup.py для Python 3.11 указаны ordered-set >=4.1.0 и zstandard >=0.15.
До установки нужно закрепить конкретные wheels, проверить их транзитивный состав,
SHA-256 и сохранить полные notices. Вложенные appdirs/atomicwrites/pefile/YAML — MIT;
clcache/colorama/glob2/Jinja/MarkupSafe — BSD, zlib — Zlib, zstd — BSD,
python_hacl — Apache-2.0. Упаковка содержит также SCons, pkg_resources, tqdm,
stubgen/astunparse/six: необходимо завершить сверку происхождения и уведомлений
каждой вложенной копии. Наличие Apache-2.0 у проекта не заменяет этот аудит.

Для Windows принудительно выбирать имеющийся MSVC, запретить автоматическое
скачивание MinGW/ccache/зависимостей. Проверить, какие VC runtime, CPython/Tcl/Tk,
SQLite/OpenSSL и другие DLL попадут в итоговый каталог; допуск каталога выполняется
отдельно от допуска упаковщика. Использовать только одобренный MSVC wheel NumPy.
Модели и внешние FFmpeg/MuseScore не включать автоматически.

Сравнение альтернатив без установки (метаданные PyPI): cx_Freeze 8.7.4 использует
freeze-core; у него есть cabarchive LGPL. cx_Freeze 8.4.0 также зависит от cabarchive.
Старый 7.2.10 не имеет cabarchive, но требует setuptools <76, несовместимый с текущим
проверенным окружением 80.9.0, и отдельный аудит cx_Logging/LIEF. Это кандидаты,
а не разрешение на интеграцию.

Следующий шаг: закончить notices/closure Nuitka 2.7.12 и его двух зависимостей,
добавить hash-lock и CI-контроль, затем собрать standalone и выполнить реальный
offline smoke test вне установленного Python. Только после этого portable ZIP,
SHA-256, проверка установщика и решение о предварительном релизе.


## Завершённый допуск инструментов — 10:30

- Nuitka 2.7.12: Apache-2.0, sdist SHA-256 выше. Все оригинальные LICENSE из архива,
  встроенные уведомления SCons/six/Hedley/incbin/HACL и дополнительные полные лицензии
  сохранены в licenses/packager/nuitka/2.7.12. pkg_resources — MIT Setuptools;
  astunparse — BSD-3-Clause/PSF; CPython helpers — PSF; Hedley — CC0; incbin — Unlicense.
- Вложенный tqdm — MPL-2.0/MIT (не только MIT). Это инструмент сборки, не модуль
  приложения. Полная MPL-2.0 и уведомления сохранены, исходный snapshot доступен
  в закреплённом sdist Nuitka; его код не изменяется NoteForge. MPL ограничена
  соответствующими файлами и не требует раскрытия собственных файлов NoteForge.
- ordered-set 4.1.0: MIT, полный MIT-LICENSE из соответствующего sdist (wheel сам
  его не содержит, поэтому уведомление дополнено явно).
- zstandard 0.23.0: BSD-3-Clause, сохранены лицензии Python binding и встроенного
  Zstd. Для Zstd выбрана BSD-опция, альтернативная GPL-опция не используется.

Точные hashes исходного архива/wheels/бинарного расширения/notices находятся в
license_manifest.json и requirements-build-windows.txt. Эти зависимости отделены
от обычной установки среды: fetch_dependencies.py --build, pip с --no-index,
--no-build-isolation, --require-hashes. Ни MinGW, ни Dependency Walker, ни ccache
не загружаются: --msvc=14.3, --disable-cache=ccache,
--experimental=force-dependencies-pefile и закрытый stdin компилятора.

Nuitka без автоматически обновляемых зависимостей установлен локально из
проверенного sdist, два wheel также hash-проверены. 9 тестов лицензионного барьера
успешны; отдельный тест проверяет ресурсы Nuitka вне checkout. Self-test из исходников
реально проверил CPU OAF, четыре Spleeter-графа, MIDI/MusicXML, SQLite и Tk.
Это ещё не проверка EXE: выполняется Windows Actions-сборка и отдельный запуск EXE
из временной директории с удалёнными PYTHONPATH/PYTHONHOME/venv/Tcl-путями и PATH,
содержащим только System32. Python socket/DNS/urllib обращения во время self-test
запрещены audit hook; ORT telemetry выключена. Это не сетевой firewall для native DLL.


Первая Actions-сборка 48003216381 не дошла до EXE: SCons не обнаружил MSVC
на windows-latest. GCC/MinGW не скачивались, ZIP не опубликован. Исправление:
windows-2022, явное vcvars64 окружение в том же шаге и семейство MSVC 14.3.
CI коммита fb1af57 успешен: 47 passed / 8 skipped. Повторяется сборка кандидата.


## Первый настоящий EXE

Сборка 48004741064 с MSVC 14.3 создала EXE; встроенный self-test вернул 0.
Внешний harness ошибочно сравнивал sys.executable с именем EXE. В Nuitka 2.7.12
sys.executable намеренно равен <dist>/python.exe; теперь используется Windows
GetModuleFileNameW. Полный JSON сохраняется до проверки, даже при неудаче.
Следующий build включает полный Windows-runtime audit и собственную иконку.
Из distribution исключены api-ms-win-crt-*.dll из LLVM: целевые Windows 10/11
имеют UCRT в ОС. Остальные DLL принимаются только по закреплённым SHA-256;
контрольный список регистрирует 38 DLL/PYD официального CPython 3.11.0.


## Подтверждённая публикация — 08.12.2026 15:55

Release workflow 48051494440 успешен; v0.1.0-alpha.1 опубликован как Pre-release,
не Draft. Итоговый ZIP скачан из Release, SHA-256 `b6a0af9baa24c1f011fb479fdb34daa8c44c223d4e3c8f59836d5ba999fdc11f`.
Локальный аудит подтвердил 41 native-файл и все notices; итоговый EXE прошёл
повторный CPU/OAF/Spleeter/FFT/MIDI/MusicXML/SQLite/Tk smoke вне developer PATH.
Установщик отсутствует по закрытому допуску, модели/FFmpeg/MuseScore не включены.
