# Anki Collection Generator

For deck requests, change only `requests/<slug>.json` unless explicitly asked to develop the compiler. All committed data is public. Never commit private data or secrets.

1. Read `schemas/request.schema.json`, README and the matching example. Inspect existing requests before choosing IDs. Use UTF-8 and lowercase ASCII slugs matching `[a-z0-9_-]+`.
2. For new decks choose a unique positive deck ID up to 2147483647, name and filename stem. On updates read the entire current request, preserve deck and note IDs, template and reverse; do not remove notes without permission.
3. Use plain text, no executable code, HTML or media. Use only basic, vocabulary, conjugation or cloze. Never reverse cloze. Check required fields, note ID uniqueness, facts, translations and requested note vs card counts. Limit each request to 5000 notes and 8 MiB.
4. If available, validate by running `python -m generator.main requests/<slug>.json`. Commit authorized requests to main in one push for automatic generation.
5. Check the matching Actions run when tools permit. Report the actual status and artifact link if available. Otherwise link to the workflow page and explicitly mark the build unverified. Do not claim a successful build based on a push alone.
