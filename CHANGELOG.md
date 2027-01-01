# Changelog

## Unreleased
- Stand-in: it decides through OpenRouter by default, no longer through the user's Claude plan (see `docs/DECISIONS.md`).
- Security review of 2027-01-01. Stand-in: `sort -o`, `uniq a b` and similar could write a file, even outside the project, as
  if they only read; they now wait for the user. With "change files" on, the agent can no longer touch what controls it or runs
  by itself (`.opencode`, `.mcp.json`, `CLAUDE.local.md`, `.vscode`, `.husky`, `.npmrc`, names ending with a dot). Windows
  programs are started by full path, so a fake one left in a folder is never run.
- Product page: the language switch works when the page is opened from a folder.
- SpeakAct speaks English by default: windows, voice, phone messages, installer, guide. French is one click away in the settings.
- Legacy: stand-in, trading, phone, settings, shortcuts and help windows redrawn with cards, icons and the water blue.
- Legacy: the trading chart fills the screen, says "Wait", "Buy is possible" or "Sell is possible", and lists the next steps. No AI needed.
- Product page redone: living water, buttons that fill with a wave, one section per feature, videos that start alone, "Pause motion".
- Product page in English and French (`site/`, written by `tools/site.py`), and a new README with real recordings.
- `Install SpeakAct.cmd`: install with a double-click.
- Legacy: the trading chart opens, and open trades are followed again. The bar was looking for both in the wrong folder.
- Legacy: "Open sound settings", "Make the calculator full screen" and "Go back to the calculator" run without AI.
- Legacy: control the PC from the phone, with a voice message or a text in Telegram, no app to install. Turned on at the PC (Ctrl+5),
  opened by the user's own code. Voice messages are understood on the PC. Serious actions still wait for Enter on the PC.
- Legacy: new shortcuts, and each one can be changed (gear, "Raccourcis"). Ctrl+Alt turns SpeakAct on and off by voice, Ctrl+Space
  shows the bar, Ctrl+1 video editing, Ctrl+2 trading, Ctrl+3 stand-in, Ctrl+4 explains the screen. F8 is gone. While SpeakAct is
  off, a small watcher waits for these keys: no microphone, no screen, no network. It can be turned off.
- Legacy: feature modes. After Ctrl+1, 2 or 3 a few words are enough ("Vacances", "Bitcoin", a project name).
- Legacy: speech in the room no longer starts tasks. A sentence without an order, a question or "SpeakAct" counts once, short, and
  only within 25 seconds of a real exchange.
- Legacy: more gestures without AI: click a named link, tab or button, scroll, copy, type exact text, rename a file, create a folder.
  Buttons that send, pay, delete or confirm still go through the safety gate.
- Legacy: LFM3-Omni 2B, a free local model that sees the screen, through llama.cpp (trial, not measured on real tasks yet).
  SpeakAct checks the SHA-256 of its files and opens the server on this PC only.
- Tests: the shared test Python is no longer reinstalled when a copy of the repository has other line endings.
- New GitHub page in English and French, with an animated banner, a demo and pictures of the real interface. Added
  `SECURITY.md`, `CONTRIBUTING.md` and issue forms.
- Test baseline: security tests (`tests/security/`), Freefall's Python suite, `verify.ps1 -Suite`, and a
  `Makefile` with `test` and `test-security`.
- Added `docs/DECISIONS.md`.
- Moved SkyCraft 1.1 to `legacy/`, code unchanged. Added `THIRD_PARTY_NOTICES.md` and a new root README.
- Added `tests/legacy-harness.ps1`: runs the real legacy code against a fake engine, without installing it.
- Legacy: the task reaches Freefall through stdin (`legacy/lanceur.py`), no longer on the command line (F4).
- Legacy: AUTO mode is gone and confirmations cannot be turned off, not even from Freefall's settings (F1). A consent
  screen names who receives your screen, before the first task and whenever that changes (F2).
- Legacy: the engine loads while the bar is open, so a task starts about one second sooner. An unanswered question now
  counts as "no" after 55 s, and no longer makes SkyCraft lose the next answers.
- Legacy: the conversation memory keeps only your own requests and a status, never text from the model or the screen.
  Older conversations are cleaned on first start (F5).
