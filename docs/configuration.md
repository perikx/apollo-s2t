# Configuration

`config.json` is created by setup. **Settings** opens the in-app controls:
recording keys, behavior, prompt profile, vocabulary and recovery retention.
**Models** offers a ranked list of primary, fallback and rewrite models with USD pricing.
Changes save atomically and apply to the next recording; key rebinding is blocked
while recording. If you edit the JSON file directly, quit and restart Apollo.
`setup.bat` preserves existing settings; the executable opens the same terminal setup on first run.
[`config.example.json`](../config.example.json) shows every shipped default.
Apollo keeps only settings that you may want to change. Values that never change
(audio format, URLs, timeouts, token limit) are constants in the code. Old files
may still contain them. Apollo ignores such keys and removes them at the next save.

## Models and one API key

The default speech model is `microsoft/mai-transcribe-2.5`; the rewrite model is
`openai/gpt-oss-120b`. Change `openrouter_stt.model` and `smoothing.model`
to pin other compatible OpenRouter models. `openrouter_stt.fallback_model` selects
the fallback model. The default is `cohere/transcribe-2`, which comes from another vendor than
MAI, so one vendor outage does not stop dictation. Use `null` to disable the fallback.
The two model IDs must differ. A custom primary without a fallback keeps no fallback. Transcription uses the dedicated
`/audio/transcriptions` endpoint, not the chat endpoint. A chat/audio-capable model
is not necessarily compatible with this transcription API.

Keep the API key in `smoothing.api_key`, which supplies **both** stages for compatibility
with existing installations. `OPENROUTER_API_KEY` is only a fallback when no key is saved; its value is not
written into configuration. Keys beginning with `YOUR_` are treated as placeholders.

To change the key, open **Settings → OpenRouter API key**. Paste the new key and click
**Check and save**. Apollo checks the key with OpenRouter and does not save a rejected key.
When OpenRouter is not reachable, Apollo saves the key and marks it as not checked.
When OpenRouter rejects the key during a dictation (HTTP 401), Apollo opens this page.

Model selection checked **2026-11-12**:

