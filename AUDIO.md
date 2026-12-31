# Greek example audio

Speech is opt-in. For `requests/<slug>.json`, create `requests/<slug>--audio.json` next to it. Use exactly two keys: `deck_id` must match the integer `deck.id` in the base request, and `audio` must be `el-GR`. Keep this file under 1 KiB. Do not put these settings in the base request.

For example, [the Memory request](requests/greek-a2-memory-test.json) uses [this configuration](requests/greek-a2-memory-test--audio.json):

```json
{"deck_id": 1927315604, "audio": "el-GR"}
```

To disable synthesis, remove the audio configuration and manually rebuild the base request. A deletion alone does not trigger compilation of that deck.

## Memory examples

`memory` supports both directions. Only `Example` is spoken. The compiler embeds the same clip on both answers, never on the prompts. `Translation`, `ExampleTranslation`, mnemonics and verb forms are not sent for synthesis. Do not add an `Audio` field or `[sound:...]` tags.

## Basic examples

`basic` supports speech only with `reverse: false`. The final `Back` must contain exactly five lines, with line three empty. Only line four is spoken:

```text
αγόραζα
I used to buy

Κάθε πρωί αγόραζα ψωμί.
I used to buy bread every morning.
```

Alternatively, keep just the first two lines in `Back` and supply sentence pairs in `<slug>--patch-001.json`, `<slug>--patch-002.json`, etc. Each [patch](schemas/patch.schema.json) contains `version: 1`, the matching `deck_id` and an `examples` object mapping existing note IDs to two strings in order: example, translation. Use each note ID only once across patches. See a [working patch](requests/greek-a2-paratatikos-47--patch-001.json). These patches are not general-purpose note edits.

## Providers and privacy

Use up to 300 characters after trimming and NFC normalization. At least one letter is required and every letter must be Greek. Punctuation and spaces are allowed. Invalid examples are reported as missing audio.

Uncached sentences may be sent to Microsoft Edge TTS and Google via gTTS. Never use confidential text. Edge uses Athina for odd final digits in note IDs and Nestoras for even ones, at −10% speed. Other IDs use a deterministic hash. Google supplies a fallback voice. After three consecutive Edge failures, the compiler pauses Edge requests for 60 seconds. Pending examples get a second pass if time permits.

## Check the result

The compiler checks cached MP3s from both providers before making network requests. The default cache directory is `output/audio-cache`. GitHub Actions can restore it across builds, but cache retention is not guaranteed.

A successful build can still have missing audio. In **Summary**, look for `audio 20/20; missing 0` for a 20-note deck, even if it has 40 cards. If coverage is incomplete, inspect **Compile requests** for note IDs, reasons, provider errors and the deadline flag. Fix invalid examples or rerun the base request after a provider outage. Embedded clips play offline; autoplay depends on client settings.
