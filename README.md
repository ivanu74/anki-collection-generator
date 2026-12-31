# Anki Collection Generator

Build `.apkg` decks for Anki and AnkiDroid from UTF-8 JSON. The compiler does not use a language model. Text-only builds need no external services after installation. [Optional Greek speech](AUDIO.md) sends example sentences to external providers.

## Build a deck on GitHub

1. Copy an [example](examples/) to `requests/<slug>.json`. Use lowercase ASCII letters, digits, underscores and hyphens. For a new deck, choose a unique `deck.id`, `deck.name` and `deck.filename` (without `.apkg`). Requests are public: never include private material.
2. Open a pull request from a new branch. After review, merge into `main`. [Generate Anki decks](https://github.com/ivanu74/anki-collection-generator/actions/workflows/generate.yml) runs tests and compiles added or modified request files in a batch. Changes to documentation or examples alone do not trigger this workflow.
3. To rebuild or test a branch, select **Run workflow**, choose the branch and enter a filename without a path, such as `demo.json` (two notes, four cards). For Memory with Greek speech, use `greek-a2-memory-test.json` and check audio coverage in the run summary.
4. Open **Artifacts → anki-decks-<run number>**, extract the ZIP and import the `.apkg` file. Artifacts expire after 30 days.

## Request format v1

The [request schema](schemas/request.schema.json) defines field names and constraints. Use plain text, not HTML or media tags. Each request supports 1–5,000 notes and up to 8 MiB. Note IDs must be unique within a deck.

| Template and example | Required fields | Optional fields |
|---|---|---|
| [basic](examples/geography.json) | Front, Back | None |
| [vocabulary](examples/vocabulary.json) | Word, Translation | Transcription, Example, ExampleTranslation, Comment |
| [conjugation](examples/greek-verbs.json) | Word, Translation, Present, Imperfect, Aorist, Future | Example, ExampleTranslation, Comment |
| [cloze](examples/cloze.json) | Text | Extra |
| [memory](examples/memory.json) | Word, Translation, Example, ExampleTranslation | Association, AssociationType, Present, Imperfect, Aorist, Future, Collocation, Opposite, Related, Grammar, Comment |

`model.reverse` defaults to `false`. Set it to `true` for a second card in the opposite direction, except for `cloze`. Cloze notes generate one card per distinct deletion number. Use `{{c1::answer}}` or `{{c2::answer::hint}}` with numbers 1–99 and no nesting.

## Memory: recall a word in context

Use [Memory](examples/memory.json) when the learner should recall a meaning or a word before seeing a sentence. The forward prompt shows `Word`; the reverse prompt shows `Translation`. Both answers show the word, translation, example and its translation. Twenty notes with reverse enabled produce 40 cards, but only 20 examples need speech.

- `Association` is a short mnemonic, open by default on the answer. `AssociationType` labels it. Omit both if there is no useful cue.
- Fill in any available verb forms. The form table uses Greek tense labels. Omit the forms for a noun or phrase.
- `Collocation`, `Opposite`, `Related`, `Grammar` and `Comment` provide optional expandable reference sections. Empty sections are hidden. The current card interface uses Russian prompts and section headings.
- Enter examples directly in the note, not in patches. The compiler supplies `HasForms` and `Audio`; neither belongs in request JSON. See [Greek example audio](AUDIO.md) for setup.

## Update a deck

Keep the deck ID, note IDs, template and reverse setting stable. Changing the template or reverse setting changes the note type. Import the rebuilt package without deleting the original deck. Import settings and modification times also affect updates. Removing a request does not delete notes in Anki.

For one-way `basic` notes, [example patches](schemas/patch.schema.json) add sentence pairs by note ID without rewriting the original file. See [patch naming and layout](AUDIO.md#basic-examples). Patches also work without speech.

## Build locally (Python 3.12, Bash)

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m generator.main requests/demo.json
python -m generator.main examples/*.json
```

Packages appear in `output/`. Tests check package structure, card counts, identifiers and error handling. Review the learning content and verify rendering and playback on the target device separately.
