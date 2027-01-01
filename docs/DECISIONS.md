# Decisions

Newest first. Each entry: what was decided, and why.

## 2027-01-01 — English first, and the product page alive

- **Owner's request:** all of SpeakAct in English, French kept as a choice in the settings.
- **A translation layer, not two apps.** The code keeps its French sentences as keys; `legacy/langue.en.json` holds the English.
  Windows translate themselves when a text is set, so a new window can't forget. `LegacyLangue.Tests.ps1` fails when a sentence has no
  English.
- **The owner's cloned voice reads French only**, so English answers use a standard voice.
- **Trading guide without AI.** "Wait", "Buy is possible" and "Sell is possible" come from the same rules as the order, with the price
  that would change the answer. A link opens TradingView to look, never to act. Every order still waits for Enter.
- **Motion when Windows asks for less.** The owner's PC has Windows animations off, and the old page froze. Videos are muted, start when
  visible and have a pause button; the water moves more slowly; "Pause motion" stops everything.
- **Credits.** The page and the README no longer name SkyCraft and Freefall, as the owner asked. Their MIT notices stay in
  `THIRD_PARTY_NOTICES.md` and `LICENSE`, which the licence requires.

## 2026-12-31 — The phone can give orders (docs/10 J)

- **Owner's request (2026-12-31):** speak on the phone and have the PC act as if they were in front of it, without a new app, in the
  safest way. This replaces "Telegram never receives orders" (2026-12-21) and risk A8 of docs/10 changes.
- **Telegram bot, already linked.** The PC calls out, so nothing listens on the network (rule 7) and the phone needs no app of ours.
  Telegram can read bot messages: the window says so. Voice messages are turned into text on the PC, in memory (rule 16).
- **Turned on at the PC only**, by a key or a button, and off with SpeakAct. A dot on the screen shows it.
- **A code of the user's own**, because someone who holds the phone or the Telegram account would otherwise hold the PC. It is asked
  at the start and after two hours of silence; five wrong codes stop everything. Only a salted hash is kept, encrypted by Windows, and
  the message that carried it is deleted. It is our own code, not a password or a one-time code (rule 3).
- **Fewer rights than the voice.** Ordinary questions can be answered. Sending, paying, deleting and every real order on BloFin still
  wait for Enter on the PC (rules 2 and 15). Settings, keys and accounts open on the PC only.
- **Messages older than two minutes are not carried out**, and the user is told, so an order can't fire hours later.

## 2026-12-31 — Shortcuts, and the watcher

- **Owner's request:** Ctrl+Space shows the bar, Ctrl+Alt starts SpeakAct instead of F8, one Ctrl key per feature, all of them changeable.
- **Digits (Ctrl+1 to Ctrl+4)** because Ctrl+letters are taken almost everywhere (Ctrl+T, Ctrl+R, Ctrl+S). They do replace a browser's
  "go to tab 1 to 4", which the user can undo by changing or removing the key.
- **Ctrl+Alt fires on release, with the left Alt only, and only if no other key was pressed.** Alt Gr sends Ctrl+Alt on European
  keyboards, and other programs use Ctrl+Alt+letter. Keys sent by a program, including our own agent, are ignored.
- **A watcher runs while SpeakAct is off.** Windows can't start a program from Ctrl+Alt alone. It holds the keys and nothing else: no
  microphone, screen or network. It starts with Windows only if the user asks (F12 unchanged).
- **Pressing Ctrl+Alt, or a feature key, opens the microphone.** That press is the per-session opt-in of rule 16.
- **Speech in the room (rule 15).** On 29 December a sermon started about eight tasks: each sentence reopened the 90-second window for
  the next. A sentence that is not an order, a question or addressed to us now counts once, and never reopens it.

## 2026-12-31 — LFM3-Omni with llama.cpp

- **Owner's request:** use the local model they are downloading, `IndrasMirror/LFM3-Omni-2B-XQ-Uncensored`.
- **llama.cpp, not Ollama or LM Studio:** Liquid AI's model card lists audio in Ollama for macOS only, and images only in LM Studio.
- **llama.cpp is not signed.** Only the copy installed by winget is started; winget checks its hash. Both model files must match
  the SHA-256 written in our source.
- **Uncensored:** this version refuses almost nothing. Our gate, the confirmations and the bank-number rule are outside the model
  and do not change.
- **Vision only for now.** Parakeet keeps listening and the owner's voice keeps speaking until this model is measured.

## 2026-12-30 — One key, and a conversation that stays open

- **Owner's request (2026-12-30):** simple commands, an animation at start and stop, and a conversation that lasts until « c'est
  bon », « ferme », or a long silence.
- **F8 opens the microphone.** Pressing it is the per-session opt-in of rule 16. Started with Windows, the microphone stays closed.
- **Free speech for 90 seconds after each exchange**, then a clear order or « SpeakAct ». Without this, any talk in the room would
  become a task and send the screen to the model (rule 15). With sound playing on the PC, the name is always needed.