- [MAI-Transcribe 2.5](https://openrouter.ai/microsoft/mai-transcribe-2.5) is the default speech
  model (checked 2026-12-11). It is the successor to MAI-Transcribe 2.
- [Cohere Transcribe 2](https://openrouter.ai/cohere/transcribe-2) is the default fallback
  (checked 2026-12-11). It has no Zero Data Retention endpoint.
- [GPT-OSS 120B](https://openrouter.ai/openai/gpt-oss-120b) is the default rewrite model. On
  2026-12-11 the median F9 cleanup of about 1000 characters took 0.5 s, against 2.9 s with
  GPT-6 Luna. It can drop small words and German commas, and it costs more than Luna.
- [GPT-6 Luna](https://openrouter.ai/openai/gpt-6-luna) remains a compatible alternative.
- [Gemini 3.5 Flash Lite](https://openrouter.ai/google/gemini-3.5-flash-lite) remains a
  compatible alternative with low initial latency. It kept abandoned self-corrections in
  the test set, so it is no longer the default.
- [Qwen3 ASR Flash](https://openrouter.ai/qwen/qwen3-asr-flash-2026-02-10) is another
  compatible multilingual model.

These defaults come from 10 German and English cleanup cases and 18 real audio clips on
2026-11-12, not from a voice-specific accuracy study. Your microphone, vocabulary and
network can change the ranking. Check current provider availability and pricing before
changing models.

`openrouter_stt.language: ""` enables automatic detection, suitable for German/English
mixing. Set `"de"` or `"en"` to force a single language. `auto`/`multi` normalize to empty.
Do not force German when you want entire English passages transcribed as English.

F9 and F10 use fixed rewrite settings: temperature 0, at most 4096 output tokens, a 20-second
timeout and Zero Data Retention endpoints only.

With `openai/gpt-oss-120b`, Apollo sends each F9 cleanup also to
`deepseek/deepseek-v4.1-flash-1017` at the same time and uses the first good answer. You pay
both requests. F10 goes to DeepSeek only, because GPT-OSS answered a short dictation in place of
writing a prompt. Both use throughput-first routing. GPT-OSS uses low reasoning, DeepSeek uses no
reasoning and temperature 0.1. Any other rewrite model runs alone, with minimal reasoning and
latency-first routing.
Reasoning is not included in pasted output. An incomplete response falls back to the raw text.

F9 is a corrector, not an editor. It always removes filler sounds and hesitations ("um", "ähm",
"mhh"), also when they repeat or sit mid-sentence, and filler words that carry no meaning. It
removes stutters, doubled words, false starts and self-corrections (only the corrected version
stays). It fixes punctuation, capitalization, sentence/paragraph breaks and the grammar that a
disfluency broke. Nothing else changes: it must not add, drop or reorder content,
replace a word with a synonym or a "better" one, summarize, shorten, explain or infer what you
meant, and it keeps awkward but understandable wording and unclear passages as spoken.
A colloquial or regional form stays as spoken ("ich sitz" does not become "ich sitze"), and so
does a word that carries meaning ("also" as "therefore", "halt" as "simply").
Every point, condition, deliberate emphasis ("wichtig, wichtig, wichtig"), your tone and the
original order stay. Temperature 0 makes a repeat of the same transcript return the same result.
This is a model instruction, not a deterministic guarantee of identical wording. The raw
transcript remains saved alongside the cleaned version in `recovery/` for comparison.
F8 dictation does not send a cleanup request at all; it pastes the transcript as transcribed.

## Zero Data Retention

Apollo sends `provider.zdr: true` on every speech and rewrite request except requests to
`cohere/transcribe-2`. OpenRouter then routes only to endpoints with a Zero Data Retention
policy: the provider may not keep the audio or the text and may not train on it. The request
flag combines with, and never weakens, ZDR in your OpenRouter privacy settings.

Cohere has no ZDR endpoint. When the fallback runs, Cohere can keep that audio and its
transcript. To prevent this, select another `openrouter_stt.fallback_model`, such as
`nvidia/nemotron-3.5-transcribe`. If you require ZDR in your OpenRouter privacy settings,
the Cohere fallback fails with HTTP 404.

MAI-Transcribe 2.5 and GPT-OSS 120B have ZDR endpoints.

ZDR limits the model choice. These models have no ZDR endpoint and fail with HTTP 404 while
ZDR is enforced: `google/gemini-3.5-transcribe`, `openai/gpt-transcribe`, `x-ai/grok-stt-1.0`,
`openai/gpt-4o-transcribe`, `openai/gpt-4o-mini-transcribe`, `openai/whisper-1`,
`qwen/qwen3.8-flash` and `qwen/qwen3.7-flash`. `google/gemini-3.5-flash-lite` has Safety
Retention endpoints only: Google does not train on them, but may keep flagged prompts for up
to 90 days. Select **ZDR only** in your [OpenRouter privacy settings](https://openrouter.ai/settings/privacy)
to exclude those as well; the defaults above do not need them.

The current endpoint list is available at
[https://openrouter.ai/api/v1/endpoints/zdr](https://openrouter.ai/api/v1/endpoints/zdr).

## Fallback and circuit breaker

The speech timeout grows with the audio: 15 seconds plus half the audio length, at most 300 seconds.
The rewrite timeout is 20 seconds. The connection timeout is 5 seconds.

Apollo sends the recording to the primary model first. It switches to the fallback only after a
failure or timeout, with the same audio and language. A normal recording makes one speech request
and pays for one transcription. If both models fail, Apollo shows the primary's error.
`HEDGE_SECONDS` and `HEDGE_PER_AUDIO_SECOND` in `apollo_api.py` can start a parallel hedge; the
defaults are `None` and `0.0`. A parallel hedge uploads the same audio twice and can slow long
recordings on a limited uplink. Without a fallback model, a 429 retries the same model and
respects `Retry-After`. Apollo makes at most three requests in a row, within 30 seconds of the first.
Recordings longer than five minutes are split at a quiet point and stitched; each part is sent as
multipart audio.
Apollo does not wait for the stop: every 12 seconds of a longer recording travel to the API while
the user is still speaking, so only the last part is on the wire at the stop. The parts are
stitched in order and cleaned as one text. A speech request costs about 530 ms plus 15 ms per
second of audio, measured on the multipart era in this log; the length term is the uplink, so this
takes the recording length out of the wait after the key. A part that fails
drops all of them and the whole recording is sent once, exactly as before; that case pays the
audio twice. `LIVE_CHUNK_SECONDS`, `LIVE_POLL_SECONDS` and `LIVE_JOIN_SECONDS` in `apollo.py`
set the part length, the look-up interval and the wait for a part that is still uploading.

After a primary failure, the circuit breaker opens for 5 minutes. New recordings list the fallback
first. Authentication, credit and other HTTP errors do not switch models, with one exception: when the
fallback goes first and fails, the primary always gets its try, and the breaker closes. A reply with
a success status but no valid JSON body counts as an incomplete response.
Rewrite requests are not retried. Saved audio stays available for an explicit recovery.
Apollo logs the fallback switch and shows no balloon. Public model discovery sends no API key or audio.

A 429 can originate at OpenRouter or at an upstream provider, including a provider
capacity limit. Error messages use structured source hints when available and keep the
source uncertain otherwise. They never copy raw provider messages, transcript text or
credentials into the log. Credit/spending limits (402) have separate messages.

API references: [transcription](https://openrouter.ai/docs/guides/overview/multimodal/stt),
[limits](https://openrouter.ai/docs/api_reference/limits),
[errors and Retry-After](https://openrouter.ai/docs/api_reference/errors-and-debugging),
[provider routing](https://openrouter.ai/docs/guides/routing/provider-selection),
[Zero Data Retention](https://openrouter.ai/docs/guides/features/zdr),
[reasoning](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens).

## Keys, recording and insertion

| Setting | Meaning |
| --- | --- |
| `hotkeys.dictate/polish/prompt` | Three distinct single keys, default F8/F9/F10. |
| `hotkey_mode` | `toggle` taps to start/stop; `hold` records while held. |
| `audio.device` | `null` uses the system microphone, otherwise a sounddevice name/index. |
| `insertion.restore_clipboard` | Restore previous text only while Apollo still owns the clipboard. Default true. |
| `hotkeys_in_fullscreen` | `true` (default): the keys also work in full-screen apps and games. `false`: a full-screen app keeps the keys; a running recording still stops. |
| `beep` | Enable start, stop, ready and error tones. |
| `auto_update` | `true` (default): the exe installs new GitHub releases and restarts after 2 quiet minutes. |

Select **Update now** in General settings to check GitHub and install the latest release immediately.
This also works when automatic updates are off. Apollo waits for recording and processing to finish before it restarts.
An automatic restart also waits while an automatic retry is pending or an Apollo window, such as Settings, is open.
Failed automatic checks retry after one minute. Settings show failures; Debug shows the error type and HTTP status.

Fixed limits: Apollo records 16,000 Hz mono audio. A recording under 0.3 seconds is not sent, but its
audio stays in recovery. A recording stops and processes after 30 minutes (1,800 seconds).
This is about 57.6 MB of uncompressed audio. Apollo compresses each upload losslessly to FLAC in memory
using the built-in Windows Media Foundation codec (falling back to WAV if unavailable), sends parts of at most five minutes,
and sends the first of the 12-second live parts after 12 seconds of speech. Local files in `recovery/` stay WAV.
Provider size and processing limits still apply; failed requests keep the audio for Recovery.
At most 3 jobs
(the active recording plus processing jobs) run at once. A full queue rejects a new start with an error tone.
Apollo restores the clipboard 1.5 seconds after a paste. At login, Apollo waits 3 seconds for the
audio device and keyboard hooks.

Each recording runs in its own job, so a second recording does not wait for the first.
Pastes happen one at a time, in the order the results arrive. Apollo pastes the text first and saves
the files after. Quit cancels pending work and prevents late result insertion. Quit waits up to
10 seconds for the last audio to reach the disk.
Captured audio stays in the recovery folder, including cancelled work. At the next start, a recording that a
crash or a forced stop left unfinished is marked as interrupted and gets a full recovery window from that start.

## Saved recordings and recovery

`recovery/` lives beside `apollo.py` for source installations or beside `apollo.exe`
for executable installations. The folder must be writable. A separate save thread
checkpoints captured audio about every 0.5 seconds with disk flushes (`fsync`); on stop,
a background saver joins any in-flight checkpoint and flushes the remaining audio while
transcription starts immediately. Microphone stop/close failures
preserve samples already captured. A checkpoint failure stops recording and reports an
error rather than silently continuing without disk protection.

Each recording uses one shared filename stem:

| File | Contents |
| --- | --- |
| `.wav` | Captured audio, including completed checkpoints from interrupted recordings. |
| `.transcript.txt` | Original recognized text, saved before optional rewriting. |
| `.txt` | Final text, including the raw-text fallback when rewriting fails. |
| `.json` | Recording time, format, state, mode and original prompt context; no copied API credentials. |

### Automatic retry

When a transcription fails because of the network, a rate limit (HTTP 429), a server error
(HTTP 5xx) or an incomplete response, Apollo sends the saved audio again by itself.
The attempts start after 5, 15, 30, 60 and 120 seconds, then every 120 seconds.
Apollo stops after 30 minutes. The audio then stays in Recovery for a manual retry.
A rejected key (HTTP 401), missing credit (HTTP 402) and other request errors are not retried.
Only the first failure plays the error tone.

A retry that finishes within 60 seconds of the recording inserts the text like a normal dictation.
A later result only goes to the clipboard, so it never lands in a field you opened afterwards.
A recording that waits for a retry is not removed from the cache.
Quit, an explicit recovery or a delete stops the pending retry. Startup never resends recordings.

### Manual recovery

Use the floating logo's **Recovery** window to select a saved recording. Existing
final text, or its raw transcript if no final text exists, is copied without a network
request. Otherwise, recovery sends the saved audio using **current** API/model settings
and the original recording mode and prompt context. This can incur normal API charges.
Recovery only puts the result on the clipboard for Ctrl+V; it never pastes automatically
into whichever app happens to be focused. Startup never resends recordings.
The floating logo's **Recovery** window also previews text, copies it and deletes
individual entries. New recordings include the actual hotkey used; older entries
without this information are labelled unknown rather than guessing a default key.
Safe failure causes (for example transcription HTTP 429 and its reported limit source)
remain with each cache entry across restarts. Successful recovery clears that cause.
The embedded Live Debug shows microphone/capture state, current configured key,
duration, missing audio, backup problems and the current run's API/retry/fallback logs.
Its last 300 diagnostics live in memory only; closing the panel does not discard them.
Provider bodies, dictated text and API keys are excluded from diagnostic messages.

`recovery_cache.minutes` defaults to 15 (5 to 60). The cache also keeps at most 10 recordings and 64 MB.
Completed recordings are removed when expired or above the count/size limit; active
capture and queued/processing jobs are protected, so limits can be exceeded temporarily.
Age is measured from the last state update. Cleanup runs at startup, on recording start,
after processing and every 15 seconds while running. Old recordings from previous
versions follow the same policy. Orphan/corrupt UUID files and abandoned temporary
files expire by modification time. Unrelated files and symbolic links are untouched.
The cache is not an archive; copy important text elsewhere before it expires.
At 16 kHz mono, five minutes uses about 9.6 MB. Cache contents remain private,
unencrypted local files, even though the interface no longer requires opening them.

## Floating controls and models

Click the logo to expand Recovery, Settings and Models; the X collapses these controls.
Drag the logo to a monitor's right edge to hide it; choose **Show apollo s2t** in the tray
to restore it. Visibility and position persist in `overlay`. Windows notification
balloons are disabled. The waveform uses microphone RMS levels; processing has its
own activity ring. The speech bubble replaces the logo during recording. Only the
floating control stays above other apps; settings/setup participate in normal window
stacking. Apollo avoids pasting a completed dictation into its own dialogs.

The Models popup loads the public OpenRouter catalog without credentials or audio.
Speech choices require `architecture.output_modalities: ["transcription"]`;
audio-capable chat models alone do not qualify. Cleanup choices require text input
and text output. Apollo ranks the models, best first, from a built-in benchmark table.
Each row shows a tier badge, USD prices and a short reason. A model that is not in the table
appears only under "Show all". Click a selector to expand a search and a one-line list.
Text prices come from OpenRouter's Models API. Audio prices come from the public model pages,
because the API omits the billing unit. A missing price shows a note instead of a number.
Click a row to select; Escape closes just the list. Changed choices must exist in the compatible
catalog; if loading fails, existing choices are retained.

Apollo also counts your own results. It writes the success and failure count and the last 50
latencies of each speech model to `model_stats.json` beside `config.json`. The file holds no
transcripts or audio. After 5 attempts the picker shows your success rate and median time for the model.
Delete the file to reset the numbers. Model and profile changes apply to the next recording.

This is recovery protection, not a guarantee against every failure: an unavailable
microphone cannot supply audio, a full/broken disk cannot save it, and abrupt process
or power loss can lose the last unflushed samples. The half-second interval is a target,
not a hard bound during slow disk writes or system stalls. Keep enough free disk space.

## Remote Desktop

Windows calls the most recent low-level keyboard hook first. A Remote Desktop client
(`mstsc.exe`, `msrdc.exe`) or Citrix (`wfica32.exe`) installs its own hook when it gets the
focus and sends every key to the remote computer. While such a window is in front, Apollo
installs its hook again every second, so F8, F9 and F10 reach Apollo first. All other keys
still go to the remote computer.

Apollo cannot see the focused control inside the remote session. In a Remote Desktop window
it always pastes with Ctrl+V and leaves the text on the clipboard, because Remote Desktop
reads the clipboard late. Apollo runs on your own computer, so clipboard redirection must be on.

## Clipboard

Before it pastes, Apollo asks Windows UI Automation which control has the focus.

- A text field: Apollo pastes. The old clipboard text is restored only if it has not changed in the meantime.
  Two pastes in quick succession restore the text from before the first one.
- If another app copies something while Apollo pastes, Apollo skips the paste, keeps that app's clipboard content,
  plays the error tone and keeps your text in Recovery.
- No window, the desktop, an Apollo window or another control: Apollo only copies the text and plays the ready beep. Press Ctrl+V where you want the text.
- Unknown (for example a web page document): Apollo pastes, keeps the text on the clipboard and plays the ready beep.

The ready beep (two short high tones) always means: the text is on the clipboard.
Other clipboard formats, such as images or rich formatting, are not preserved by the text-only clipboard library.

## F10 profiles

A profile tells the F10 model about your project: stack, folders and rules.
Edit profiles in Settings > Prompt profile:

1. Select a profile. The text field shows its file.
2. Change the text and click Save.
3. To add a profile, type a name next to Create and click Create.

Each profile is a file `prompts/<name>.md`. `prompt_profiles.active` holds the active name.
Text between `<!--` and `-->` is a note for you; Apollo never sends it to the model.
The bundled `default` profile has only a note, so F10 sends no project context.
Profile contents are read at recording start, so edits affect the next recording.

`prompt_profiles.output_language: "english"` produces an English prompt. `"match"`
keeps the dictated language; any other language name forces that language. This affects
F10 only. F9 keeps the original language. Code identifiers remain unchanged.
F10 always adds a short guidance line for coding requests.

In an executable build, profiles live next to `apollo.exe` in `prompts/`.
Once that directory exists it takes precedence over bundled profiles.
The first save in Settings creates the directory and copies the bundled profiles into it.

## Upgrading older configurations

The schema is version 2. When a file has removed keys or a changed value, Apollo validates the whole
configuration, saves `config.json.bak` without overwriting an existing backup, and atomically
writes the cleaned file. Invalid JSON is never overwritten automatically. Keep both files private.

Apollo drops keys that it no longer uses, for example `stt_engine`, `insertion.mode`,
`smoothing.temperature`, `max_record_seconds` or `autostart_delay_seconds`. The built-in values
apply instead. Your models, keys, hotkeys and profiles survive. A fallback of
`microsoft/mai-transcribe-1.5` with the current primary changes to `cohere/transcribe-2`. A saved
`microsoft/mai-transcribe-2` primary with a Nemotron 3.5 or MAI 1.5 fallback changes to the
current defaults.

A saved `openai/gpt-6-luna` rewrite model changes to `openai/gpt-oss-120b`.
Apollo makes these model changes one time. The `model_defaults` key records this. A pair
that you select afterwards stays.

## Personal vocabulary

Settings → Personal vocabulary stores up to 100 explicit phrases in
`openrouter_stt.vocabulary`, one phrase per line (1–100 characters each).
Use the exact spelling, such as `PANDU`. This small list needs no database,
background service or automatic learning. It is empty by default.

For MAI-Transcribe 2.5 and 2, Apollo sends the list with the audio through the documented
OpenRouter option `provider.options.azure.phraseList.phrases`. This biases speech
recognition; it does not guarantee the spelling, train a personal model or replace
words after transcription. Other models, including the fallback, currently
receive no vocabulary options because their exact integration has not been verified.
See [OpenRouter's MAI-Transcribe 2.5 page](https://openrouter.ai/microsoft/mai-transcribe-2.5).

## Terminal onboarding

First launch without a key and `--setup` open a real terminal. Its normal colors
remain unchanged. Choose English, German or Simplified Chinese, enter the key
without echo, then keep the defaults or customize keys, language and compatible
models. Model discovery and key validation make read-only requests; they send no
audio or text to a model. `/cancel` or Ctrl+C exits without saving. Invalid key or
key choices remain editable. Saving preserves existing profiles and settings.
The normal floating app runs without a terminal.
