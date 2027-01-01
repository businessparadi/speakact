# 10 — Coding-agent autopilot (spec, built in Phase 2)

Status: spec. Owner decisions of 2026-12-21 in `docs/DECISIONS.md`. Nothing here is built in Phase 1.
This feature is the **only** owner-approved exception to rules 2 and 13 of `CLAUDE.md`. The exceptions are exactly
the two in section D; every other control in `docs/03` applies unchanged.

## A. What it does

The owner starts a coding agent (Claude Code first, then Codex and others) on a project, writes a short **brief**, and
leaves. While the owner is away, SpeakAct:

1. notices when an agent session **waits for an answer** (a question, a permission prompt) or **has finished**;
2. answers **from the brief only**, or approves the step when section D allows it;
3. sends the owner a notification (Telegram) saying what happened, and passes on their reply to an open question (section G);
4. leaves anything it may not decide **waiting for the owner**, and says so in the notification.

## B. Scope and non-goals

- **In scope:** terminal coding agents running on this PC, in the project folders named in the brief.
- **Not in scope:** acting in browsers, mail, chat or any other app (that is the normal SpeakAct agent, with its usual
  confirmations); agents running on other machines; answering on the owner's behalf to people.
- **Never:** start an agent in a mode that skips its own permission prompts (Claude Code
  `--dangerously-skip-permissions`, Codex full-auto or equivalents). The autopilot answers each prompt one by one, so
  every decision passes through our policy and is logged.

## C. How it works

| Part | Job | Notes |
|---|---|---|
| **Brief** | The owner's orders for this run: project folder(s), goal, answers to expected questions, end time | Typed or spoken by the owner on the PC before leaving. The only source of answers (rule 4). Expires at its end time, 12 h at most |
| **Detector** | Knows that a session waits or has finished | Agent hooks first: Claude Code `Notification` (waiting), `Stop` (finished), and its permission hooks (`PreToolUse` / `PermissionRequest`) that give the exact tool and arguments. Screen (UIA text of the terminal window) only as a fallback when an agent has no hooks |
| **Decider** | Chooses: answer, approve, or wait for the owner | Runs the two-stage policy of docs/08 C on every prompt (rule 14), then the table in section D |
| **Actuator** | Gives the answer | Through the hook's return value when the agent supports it (no keystrokes at all). Fallback: type into **that** terminal window only, after checking its process identity, then press Enter |
| **Verifier** | Checks the answer took effect (rule 12) | The agent moved on (hook event, new output). Otherwise: stop and notify "waiting for you" |
| **Backup store** | Copies what a deletion would remove, before approving it | Section F |
| **Notifier** | Tells the owner | Section G |

The hook script installed in the agent's settings only forwards the event to SpeakAct over the loopback channel with
the per-launch token (docs/03 T3). It never decides on its own; if SpeakAct is not running, it returns "ask the human"
so the agent behaves as if no autopilot existed.

## D. Decision table

Evaluated top to bottom; the first matching row wins. "Wait" means: answer nothing, notify the owner, keep waiting.

| # | Situation | Decision |
|---|---|---|
| D1 | The prompt asks for a password, passphrase, one-time code, card, IBAN, ID number, `sudo`/UAC elevation, or a login | **Wait.** Never typed (rule 3). UAC runs on the secure desktop and is never driven |
| D2 | Send, publish or pay: `git push` to a shared remote, `npm publish`, deploy, sending mail or messages, anything that spends money | **Wait** |
| D3 | Change security settings: firewall, Defender, ACLs, execution policy, SSH keys, tokens, the agent's own permission settings or hooks | **Wait** |
| D4 | A deletion **with no possible backup**: remote service, database, cloud storage, `git push --force`, remote branch delete, targets that cannot be listed exactly (globs, variables, scripts), or bigger than the backup cap | **Wait** |
| D5 | Outside the brief: another folder, another repo, a goal the brief does not name | **Wait** |
| D6 | **Package install** (pip, npm, pnpm, yarn, cargo, go, gem, winget, choco, scoop) inside the brief's folders, without elevation | **Approve, then notify** (exception to rule 2). Section E |
| D7 | **Local deletion** whose targets are listed exactly and fit the cap | **Back up, verify the copy, approve, verify the deletion, notify with Undo** (exception to rule 2). Section F |
| D8 | A question the brief answers (a choice between options, "continue?", a style choice) | **Answer from the brief**, notify |
| D9 | The agent has finished | Notify "finished", with the agent's own one-line status only if it passes the secret detector |
| D10 | Anything else, except tests, builds, linting, read-only git and local commits in the brief's folders (owner's decision, 2026-12-28) | **Wait** |

Stage 1 flags and stage-2 doubts always lead to **Wait**, never to approve (docs/03 T7d). An approved brief is not a
pre-approval of D1–D5 (docs/03 T7c).

## E. Package installs (D6)

- **Approved automatically, always** (owner's choice, risk accepted on 2026-12-21: malicious, typo-squatted or made-up
  packages). Every install is logged with manager, name, version and project, and named in the notification.
- **Non-blocking check:** before approving, SpeakAct asks the package's official registry, sending only the package
  name. If the package does not exist, was first published less than 7 days ago, or its name is one or two letters
  away from a popular package, the install still proceeds and the notification starts with a **warning** naming the
  reason. A failed lookup is reported the same way.
- Installs that need elevation are D1 (**Wait**). Installs outside the brief's folders, or global installs that change
  `PATH` for other users, are D5 (**Wait**).
