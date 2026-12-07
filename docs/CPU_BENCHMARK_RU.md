# Первое реальное измерение CPU

7 декабря 2026 года. Windows, Python 3.11.0, Intel Core i5-13420H,
8 ядер / 12 логических потоков. ONNX Runtime 1.22.0 CPUExecutionProvider,
4 вычислительных потока. NumPy 2.2.6 MSVC без внешнего BLAS.

OAF Drums ONNX, ревизия 771fd5529062b9f6f0b58f01cc4b9819db046f4a,
SHA-256 23d4b05ce7e9715bdb4396823d68bc886e8a958fa9f6266c0f7132b78098b521.
Порог 0.5; распознавание выполнялось по реальному аудио. Эталон не передавался
модели и использовался только после распознавания для расчёта метрик.

Источник: E-GMD 1.0.0, test split, Acoustic Kit, 4-секундная rock fill при 60 BPM.
Данные Google LLC, CC BY 4.0; Callender, Hawthorne, Engel (2020).
[Источник и лицензия](https://magenta.tensorflow.org/datasets/e-gmd).
WAV SHA-256 cfa08bff3aa81895bdd4dc1fdc1dfd699ee12dfbdceb4e6afc8cce7d58f41a6e.
MIDI SHA-256 020c1a413e04d32cadabc6e23b71874e715469068a63472824348f906223a73e.
Аудио и эталон не включены в Git; локально — `.tools/evaluation/egmd/`.

| Показатель | Результат |
| --- | ---: |
| Эталонных событий | 9 |
| Найденных событий | 8 |
| TP / FP / FN | 8 / 0 / 1 |
| Precision | 1.0000 |
| Recall | 0.8889 |
| F1 | 0.9412 |
| Средняя абсолютная ошибка времени совпавших событий | 6.67 мс |
| Inference, без загрузки модели и декодирования | 0.05334 с |
| Real-time factor | 0.01334 |

Один snare пропущен. Допуск ±50 мс, однозначное сопоставление внутри класса;
используется документированная 8-hit карта Magenta. Неизвестных эталонных классов нет.
Одновременные события одного общего класса в эталоне не удалялись.

Это проверка работоспособности на одном коротком фрагменте. Она не доказывает
точность на полном миксе, другой установке, длинных записях или пользовательской музыке.
Производительность на Ryzen 5 5500 и пиковая память здесь не измерялись.

```powershell
.venv/Scripts/python main.py analyze .tools/evaluation/egmd/sample.wav --output .tools/evaluation/oaf-result --bpm 60 --threads 4
.venv/Scripts/python scripts/evaluate_midi.py .tools/evaluation/oaf-result/transcription.json .tools/evaluation/egmd/reference.mid --output reports/oaf-egmd-first.json
```

Для повторного анализа укажите новую папку результата: существующие данные
автоматически не перезаписываются.
