# Anki Collection Generator

Компилятор JSON → `.apkg` без обращения к языковым моделям или внешним API. Задания в этом репозитории публичны.

## Сборка на GitHub

1. Возьмите [пример](examples/) или [demo.json](requests/demo.json). Для новой колоды задайте уникальные `deck.id`, `deck.name` и `deck.filename` без расширения.
2. Сохраните UTF-8 JSON в `requests/имя.json` (имя: `[a-z0-9_-]+`). Push в `main` запускает тесты и сборку добавленных и изменённых заданий одним пакетом. Удаление файла не удаляет заметки в Anki.
3. Для повторной сборки откройте [Actions → Generate Anki decks](https://github.com/ivanu74/anki-collection-generator/actions/workflows/generate.yml) → Run workflow, введите `demo.json` или другое имя без пути.
4. В успешном запуске скачайте Artifacts → `anki-decks-<номер>`, распакуйте ZIP и откройте `.apkg` в Anki или AnkiDroid. Срок хранения — 30 дней. Для demo ожидаются две заметки и четыре карточки.

## Формат v1

[JSON Schema](schemas/request.schema.json) задаёт поля и ограничения. До 5000 заметок и 8 МиБ на файл. Поля — обычный текст, HTML экранируется. Медиа не поддерживаются.

| Шаблон | Обязательные поля | Дополнительно |
|---|---|---|
| basic | Front, Back | — |
| vocabulary | Word, Translation | Transcription, Example, ExampleTranslation, Comment |
| conjugation | Word, Translation, Present, Imperfect, Aorist, Future | Example, ExampleTranslation, Comment |
| cloze | Text | Extra |

`model.reverse: true` добавляет обратную карточку, кроме cloze. В cloze используйте `{{c1::ответ}}` или `{{c2::ответ::подсказка}}`, номера 1–99 без вложенности. Один номер соответствует одной карточке.

При исправлении текста сохраняйте `deck.id`, ID заметок, шаблон и reverse. Изменение шаблона или reverse меняет тип заметок. Обновление существующих записей зависит также от настроек импорта и времени изменений. Проверяйте содержание отдельно.

## Локально (Python 3.12, Bash)

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m generator.main requests/demo.json
python -m generator.main examples/*.json
```

Результаты появятся в `output/`. Тесты проверяют структуру ZIP и SQLite, количество карточек, идентификаторы и обработку ошибок. Они не заменяют проверку импорта на устройстве.