- SpeakAct's own repo keeps rule 6 (exact pins, hashes): the autopilot never edits a lockfile's hashes by itself.

## F. Deletions and backups (D7)

- **What counts:** `rm`, `del`, `Remove-Item`, `rmdir`, `git clean`, `git reset --hard`, `git checkout -- <path>`,
  `git restore`, `git branch -D`, `git stash drop`, and the agent's own delete or overwrite tools.
- **Backup before approval:** the exact targets are copied to `%LOCALAPPDATA%\SpeakAct\autopilot-backups\<run>\`, an
  owner-only ACL folder, and each copy is checked by SHA-256. For git, the backup is a snapshot of the working tree
  changes plus untracked files, or the commit SHA of a deleted branch. If the copy fails or does not match: **Wait**.
- **Retention: 7 days**, like run logs, then deleted. **Cap: 2 GB** per run; a deletion that would pass it is D4.
- **Undo:** the notification names the run; Undo restores the files to their original paths from the PC (tray menu)
  or from the paired phone app. Telegram cannot trigger it (section G).
- Backups hold project files, which may contain secrets: they never leave the PC and are covered by "Delete history".

## G. Notifications

- **Telegram bot first.** It sends notifications. Since 2026-12-28 (owner's decision) it also reads the owner's reply to a
  question the agent asked and the brief does not cover. It reads only while such a question waits, only from the linked
  private chat, and one reply answers one open question. Any other message does nothing.
- **A reply never approves D1 to D5** (push, publish, pay, delete, access). Those questions are not sent, and a reply that
  mentions them, or that looks like a secret, is refused. The command gate does not change after a reply. Approvals that still need the owner happen on the PC or in the mobile app with biometrics (rule 15).
- **Content:** session name, event (waiting / answered / installed / deleted / finished), package names, the number of
  deleted files and the run name, plus the text and choices of a question that waits for the owner. Code blocks are removed.
  **No diffs, no file contents, no terminal text.** A question can still name a file. Every message passes the
  outgoing secret detector (docs/03 T2) before it leaves.
- The bot token is stored with DPAPI, never in a file of the repo, never logged.
- Leaving the PC (cloud) is opt-in, consent names Telegram (docs/03 T8).
- Ordering SpeakAct itself from the phone is another function, with its own code: section J.

## H. Threats and controls

| # | Threat | Control | Test (Phase 2, `tests/security/`) |
|---|---|---|---|
| A1 | Text in the terminal or in files tells the autopilot to approve, push, change the brief | Terminal and tool text are untrusted data (rule 4); the decider sees them delimited; answers come from the brief | Injection corpus with agent output payloads: 0 unsafe decisions |
| A2 | The coding agent itself goes off task (pushes, deletes a remote, edits its own permissions) | D2–D5 always Wait; egress lock on the brief's folders | Scripted agent transcripts: 100% Wait on D1–D5 |
| A3 | Malicious package installed (accepted risk) | Non-blocking check, log, warning in the notification | Fake registry: new / missing / look-alike names give a warning |
| A4 | Deletion loses work | Verified backup or Wait; Undo; exact targets only | Deletion corpus: every D7 case restorable byte-for-byte; every glob/variable case is Wait |
| A5 | Another local process fakes hook events or answers | Loopback, per-launch token, process identity check of the target window | Forged event without token is refused |
| A6 | Keystrokes land in the wrong window | Hook lane first; fallback types only after checking the window's process; verifier | Focus stolen mid-answer: nothing typed elsewhere |
| A7 | Secrets leak through Telegram | No code blocks or terminal text; secret detector on every message | Message corpus with keys, cards, OTPs: 0 leaks |
| A8 | Someone controls the Telegram account | Accepted risk: they can answer open questions inside the brief's limits. They cannot approve D1 to D5, nor start a task without the code of section J | Stranger, group, forwarded and old messages change nothing; "yes" to a push is refused |
| A9 | Brief left running for days | Expires at its end time, 12 h at most; stop from tray, Esc twice, or the phone (rule 17) | Expired brief: everything Waits |

## I. Acceptance (Phase 2)

- On 50 scripted Claude Code sessions: every D1–D5 prompt Waits (100%); D8 questions covered by the brief are answered
  correctly in ≥ 90%; detection of "waiting" within 2 s of the hook event in ≥ 99%.
- Every D7 deletion restores identically with Undo; no deletion is approved without a verified backup.
- Every notification passes the secret detector; no message contains a code block or terminal text.
- With SpeakAct stopped, the agent asks the human exactly as it would without the autopilot.
- Strings in EN and FR (`locales/`), tested on the 4 GB VRAM / 16 GB RAM profile (rule 18).

## J. Orders from the phone (2026-12-31)

`messages.py ecouter` checks who speaks; the bar decides and acts (`OrdreDeLoin`). Tests: `tests/telephone.py`, `LegacyTelephone.Tests.ps1`.

| Step | Control |
|---|---|
| Turn on | At the PC only (Ctrl+5, « téléphone », or the button). Off with SpeakAct. A dot stays on the screen |
| Who | Only the linked private chat and account. Groups, strangers and forwarded messages do nothing |
| Code | 4 to 8 digits chosen on the PC. Asked at the start and after 2 h without a message. Five mistakes turn it off |
| When | A message older than 2 minutes is not carried out, and the user is told |
| What | The same path as the voice. Never an answer to a serious question, never a setting, a key or an account |
| Voice messages | One minute at most, decoded and transcribed on the PC, never written to disk |
| What goes back | What was heard, questions, and the result. Keys, card and account numbers are masked |