- Legacy: Ollama is installed from the winget repository, or from an installer that runs only if Windows confirms it is
  signed by Ollama Inc. SkyCraft refuses an Ollama older than 0.35.0, one that is not signed by Ollama Inc., or one
  reachable from the network (`OLLAMA_HOST` not local, or port 11434 open beyond this PC), and says what to do (F6).
- Legacy: both installers check the Freefall MSI against a SHA-256 written in our source, no longer against a
  `SHA256SUMS` file downloaded from the same release. A modified MSI is deleted and nothing is installed (F7).
- Legacy: no doc suggests a download-and-run PowerShell line any more; install and uninstall run from an unzipped
  release. `install.ps1` no longer fetches SkyCraft's files from the `main` branch and stops if they are missing (F8).
- Legacy: run logs and conversations are encrypted with Windows DPAPI (readable by your Windows account only). Card
  numbers, IBANs and API keys are masked before anything is written. Run logs are deleted after 7 days. Files from
  older versions are encrypted on first start. A « Tout effacer » button in the history window deletes all
  conversations and logs (F10).
- Legacy: SkyCraft no longer starts with Windows by default. The installer's « Lancer SkyCraft avec Windows » box
  starts unticked, and `install.ps1` adds the startup shortcut only with `-AvecWindows`. Without it, an old SkyCraft
  startup shortcut is removed (F12).
- Legacy: the installers and `uninstall.ps1` stop only SkyCraft's own bar, which records its process ID and start time
  in `barre.pid`. They no longer kill every PowerShell whose command line mentions `skycraft.ps1`. If a bar from an
  older version is still open, they ask you to close it and stop (F13).
- Added `docs/10-CODING-AGENT-AUTOPILOT.md`: the spec for answering coding agents while the owner is away (Phase 2).
  Rule 2 of `CLAUDE.md` names it as its only exception (package installs, and local deletions with a backup); new
  threat section T7e in `docs/03`.
- Legacy: the bar is now called SpeakAct everywhere the user can see. Data folders keep their old name, so nothing is
  lost. Shortcuts under the old name are replaced.
- Legacy: new liquid-glass look (`DESIGN.md`). The bar takes the colours behind it, live. During a task everything
  disappears except a small drop, which opens for a question or the result.
- Legacy: failures are no longer shown as successes. The common ones (no credit, refused key, no internet, too many
  requests) say what to do.
- Legacy: SpeakAct refuses to type a card number or an IBAN, without asking (rule 3).
- Legacy: stopping a task releases any key or mouse button it was holding. A task may last 15 minutes instead of 2 or 5.
- Legacy: LM Studio models already on the PC can be used, free and local. A microphone button opens Windows dictation.
- Legacy: the README no longer links to the unpatched SkyCraft 1.1 installer.
- `verify.ps1` runs the security and Freefall suites one after the other, so speed tests no longer fail from load.
- Legacy: the engine now knows which button it is about to click. Send, Delete, Pay, Install and similar buttons always
  ask, even if the button changes at the last moment. It never types into a password field.
- Legacy: voice session. Press the microphone once, then speak in French or English; speech is understood on the PC.
  You can correct or stop a running task by voice. Voice can refuse a confirmation, never accept one.
- Legacy: the model can draw on the screen (boxes, arrows, steps, written answers). Clicks pass through, and captures
  never contain the drawings.
- Legacy: three speeds in the settings. New installs start with Claude Haiku 5.5.
- Legacy: opens websites and searches (Google, YouTube, Maps, Wikipedia…) without a model, and reads the real links and
  fields of web pages.
- Legacy: SpeakAct can stand in for you in Claude Code: it answers questions from your mission note, and leaves the rest.
- Legacy: SpeakAct reads the real buttons of the front window, sees small changes, and types only where the keyboard is.
- Legacy: opening, closing, minimizing, maximizing and switching apps take about a second, without a model.
- Legacy: new icon with seven states and sounds; after each task it is ready and listening again.
- Legacy: old tasks no longer come back, moving the mouse no longer cancels the work, repeated actions stop, and a lost
  connection is retried for 30 seconds.