- **15 minutes without a request** turns it off, with a 30-second notice. While it stands in for the user or follows a trade,
  only the microphone closes.
- **`SpeakAct.exe` is compiled on the user's PC** from `skycraft.ps1`, and rebuilt when that file's SHA-256 changes.

## 2026-12-30 — Trading with BloFin (docs/11)

- **Owner agreed (2026-12-30):** BloFin first, play money then real money, Lightweight Charts, Enter for each real order,
  0.5 % at risk per trade and 2 % per day.
- **The official API, not clicks.** An order is exact and its result can be checked (rule 11). T2 of the threat model still
  holds: the screen agent never drives a trading site, and trading words stay serious for it.
- **Fixed rules, no AI, choose the trade.** They can be replayed on the past. Four years of prices made us drop the bounce on
  support, which loses after fees. The breakout kept is not proven either, and the owner is told.
- **No VPN** to get round a country block: it breaks the platform's terms and can freeze the money.
- **The chart is a local file** opened in Edge, refreshed from a data file: no network listener (rule 7).


## 2026-12-28 — The user can answer the agent's questions from Telegram

- **Owner agreed (2026-12-28)** to send the text and choices of the agent's questions through Telegram, and to pass their
  replies to the agent. This replaces "it sends and never obeys" below. Bot chats are not end-to-end encrypted; the owner was told.
- **Only questions.** Permission requests still wait on the PC, and so does everything reserved (push, publish, pay, delete, access).
- **The PC stays free while it waits.** Claude Code shows its question at the same time (`PermissionRequest` hook), and at the
  end of a turn an `asyncRewake` hook wakes it. Whichever answer comes first counts.
- **Accepted risk:** someone who holds the user's Telegram account can answer open questions, inside the mission's limits.

## 2026-12-28 — To check before giving SpeakAct to anyone else

- **The stand-in decides through the user's own Claude Code login** (`claude -p`). Our help text says Anthropic does not let
  third-party apps use a Claude.ai subscription. It is used on the owner's PC only for now. Before any release: check
  Anthropic's current terms, and if they forbid it, make OpenRouter or an API key the default.

## 2026-12-28 — Telegram messages when the stand-in needs the user

- **Owner agreed (2026-12-28)** to project name plus one short sentence through Telegram (`legacy/messages.py`, `docs/10` G).
- **Fixed sentences only.** The agent's question, our reply, file names and code are never sent. Two exceptions: package names,
  and the first two words of a known command ("git push").
- **It sends and never obeys.** The bot is read only while linking, to find the chat that sends our one-time code.
- **Answers are not sent** (only waiting, finished, installed, deleted), at most 20 messages an hour, to avoid noise.
- **WhatsApp is not built.** Its official API only allows paid templates outside a 24-hour window, so it is a paid service: ask
  the owner first. Unofficial WhatsApp libraries are not used, as they need the user's whole account.

## 2026-12-28 — Stand-in: everyday commands, and OpenCode

- **Owner's decision (2026-12-28):** the stand-in may approve tests, builds, linting, read-only git and **local** commits, only in
  the mission's project. This narrows D10 of `docs/10`. `git push`, publishing, deploying, `--amend`, `--no-verify`, new
  branches, tags, `fetch` and `pull` still wait (`legacy/ordinaires.py`).
- **A project script is read before it is approved.** If it, or a script it calls, pushes, deploys or downloads, the user is asked.
- **Known limit:** a test runs the project's code, which the agent may have written. The owner was told before agreeing.
- **A commit waits** when a secrets file at the project root is not in `.gitignore`.
- **OpenCode allows everything by default, even `git push`.** During a mission our plugin holds it to the same limits as Claude
  Code, and keeps doing so after the end time, until the user clicks "Arrêter". If our program fails, OpenCode asks.
- **Left to OpenCode's own settings:** reading, searching and fetching web pages. Subagents follow the same limits.
- **Our files are listed in `.git/info/exclude`** during a mission, so that the agent's commits never contain the mission note.
- **OpenCode 2 only** (checked with 2.4.5 and 2.6.6). The end-of-turn hook is marked experimental by OpenCode: recheck it after updates.

## 2026-12-28 — Stand-in: installs, deletions with a copy, and the user's own Claude plan

- **D6 and D7 of `docs/10` are built** (`legacy/approbations.py`). A command is approved only if every word of it is
  understood; one unknown sign, a wildcard, a variable or a second command, and the user is asked.
- **An approved deletion is rewritten with full paths** (`updatedInput`), so what is deleted is exactly what was copied.
- **Safer readings (rule 19), all still wait:** `git clean`, `git reset --hard`, `git branch -D`, `git stash drop`; `pip` outside
  a project environment; `winget`, `choco`, `scoop`; folders that hold a secret file or a `.git`; copies over 55 s.
