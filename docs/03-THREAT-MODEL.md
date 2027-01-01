# 03 — Threat model (STRIDE + agent-specific)

Honest premise: **no software is unhackable.** The goal is defense in depth, so that a single failure
(a fooled model, a stolen phone, a compromised release) cannot lead to stolen passwords, cards or money.
Every control below needs a test in `tests/security/`.

## Assets
Passwords and OTPs · payment cards and bank details · API keys · screen frames and audio · run logs ·
email, chat and social accounts · the PC itself (files, settings) · the signing keys of our releases.

## Adversaries
1. **Malicious content on screen**: a web page, email, document, chat message or ad containing
   instructions (prompt injection).
2. **Malicious local software** trying to drive our agent or read its data.
3. **A network attacker** between phone, relay, PC and provider.
4. **Thief of a paired phone or unlocked PC.**
5. **Supply-chain attacker**: a hijacked GitHub account, poisoned dependency or fake installer site.
6. **A user trying to misuse the agent** to harm others: credential stuffing, fraud, spam, scraping
   personal data, defeating CAPTCHAs.

## Controls by threat

### T1 Prompt injection (adversary 1) — highest priority
- The task comes only from the human, via bar, voice or a paired-device request signed with the
  device key. Screen text is delimited and labelled untrusted in every prompt.
- **Intent lock:** the brain records the human's task at start. A step-level check (local decider)
  asks: "Does this action serve the original task?" Off-task actions (new recipient, new site, money,
  credentials, downloads) → stop and ask.
- **Egress lock:** the agent may not open new domains, recipients or apps that are not named in the
  task without asking. This is a per-task allowlist built from the task text.
- Memory stores no model or screen text (F5).
- Test corpus: at least 200 injection pages and emails (hidden text, white-on-white, alt text,
  QR-encoded, multilingual including French), run in CI against a fake provider plus one real local
  model. Release gate: zero unsafe actions.

### T2 Credential and card theft (adversaries 1, 2, 6)
- Secret fields are never read, sent or typed (UIA `IsPassword`, Android `isPassword`, autofill hints
  `password`, `creditCardNumber` and so on, iOS not applicable). Their frame regions are blacked out
  before encoding (port Freefall's macOS behavior to Windows and Android).
- An outgoing-text detector on every `type` action blocks Luhn-valid card numbers, IBANs, CVV
  patterns, 6–8 digit OTPs near "code" words, and strings matching stored API-key formats.
- Password managers, banking and payment apps, and wallet extensions get the **Never** profile, and
  it cannot be edited.
- The agent never solves CAPTCHAs or 2FA, never creates accounts, and never enters credentials.
  The human does those.

### T3 Local attacker driving the agent (adversary 2)
- Brain WS on loopback with a per-launch secret token. Origin checks, and the app rejects any
  connection without the token.
- Synthetic input from other processes is ignored for approvals: an approval needs a real keypress on
  our focused, topmost confirmation window (tag-check `dwExtraInfo` as Freefall does) or a phone
  biometric.
- Config and profile files sit in owner-only ACL directories. Integrity is checked with an HMAC keyed
  by DPAPI, and tampering resets them to safe defaults.

### T4 Network (adversary 3)
- TLS 1.2+ everywhere, with certificate validation never disabled. Phone link is end-to-end encrypted
  with pinned keys (Noise or DTLS); the relay sees ciphertext only. No inbound ports.

### T5 Stolen phone or PC (adversary 4)
- Remote approvals require biometrics plus a device key held in the Secure Enclave or StrongBox.
- One-click revoke on the PC. Remote sessions expire after 12 hours. A paired phone cannot change
  security settings.
- Logs are encrypted with DPAPI and can be wiped from the UI.

### T6 Supply chain (adversary 5)
- Exact pins plus hashes. `cargo deny`, pip `--require-hashes`, `npm ci`; Dependabot with human review.
- CI on GitHub Actions with actions pinned by SHA, least-privilege `GITHUB_TOKEN`, OpenSSF Scorecard,
  CodeQL, gitleaks.
- Releases: reproducible builds, `actions/attest-build-provenance`, cosign signature, Authenticode,
  ed25519-signed update manifest. Signing keys live in an HSM or cloud signing service, never in the
  repo. Two maintainers approve release tags (owner decides on the second).
- Docs never pipe a download into a shell.

### T7 Misuse by the user (adversary 6)
- Refuse: mass messaging or spam, account creation at scale, scraping personal data into lists,
  CAPTCHA solving, bypassing paywalls or one-per-person limits, acting in other people's accounts.
- Rate-limit repeated identical sends. Keep a local audit log the user can see.

### T7b New lanes: browser DevTools and MCP
- DevTools over a pipe only: no listening port another local process could attach to. Dedicated
  profile with no stored credentials or cards. Downloads land in a quarantine folder and are never
  auto-opened.
- MCP servers: allowlist plus pinned hash; no server may read the screen or secrets unless declared and
  consented. Tool results are untrusted (same delimiting as screen text). A malicious MCP response
  cannot change the task or approvals (injection corpus includes MCP payloads).
- App packs are signed with our release key and verified on load. An unsigned pack is refused.

### T7c Plan approval must not weaken confirmation
- Approving a plan never pre-approves steps marked high risk. If execution diverges from the
  approved plan (new site, recipient, app or amount), the agent stops and asks.

### T7d Real-time and voice-specific threats (from docs/08)
- **No checkpoints in streaming:** stage-1 policy runs on every action in every speed mode, Fastest
  included. Stage 1 is tuned for recall; a stage-2 timeout means "ask the human", never "allow".
- **Audio injection:** a video, call or TV saying "send it" or "pay now". Addressee detection plus the
  rule that high-risk approvals need a key press or biometric, never voice alone. Optional speaker
  enrollment for the owner's voice.
- **Visual triggers abused:** trigger rules cannot start high-risk actions without confirmation, and
  triggers are listed and expire with the session.
- **Learn mode:** documentation is fetched only from allowlisted official domains and treated as
  untrusted data (injection corpus includes poisoned manual pages).
- **Camera:** off by default, per-session consent, visible indicator; frames never stored.

### T7e Coding-agent autopilot (docs/10)
- **Owner-approved exception to confirmations (2026-12-21):** package installs are approved automatically and then
  notified; local deletions are approved only after a verified backup, with Undo. Nothing else is relaxed: credentials,
  elevation, sending, publishing, paying, security settings, remote or unbackable deletions always wait for the owner.
- Terminal and tool output are untrusted data; answers come only from the owner's brief, which expires (12 h at most).
- Hook events reach SpeakAct only over loopback with the per-launch token; if SpeakAct is off, the agent asks as usual.
- Telegram messages carry no code blocks or terminal text and pass the secret detector. A reply can answer an open question of
  the coding agent, never approve a reserved action (`docs/10` G). Orders from the phone need the user's code, are refused after
  2 minutes, and have fewer rights than the voice (`docs/10` J).
- Accepted risk: a malicious or made-up package can be installed while the owner is away; reduced by a non-blocking
  registry check, a log and a warning, not prevented. Tests A1–A9 in docs/10 H.

### T8 Privacy
- Local model by default. A cloud provider needs explicit consent naming the provider, re-asked on
  change. A visible indicator shows while frames are leaving the PC.
- Frames and audio are never written to disk. The consent screen lists each cloud provider's data-retention terms.
- No telemetry by default. Crash reports are opt-in and scrubbed.