- Legacy: confirming needs SpeakAct's own window. Default model is Claude Haiku 5.5 through OpenRouter.
- Legacy: voice now really works in the bar. The speech model froze while loading, every sentence was dropped before
  reaching the bar, and a virtual microphone that sends pure silence is now skipped.
- Legacy: Ctrl+Space listens at once. Win+H on the desktop opens SpeakAct instead of Windows dictation. A pause in the
  middle of an order no longer loses the rest of it.
- Legacy: the bar no longer closes when the Windows dictation panel (Win+H) opens.
- Legacy: video editing in Concat (`montage.py`, `concat.py`, `studio.py`, `realisateur.py`). « Monte les vidéos du dossier X »
  finds shots, words, silences and music beats on this PC, has a strong model write an edit sheet, builds it in Concat
  through its official MCP server (no mouse), checks a draft, then exports and measures the film. Six own LUTs, `.cube`
  import and six own sound effects. The sheet can only name files of the chosen folder.
- Legacy: the expert (Claude Sonnet 5.6) is on by default when the chosen model is a Claude through OpenRouter. The
  word `non` in `expert.txt` turns it off.
- Legacy: synthetic voice-over in French and English for video editing (`voixoff.py`, Supertonic 3, on this PC, optional
  download with `install-voix.ps1 -VoixOff`). Captions keep the spelling of the written text. SpeakAct reminds you to say
  that the voice is machine generated.
- Legacy: the user's own voice can be the default voice-over in French (`voixoff.py --ma-voix`, Pocket TTS, on this PC).
- Legacy: the Claude Code stand-in decides with the user's Claude plan (OpenRouter as a fallback), approves package
  installs inside the project with a warning for suspicious names, and approves deletions after a verified copy, with an
  undo button (`approbations.py`).
- Legacy: the stand-in also approves tests, builds, linting, read-only git and local commits (`ordinaires.py`), and works in
  OpenCode 2 through a plugin placed in the project (`remplacant-opencode.js`).
- Legacy: optional Telegram messages when the agent waits, finishes, installs or deletes (`messages.py`). You can answer the agent's questions there; pushing, paying and deleting are still decided on the PC.
- Legacy: "Redémarrer" and "Quitter" in the help window. The bar could only be hidden, so updates never showed.
- Legacy: the drop moves with the voice, in the bar too, and is still and empty in silence. Room noise no longer counts as voice.
- Legacy: « Activer » continues a Claude Code conversation that was already waiting, in a new window (a copy: the old one is
  left as it was). Nothing is typed into the old window, where Enter could accept a permission.
- Legacy: the stand-in window opens with a mission that fits any project (`legacy/mission.txt`) and one button per project
  recently opened in Claude Code. Only the folder name is read from Claude Code's files, and nothing is kept.
- Legacy: the stand-in no longer stops on `echo "exit=$?"` after a test, which made it wait for nothing.

- Legacy: SpeakAct asks its questions aloud, in the user's own voice when it was added, and understands the whole answer:
  yes, no, and what follows. Ordinary actions accept a spoken yes; sending, paying, deleting, installing and accounts keep
  the Enter key, in a small pill instead of the large window. What was just dictated is not asked again.
- Legacy: in a voice session SpeakAct says its results aloud. It waits for the end of a cut sentence and ignores stray words.
- Legacy: « Continue le projet X » resumes Claude Code in that project directly, without the screen model.
- Legacy: Ctrl+Alt+S switches SpeakAct on and off. The microphone closes after 10 minutes of silence instead of 2 hours.
- Legacy: new logo, « l'eau vivante »: a bubble of water that ripples with the voice. Same seven states, icons redrawn.
- Legacy: trading with BloFin, play money or real money (`docs/11`): analysis with a chart, orders with their stop, a 2 % daily
  loss limit, a journal. Every order waits for the Enter key. Not yet tried with a real key.
- Legacy: F8 turns SpeakAct on and it listens at once; F8 again turns it off. It is now compiled once per version
  (`SpeakAct.exe`) instead of at every start. A water bubble opens and closes it. The conversation stays open until « c'est bon »,
  « ferme » or 15 minutes without a request. One-word commands: « Bitcoin », « trade », « robot », « aide »…
