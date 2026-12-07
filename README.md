# NoteForge — Bred Studio

Планируемое локальное Windows-приложение для транскрипции барабанных партий.
Начальная версия: **0.1.0-alpha.1**. Сейчас подготовлена инфраструктура разработки;
рабочего прототипа, EXE и релиза пока нет.

Целевая среда: Windows 10/11 x64, Python 3.11, обязательный CPU-режим.
Музыкальные файлы обрабатываются локально. Модели распространяются отдельно
после проверки лицензий кода и весов.

## Разработка

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m pytest tests/ --junitxml=reports/pytest.xml
```

Вычислительное ядро ещё не реализовано, команда `python main.py` пока недоступна.
Порядок работ: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
Состояние и ограничения: [WORK_REPORT_RU.md](WORK_REPORT_RU.md).

## Репозиторий и сборки

Целевой приватный репозиторий: https://github.com/BredStudioOfficial/NoteForge.
Основная ветка `main`, интеграционная `develop`, новые функции `feature/*`,
исправления `fix/*`. Отдельный коммит на завершённый этап, обычный push без
перезаписи истории.

CI запускается на Windows и Linux. Сборка и релиз имеют обязательный барьер
готовности: без реальных экспортных и упакованных проверок публикация запрещена.
Правила публикации: [docs/RELEASING.md](docs/RELEASING.md).

Открытая лицензия для NoteForge не предоставлена. Права принадлежат Bred Studio.
