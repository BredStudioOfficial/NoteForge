# Аудиокомпонент Alpha 2

Проверены официальные исходники FFmpeg 9.1 (20 ноября 2026), архив
https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz, 12557532 байт, SHA-256
`1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433`.
Подпись проверена GnuPG: Good signature, fingerprint
`FCF986EA15E6E293A5644F10B4322F04D67658D8`, совпадает с опубликованным FFmpeg.
Отдельное хранилище ключей проекта; пользовательский keyring не изменён.

Исходный LICENSE.md и полная LGPLv2.1 сохранены без изменения байтов в
licenses/ffmpeg/9.1. Профиль сборки: только WAV/MP3/FLAC/M4A/OGG/AAC и PCM output,
без network/GPL/nonfree/version3/внешних мультимедийных библиотек/ассемблера.
Наличие GPL-файлов внутри неизменённого исходного архива не означает их включения
в бинарник; GPL-компоненты отключены конфигурацией. Ни Python, ни NoteForge не
линкуются с FFmpeg: только независимые процессы ffmpeg/ffprobe и обычные аудиофайлы.

Собирается MSVC на лицензированном hosted Windows-2022 (правила MSVC из аудита
Alpha 1 сохраняются). MSYS2 bash и GNU make — независимые инструменты
сборки; их бинарники в приложение не включаются. Нет дополнительной платы за FFmpeg/GNU tools
и нет раскрытия исходников NoteForge вследствие запуска отдельной программы.

Первый run 48239803184 остановился до компиляции: MSYS2 GNU Make отсутствовал.
Выбран официальный MSYS2 make4.4.1-3 x86_64, SHA-256
`af0bdba17f06fe037f0194069adaa31a8fe45f1a11381501896aea1fae37bd5d`,
https://repo.msys2.org/msys/x86_64/make-4.4.1-3-x86_64.pkg.tar.zst.
Проверен хеш из https://packages.msys2.org/packages/make, GPLv3 сохранена полностью
в licenses/build-tools/make/4.4.1/COPYING. Исходники GNU Make4.4.1:
https://ftp.gnu.org/gnu/make/make-4.4.1.tar.gz, SHA-256
`dd16fb1d67bfab79a72f5e8390735c49e3e8e70b4945a15ab1f81ddb78658fb3`;
MSYS2 source recipe: https://mirror.msys2.org/msys/sources/make-4.4.1-3.src.tar.zst.
Системный Windows tar извлекает только usr/bin/make.exe после SHA-проверки архива,
без установки глобального пакета и без обновления compiler/toolchain.

Run48240615567 запустил проверенный GNU Make, но MSYS2 преобразовал пути INCLUDE/LIB
и MSVC не нашёл ctype.h/windows.h. Эти три переменные (INCLUDE/LIB/LIBPATH)
теперь исключены из автоматического преобразования среды. До configure добавлена
проверка компиляции собственного файла с системными заголовками, чтобы ошибка
окружения выявлялась немедленно. Конфигурация лицензий/кодеков не изменена.

Run48241976294 прошёл раннюю MSVC-проверку, но make использовал смешанную среду
Git-for-Windows/MSYS2: sed повреждал сохранённую конфигурацию, дочерние команды
теряли SDK paths. PATH теперь начинается с выбранного MSVC bin, затем MSYS2 usr/bin,
затем остальные исходные пути. Так MSVC link.exe остаётся первым, а MSYS DLL/sed/sh
для make берутся из одного дистрибутива. Права/профиль кодеков не расширяются.

Полный соответствующий исходный архив, оригинальные лицензии и BUILD_RECIPE.sh
сопровождают результат сборки. Источники не меняются. Динамические библиотеки
FFmpeg остаются заменяемыми, имена не скрываются. В продукте должны сохраняться
уведомление FFmpeg/LGPL и доступ к соответствующим исходникам. Компонентные права
и разрешённое исследование/замена библиотек не ограничиваются условиями NoteForge.

Правила upstream: https://ffmpeg.org/legal.html.
Источник и ключ: https://ffmpeg.org/download.html.
Профиль: scripts/build_ffmpeg.sh. SHA-проверка/receipt: scripts/build_ffmpeg.py.

Статус: исходники и профиль рассмотрены; собранные бинарники ещё НЕ допущены к
пользовательскому дистрибутиву. Actions создаёт только внутренний кандидат.
Нужно проверить состав DLL/imports, конфигурацию/лицензию, все пять форматов,
запуск с System32-only PATH, записать hashes в реестр компонентов и пройти
чистую установку. Это не заменяет оценку применимых к распространению патентных
прав в соответствующей юрисдикции; платные кодеки/библиотеки не подключаются.


## Допуск проверенного аудиокомпонента

Build48243161827 успешен. Все SHA-256 BUILD_REPORT проверены после скачивания.
PE imports всех9 native-файлов: только собственные FFmpeg DLL, ранее проверенный
vcruntime140 и Windows Kernel32/Shell32/Bcrypt/UCRT. GCC/MinGW/сетевых/codec DLL нет.
Полная конфигурация -buildconf корректна (исправление MSYSPATH подтверждено).
WAV/MP3/FLAC/M4A/OGG с кириллицей реально декодированы в PCM16 44100 mono по4с,
из постороннего cwd с PATH только System32. ffprobe также работает.

В license_manifest.json добавлен строго ограниченный redistributed_programs entry:
9 native binaries и14 файлов bundle, включая полный source archive/recipe/licenses.
Stage копирует только эти файлы после проверки всех hashes до первой записи.
*.lib, headers и примеры внутреннего build artifact в приложение не копируются.
Package audit теперь проверяет также bundle/source/notice hashes. MS CRT остаётся
покрыт отдельными исходными CPython Windows условиями, не LGPL.
Это допуск аудиокомпонента, не допуск Alpha2 installer/чистой Windows.