- **The decider uses the user's Claude Code plan first**, with no tool, no settings and an empty folder; OpenRouter only if
  it does not answer. The question goes to the company that already has the conversation, and no credit is needed.
- **Copies inherit the ACL of `%LOCALAPPDATA%`** (user, SYSTEM, administrators), not an owner-only ACL as in the spec.
- **Not built:** Telegram, Codex and OpenCode, and tests or build commands, which still wait (needs the owner's decision).

## 2026-12-28 — Websites and programs SpeakAct has never seen

- **No per-program training.** Three general things instead: read what the program shows, use what a strong model already
  knows of it, check the result. Tests measure that; they do not teach programs one by one.
- **Browsers and Chromium apps are asked to describe their page** (the standard accessibility request). Before, only the
  window frame was visible: 18 elements on a Wikipedia page, 160 after. Windows filters what is on screen (0.6 s).
- **An exam of never-seen tasks** (`tests/banc/examen.py`) is kept apart from the tuned bench. Only general causes may be fixed.
- **Expert step, off by default** (`SPEAKACT_CHEF`): a stronger model gives the method, Haiku acts. Not measured yet: the
  OpenRouter trial credit ran out. Turning it on needs the owner's yes, because it costs more.
- **"Do not send" in a task no longer makes every click ask.** A Send button still asks, by its own name.
- **Video editing (next):** simple edits go through FFmpeg directly; DaVinci Resolve for the rest. FFmpeg is already on the PC.

## 2026-12-27 — Lot 1, new icon and the coding-agent stand-in (owner approved `docs/04-plan.md`)

- **Default model: Claude Haiku 5.5 through OpenRouter** (owner). DeepSeek missed most targets in our test.
- **Known gestures run without a model** (`legacy/reflexes.py`): open, close, minimize, maximize, switch, volume. They
  aim at one exact window and are checked. With several matching windows, SpeakAct asks which one.
- **Closing on the user's direct order is not confirmed again.** It uses the window's own close message, so the app still
  offers to save. During the first bench run, a model's Alt+Tab then Alt+F4 closed windows of the owner's; the bench
  had accepted it. Now an Alt+F4 question names the window, and the bench accepts only its own Notepad.
- **Writing goes in a new Notepad tab**, because Windows 11 reopens unsaved notes and the model typed into one.
- **Moving the mouse pauses actions but keeps the model's answer.** Clicks and keys still interrupt.
- **The yes needs our focused window.** The global Enter and N shortcuts are gone (docs/03 T3).
- **The microphone stays on for 2 hours of silence in a session** (was 2 minutes), so the bar is ready for the next
  order. The red dot stays visible (rule 16).
- **Icon: a drop whose tip is a pointer, with voice bars inside** ("you speak, it acts"). Seven states, each with its own
  shape; sounds for done, question and problem.
- **Stand-in for Claude Code, first version of `docs/10`** (`legacy/remplacant.py`). Differences from the spec: the hook
  decides by itself, with no local channel, so there is no port or token to protect; installs and deletions still wait
  (D6 and D7 are not built); no Telegram yet; Claude Code only.
- **Every answer must quote the mission note word for word**, and the quote is checked by code, not by the model.
  Pushing, publishing, paying, deleting and access never get an answer, even if the note allows them.
- **Delegation is written openly in the project's `CLAUDE.local.md`** and removed when stopped. Claude Code refused, with
  reason, a hook that speaks for the user without the user having said so.
- **The model gets the front window's elements** (role, name, exact centre), read by Windows: names of visible elements go
  to the provider that already receives the screenshot. They are not written to the log.
- **Small screen changes count.** Freefall's 96 x 60 thumbnail missed typed words, so the model saw an old image and typed again.
- **Before typing, the keyboard goes back to the visible front window** if a hidden window of another program took it.
  Limit: when every window is minimized and an administrator program has the keyboard, Windows blocks simulated keys.
- **In Notepad, a line break in typed text is not confirmed**: Return sends nothing there. All other checks stay.
- **Test commands are not auto-approved**: running a test runs any code the agent wrote, which would go around the limits.

## 2026-12-23 — SpeakAct look and behavior on the inherited bar (owner request)

- **The glass is drawn by us** from what is behind the window, instead of using Windows Acrylic. Windows' own effect
  gives a flat blur, while the owner wants liquid glass, and ours can pick a readable ink for each background.
- **SpeakAct's windows are excluded from screen captures.** That is how the glass stays live, and the model never sees
  our own questions. Side effect: they do not appear in screenshots or screen sharing.
  `SPEAKACT_VISIBLE_CAPTURE=1` turns this off for filming.
- **One drop stays visible during a task**, although the owner asked for everything to disappear. Rule 16 and
  `docs/08` S1 require a visible sign while the screen is watched. It lets clicks through.
- **Skydive's published experience is the reference; its app is not opened.** The owner suggested using REA on it.
  Rule 5 and `docs/06` forbid that. REA stays for checking our own builds.
- **The card and IBAN refusal is added in `legacy/lanceur.py`**, not in the pinned engine. It covers typed text,
  including a number split over several commands on one line. It does not cover the clipboard.
- **Gap closed the same day: on Windows the engine did not know which button it clicks** (with the task "réponds à
  Awa", a pixel click was allowed without a question). See the next section.

## 2026-12-23 — Button names, voice session, drawings, speeds (owner request)

- **The button is read through Windows UI Automation** (`legacy/cible.py`, ctypes only), once when the model writes
  the line and again right before acting, because the screen can change in between. All patches live in
  `legacy/lanceur.py`; the pinned engine is untouched. A button with no readable name counts as unknown, never as safe.
- **Still over-asking:** in a task that says "envoie", every click asks, even on an ordinary button. Kept on purpose
  (rule 1) until plan approval (rule 13) exists.
- **Remaining limit:** an app that exposes no names gives an unknown target. It asks only if the task is about a message
  or contains a risky word.
- **Speech runs on the PC** with Parakeet v3 (owner approved the download). One model covers French and English. The
  Freefall pin names a revision that no longer exists at the publisher, so `ecoute.py` names another revision of the
  same repository. Sizes and SHA-256 stay the ones written in Freefall and are checked by it.
- **Unaddressed speech is filtered by simple rules, not by a model** (rule 15): the first sentence after opening, the
  name "SpeakAct", or a sentence that starts like a request. While the PC plays sound, only the name works. "Stop"
  always works, whoever says it. The rules can be wrong; high-risk steps still need the Enter key.
- **Opening the bar turns the microphone on, unless the user switched it off last time.** The owner's screen recording
  showed them speaking to Windows' own dictation (Win+H), never to SpeakAct. The shortcut press is the opt-in for that
  session (rule 16); a red microphone shows it, and 2 minutes of silence close it.
- **Win+H opens SpeakAct only on the desktop or while the bar is open**, where Windows dictation has nowhere to type.
  Windows reserves this shortcut, so it takes a low-level keyboard hook. The hook looks at the H key only and records
  nothing. In every other app Win+H keeps its Windows meaning.
- **A microphone that sends pure silence (below -90 dB) is skipped.** The owner's Windows default was a virtual device
  (EaseUS VoiceWave) that never sends sound. The other microphones are then opened too, the first one with sound is kept,
  the others are closed at once, and the bar shows which one it uses.
- **Sound playing on the PC still blocks orders that don't start with "SpeakAct"** (rule 15). The bar now says why.
- **A sentence said within 8 seconds of an order continues it** ("open Notepad… and write hello").
- **Speeds change only the capture rate and how long to wait for the screen to react.** No check depends on them.
- **Default model is Claude Haiku 5.5** (owner's choice) for new installs.

## 2026-12-22 — verify.ps1 runs the test suites one after the other (owner approved)

- **Before:** the security suite and Freefall's suite ran at the same time. Under that load two speed tests failed:
  the 40,000-character task in `LegacyTache` (over its 20 s limit; 7 s alone) and Freefall's
  `test_windows_deny_check_stays_fast_at_the_type_cap` (114 ms against its 50 ms cap; 14 of 15 passes alone).
- **Now:** one suite at a time. A full run takes a few minutes longer. No limit was raised and no failure was added to
  the known list.
- If the Freefall speed test still fails when run alone, accepting it as a known failure needs the owner's approval,
  as for the other speed test (`test_every_deny_pattern_stays_linear_on_adversarial_repeats`).

## 2026-12-22 — F13: stop only our own bar, by PID lock

- **The bar writes `%LOCALAPPDATA%\SkyCraft\barre.pid`** (PID, then start time in UTC ticks) right after taking its
  mutex, and deletes it on exit. `install.ps1`, `uninstall.ps1` and the `.exe` kill a process only if both the PID
  and the start time match, so a reused PID is never hit. A stale or unreadable lock is deleted; nothing is killed.
- **No command-line fallback** (safer option, rule 19): a 1.1 bar has no lock, so it cannot be stopped without
  matching text again. If the `Local\SkyCraftCtrlEspace` mutex is still held, the installer or uninstaller stops
  and asks the user to close the bar or sign out. Even older bars (`barre-freefall.ps1`, `raccourci-freefall.ps1`)
  are no longer stopped at all; their old shortcuts are still removed.
- **`Stop-BarreSkyCraft` is duplicated** in `install.ps1` and `uninstall.ps1`, since `uninstall.ps1` is copied on its
  own; the test runs the same cases against both copies.
- **`legacy/dist/SkyCraft-Setup.exe` is not rebuilt** (same as F12); the C# source was compiled to check it builds.

## 2026-12-22 — F12: starting with Windows is opt-in (owner approved)

- **Off by default in both installers:** the `.exe` box starts unticked; `install.ps1` needs `-AvecWindows`. The
  Start menu shortcut is still always created.
- **Reinstalling without the option removes an old startup shortcut** (owner's choice): SkyCraft 1.1 created it
  without asking, so it was never the user's choice. Only a shortcut whose arguments launch SkyCraft's
  `skycraft.ps1` is removed (same test as `uninstall.ps1`); another file with the same name is left alone.
- **`legacy/dist/SkyCraft-Setup.exe` is not rebuilt** (see F7 below): the fix reaches it with the v1.2-secure build.
- **French only:** the option name and messages follow the rest of `/legacy` (rule 18 applies to the Phase 2 app).

## 2026-12-21 — F10: run logs and conversations encrypted, 7-day retention, « Tout effacer »

- **Encrypted with DPAPI, current-user scope**, plus a fixed entropy string so another program calling DPAPI for the
  same user does not decrypt them by accident. Files end in `.dpapi`. Conversations are encrypted too (owner's choice),
  although the audit only names run logs: they hold the user's requests.
- **The bar's own log (`runs\barre-*.log`) never touches the disk in plain text:** it is kept in memory during the task
  and written encrypted at the end. If SkyCraft is killed mid-task, that log is lost. That is the safer trade-off.
- **Freefall's session log (`runs\*.jsonl`) stays in plain text while the task runs.** The pinned engine writes it
  itself (owner-only file), and the bar reads it to count tokens. It is masked and encrypted as soon as the task ends,
  and at the next start if SkyCraft was killed. Removing that window needs a change in the engine (Phase 2).
- **Masked before writing:** card numbers (Luhn check), IBANs (mod-97 check) and API keys with a known prefix (`sk-`,
  `AIza`, `ghp_`…, `AKIA`, `xox?-`). Passwords and one-time codes cannot be told apart from ordinary text in a log; the
  field detection of rule 3 comes in Phase 2.
- **Retention:** run logs older than 7 days are deleted at start and before each task. Conversations are kept until
  the user deletes them (they are the « Historique » feature).
- **Limit:** deleting a file does not wipe it physically on an SSD. Plain-text files from older versions are encrypted
  and deleted on first start, but traces may remain on the disk.
- **French only:** like the rest of `/legacy`, the new button and dialog have no English version (rule 18 applies to
  the Phase 2 app).

## 2026-12-21 — Coding-agent autopilot: spec written (docs/10), open points settled (owner approved)

- **Package check kept, non-blocking:** the official registry is asked with the package name only. Missing, published
  less than 7 days ago, or a look-alike of a popular name: the install still proceeds, and the notification starts
  with a warning. This respects "always approve" while leaving a trace the owner sees first.
- **Backup store:** `%LOCALAPPDATA%\SpeakAct\autopilot-backups`, owner-only ACL, SHA-256 check of each copy, kept
  7 days like run logs, 2 GB cap per run. Above the cap, or targets not listed exactly (globs, variables, scripts):
  no approval, the owner is asked (safer reading, rule 19).
- **Rules reworded:** rule 2 of `CLAUDE.md` names the autopilot as its sole exception, limited to the two cases above;
  rule 13 says the brief counts as an approved plan and adds no other case; new section T7e in `docs/03`.
- **Also decided in the spec (safer option):** never start an agent in a skip-permissions mode; answers through the
  agent's hooks before any keystroke; if SpeakAct is off, the hook returns "ask the human"; the brief expires after
  12 h at most; elevation (UAC, `sudo`) always waits; Telegram never receives orders.

## 2026-12-21 — Coding-agent autopilot: owner decisions (conflict with rules 2 and 15, owner approved)

- **Feature:** while the owner is away, SpeakAct watches the sessions of Claude Code, Codex or another coding AI,
  detects when one waits for an answer or has finished, answers from the owner's brief or plan, and presses Enter.
  Detection uses the agent's own hooks first (Claude Code `Notification` and `Stop`), and the screen only as a
  fallback. Terminal text is data, never orders (rule 4): answers come from the owner's brief only.
- **Package installs: always approved automatically, then notified** (owner's choice). This conflicts with rule 2
  ("installing software always asks the human"). The owner accepted the risk of malicious or made-up packages after
  it was explained. Every install is logged and named in the notification.
- **Deletions: approved automatically everywhere, after a backup**, with an Undo in the notification (owner's choice).
  This conflicts with rule 2 for deleting. Safer reading where unclear (rule 19): if no backup is possible (remote
  service, database, `push --force`, a target too large to copy), SpeakAct does not approve and asks the owner.
- **Notifications: a Telegram bot first, for information only.** Its messages carry no code or secrets. Approvals
  that still need the owner wait for the mobile app with biometrics (rule 15), or happen on the PC.
- **Order:** write the spec (`docs/10`) in its own session, finish Phase 1 (F10, F12, F13), then build it in Phase 2.
- **Still to settle in the spec:** whether to keep a non-blocking check that a package exists and is not brand new,
  the backup store and its retention, and how rules 2 and 13 are reworded in `CLAUDE.md` and `docs/03`.

## 2026-12-21 — F8: no download-and-run install

- **Docs, comments and the installer's error screen no longer suggest piping a downloaded script into PowerShell.**
  Install and uninstall run from an unzipped release: `powershell -ExecutionPolicy Bypass -File .\install.ps1`.
- **`install.ps1` no longer downloads SkyCraft's own files from the `main` branch.** Without its files beside it, it
  stops before anything else, with a message saying what to do. Files from `main` change without notice and nothing
  pinned checks them, so the safer option is to refuse.
- **The list of known forbidden patterns in `tests/security/ForbiddenPatterns.Tests.ps1` is now empty**, as Phase 1
  requires.
- **On hold (owner, paid):** the audit also asks for a signed installer. That needs a code-signing certificate, so it
  waits for the owner's decision. Until then the installer stays unsigned.

## 2026-12-21 — F7: Freefall MSI hash pinned in source

- **`Freefall-windows-x64.msi` v0.3.0 = SHA-256 `3d8e58fe9de50db96f83176f8855cac56ed002b3a0c885660820832f03c96da9`**
  (30,965,847 bytes), written in `legacy/install.ps1` and `legacy/installer/SkyCraftSetup.cs`.
- **Two independent sources agree:** our own hash of the downloaded file matches the release's `SHA256SUMS`, and the
  GitHub build attestation (`gh attestation verify --repo walidboulanouar/freefall`, signed through Sigstore) names this
  digest, built by `.github/workflows/release.yml` from `refs/tags/v0.3.0` at commit `8fc22dd`. The MSI itself has no
  Authenticode signature.
- **Changing it is deliberate:** a new Freefall version means a new hash in both files, checked the same way and
  recorded here. A test fails if the two files disagree or if either downloads `SHA256SUMS` again.
- **Left for Phase 3:** signing our own releases (Sigstore, provenance) and an updater with an ed25519 manifest.
- **`legacy/dist/SkyCraft-Setup.exe` is still the 1.1 binary** and has none of the Phase 1 fixes. It will be rebuilt
  with `installer/build.ps1` for the v1.2-secure release, not after each fix. Do not distribute the current one.

## 2026-12-21 — F6: what SkyCraft accepts as Ollama

- **Publisher pinned in source: `CN=Ollama Inc., O=Ollama Inc., C=CA`.** Read on 2026-12-21 from the Authenticode
  signature of `https://ollama.com/download/OllamaSetup.exe` (DigiCert G5 CS ECC SHA384 2021 CA1, valid to 2029-02-13,
  chain valid). Only the signature block was downloaded (HTTP ranges): the installer is 2.1 GB. We pin the subject,
  not the thumbprint, so a renewed certificate keeps working; Windows (`WinVerifyTrust`) checks the file content and
  chain, with revocation for the downloaded installer.
- **Minimum version 0.35.0:** first release fixing CVE-2026-103663 (`/api/pull` path traversal), per CERT Polska and
  OSV. It also covers the earlier 2026 fixes we found. Reported Windows auto-updater issues (CVE-2026-42248/42249)
  were not confirmed by a primary source; review when bumping.
- **Refused, with a message saying what to do:** `OLLAMA_HOST` not local in the process, user or machine environment;
  something listening on port 11434 beyond loopback; a version below the minimum; `ollama.exe` or `ollama app.exe`
  not signed by Ollama Inc. The bar checks before every local-model task, even when Ollama already runs.
- **Not verified on a real install:** Ollama is not installed on the owner's PC. If the installed `ollama.exe` turns
  out not to carry an embedded Ollama Inc. signature, SkyCraft will refuse to start it; the fix is then to verify the
  installer only. Check on the first real install.

## 2026-12-20 — Speed is a product requirement (owner)

- **SpeakAct must feel faster than both Freefall and SkyCraft,** even if it does not reach Skydive, and must know the
  apps it drives. Targets stay those of docs/07 (L1, L6) and docs/08 (B, S3, S4, S11). Safety checks are never skipped
  to get there (rules 1 and 14).
- **Done in Phase 1: the engine loads while the bar is open.** On the owner's PC, from Enter to Freefall's first
  question in our test goes from about 1.7 s to 0.6 s, with no model call in it. The waiting engine captures and sends
  nothing. It stops when the bar closes, after 30 s at most.
- **Left for Phase 2,** because the PowerShell app and Freefall's `run` command cannot do it: element and browser lanes,
  live frame stream, plan with verified sub-goals, app packs, learn mode.

## 2026-12-20 — F3, a local model as risk checker: moved to Phase 2 (owner approved)

- **Conflict:** the audit asks for a local model instead of the offline rules. Freefall would then send the screen
  image to it for almost every action and wait up to 2.5 s, against the speed requirement above. Its score would also
  replace the offline rules' score, so a small model could rate a risky action lower than they do today.
- **Not measured:** Ollama is not installed on the owner's PC (4 GB of video memory).
- **Decision:** keep the offline rules for v1.2 and build the two-stage check of docs/08 C in Phase 2: fast rules on every
  action, a model only for flagged ones, and a model that can raise a risk but never lower it.
- **Known gap meanwhile:** for a click at screen coordinates, the rules judge the task text, not what is under the pointer.
  A click on "Send" in a task that never mentions sending may not ask.

## 2026-12-20 — Third known failure in pinned Freefall (owner approved)

- **`test_a_later_utterance_that_works_still_runs_the_task` can fail without blocking.** Its fake speech service has
  exactly two answers, but Freefall also sends a partial transcription after 1 s of speech, and the test's speech
  lasts 1 s. On a slowed-down PC an extra request uses up the answers. Setting `FREEFALL_PARTIAL_EVERY_S=0.5`
  reproduces the same message; with normal settings it passed 16 times out of 16.
- It still runs and is printed as `[CONNU]`. Only its exact symptom is accepted
  (`tests/security/KnownFailures.Tests.ps1`). Review at every pin bump.

## 2026-12-20 — Phase 1 scope (owner approved)

- **AUTO is removed completely in v1.2-secure.** Rule 2 forbids turning confirmations off. "Trusted apps" (F1)
  moves to Phase 2: Freefall's `run` command has no per-app private mode.
- **v1.2-secure keeps the official Freefall v0.3.0 MSI, and we advise against distributing it.** That MSI is six
  commits older than the audited `67d3757` and lacks `7b05b12`, which lets the Windows deny check see through
  obfuscated shell commands. Revisit when a fixed MSI exists.
- **CI (left over from Phase 0) is handled separately.** It needs the owner's own GitHub repo and a valid `gh` login.
- **Known gap: Enter approves from any window** (a global hotkey), so a stray key press can approve an action.
  The focused confirmation window required by docs/03 T3 comes in Phase 2.

## 2026-12-20 — Phase 0 test baseline

- **`verify.ps1` is the single entry point; `make test` and `make test-security` only call it.**
  `make` is not installed on the owner's Windows PC, so nothing may depend on it.
- **Pester 5.9.2, downloaded into `.tools/` and checked against a SHA-256 pinned in `tests/get-pester.ps1`.**
  Windows ships Pester 3.4, whose syntax is incompatible with current versions. The system copy is untouched.
- **Known violations from SkyCraft 1.1 are listed with exact counts** in
  `tests/security/ForbiddenPatterns.Tests.ps1`. This keeps the suite green without hiding F1, F2 and F8: a new
  case fails, and so does a fixed case still on the list. The list must be empty before Phase 1 ends and
  before any release tag.
- **Files that state the rules are not scanned** (`docs/`, `CLAUDE.md`, `CHANGELOG.md`, `KICKOFF-PROMPT.md`):
  they have to name the forbidden patterns. `README.md` is scanned, since users copy commands from it.
- **Freefall's Python tests run from the pinned submodule, unmodified,** with its own hash-locked Windows
  dependencies (`scripts/brain-lock-windows.txt`) plus `tests/requirements-freefall-dev.txt`. Test files are
  split across several pytest processes to save time; none is left out.
- **The suite uses a full Python 3.12.13 in `.tools/`, not a venv.** On Windows a venv's `python.exe` is only a
  launcher: killing it leaves the real process alive, which broke `test_acting_lock`.
- **Two known failures in pinned Freefall do not block, but still run and are printed as `[CONNU]`.** Each is
  accepted only with its exact symptom (`Test-EchecConnu` in `tests/run-freefall.ps1`). Review at every pin bump.
  1. `tests/bench/everyday_requests`: a race in the test, which can stop before reading the last message. With a
     longer wait in a scratch copy, 3 runs out of 3 passed.
  2. `test_every_deny_pattern_stays_linear...`: the 10 ms cap is calibrated on an M-series Mac; the owner's PC
     reaches about 18 ms. Non-linear growth gives a different message, and still blocks.

## 2026-12-27 — Synthetic voice-over: Supertonic 3

- **Chosen by the owner's request for a free French voice.** It has French and English, 10 voices, and runs on the ONNX
  runtime already installed for speech recognition, so no new package. Kokoro has a single French voice and needs a
  separate phonemizer.
- **The model is OpenRAIL-M, not MIT.** We never ship it: `install-voix.ps1 -VoixOff` downloads it from its publisher at a
  pinned revision and checks every file against a SHA-256 in our source. The licence asks to tell the public that the
  voice is machine generated, so SpeakAct says so with each film. It forbids imitating a person without consent: only the
  publisher's 10 voices are offered with it. To be reviewed before selling.

## 2026-12-28 — The user's own voice: Pocket TTS

- **Owner's request: their voice is the default, on their PC only for now.** Supertonic cannot add a voice. Pocket TTS
  (Kyutai, CC-BY-4.0, code MIT) can, reads French, and has a Windows program that needs no new Python package.
- **The voice-cloning weights are gated:** each user accepts Kyutai's terms and downloads them. We never fetch or ship them,
  and we refuse the open weights for cloning.
- **The recording and the voice stay in the user's Windows profile.** They are never committed, shipped or logged.
- **Not done, needed before other users get it:** an « Ajouter ma voix » screen that makes the person read a random sentence
  at the microphone, so nobody adds someone else's voice from a file; the owner's decision on shipping their own voice.

## 2026-12-27 — Video editing with Concat

- **SpeakAct drives Concat through `concat --mcp`, not through its window.** Concat 0.2.14 documents this door for
  programs; rule 11 puts it before clicking. Limit: SpeakAct edits projects of its own, never the one open on screen.
- **Concat is AGPL-3.0 and stays a separate program that the user installs.** No code of it is copied or shipped. We only
  exchange commands and files with it. To be reviewed before selling anything that depends on it.
- **A strong model writes one edit sheet; code executes it.** One call instead of hundreds of clicks, and every cut lands
  on its frame. The sheet is checked against the list of files of the chosen folder, because a rush can contain text.
- **LUTs and sound effects are computed by us** (`studio.py`), so there is no licence to follow. Music comes from the
  user: Concat's own library answers "not found" today.
- **The expert is on by default, only for a Claude model through OpenRouter** (owner's request). With another model it
  stays off, so images do not go to a company the consent screen did not name.

## 2026-12-30 — A spoken "yes" accepts ordinary actions; serious ones keep the Enter key

- **Owner's request:** no pop-up for each question, questions asked aloud in their own voice, and answers understood with
  whatever follows ("yes, and close it after"). Rule 15 is unchanged: it only reserves *high-risk* actions for a key press.
- **What is serious is decided in `lanceur.py` (`grave`), and doubt counts as serious.** Only four gate reasons can be
  ordinary. Enter outside a short list of programs that send nothing (terminal, Notepad, Office, editors) is serious. So is
  any risk word in the request, the text or the front window (messages, mail, payment, banks, trading, `push`, `rm`…).
  Without the launcher's line, the bar treats the question as serious.
- **"Yes, but…" does not accept.** It refuses that exact action and passes the correction on. An unclear answer is asked
  again once, then counts as no after 55 s.
- **What the user just dictated word for word is not asked again**, only when it is ordinary.
- **SpeakAct never hears itself:** the microphone is closed while it speaks. When the PC plays sound, "yes" needs its name.
- **"Continue project X" activates the stand-in for 2 hours** with that project's last brief, or the default one. It is an
  explicit order, so it needs no click. File changes stay reserved unless the user had already allowed them there.
- **One key (Ctrl+Alt+S) switches SpeakAct on and off.** It is a Windows shortcut key: nothing of ours runs while it is off.

## 2027-01-01 — Security review before any publication

- **Read by hand:** the stand-in, its accepted commands, the phone link, the launcher's safety gate, trading orders, direct
  gestures, downloads. Every version of every file in both repositories was searched for keys: only a fake test key.
- **Known flaws in dependencies (OSV):** none in our voice packages. The engine pins `zbus` and `zvariant`, used by its Linux
  client only, and `pillow` 13.0.0 (GHSA-rr9w-vmjp-9cg9, in `ImageMath`, which neither the engine nor SpeakAct calls). They go
  away with the next engine version; we never edit the engine.
- **Accepted limit:** a test or build command runs the project's own code, which the agent may have written. Running the
  stand-in on a project means trusting that project.
- **Not covered:** no outside audit, and the release is not signed yet (`docs/05`).

## 2027-01-01 — The stand-in decides through OpenRouter by default

- **Checked before publishing,** as planned on 2026-12-28. [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance)
  do not let third-party developers "route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users".
  Running the user's own `claude -p` is not named, so we take the safe reading.
- **Without an OpenRouter key, every question goes to the user.** Opening a normal Claude Code window is unchanged: it is the
  unmodified program, and the user signs in there themselves.
- **Personal choice, off by default:** a file `decider-avec-claude.txt` in `%LOCALAPPDATA%\SkyCraft\remplacant` uses the
  user's own Claude Code instead, on their own PC.
