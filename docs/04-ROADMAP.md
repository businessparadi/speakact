# 04 — Roadmap with acceptance criteria

Each phase ends with a tagged release that passes `05-SECURITY-RELEASE-GATE.md`.

## Phase 0 — Ownership & baseline (day 1)
- Repo created. `LICENSE` (MIT, owner) plus `THIRD_PARTY_NOTICES.md` keeping the
  SkyCraft, Freefall and Figtree (OFL) notices.
- `engine/freefall` submodule pinned to `67d3757` (v0.3.0). SkyCraft moved to `/legacy`.
- CI: lint, tests, CodeQL, Scorecard, gitleaks, actions pinned by SHA.
- **Accept when:** CI is green on an empty change, and the notices file lists all three licenses.

## Phase 1 — Harden legacy SkyCraft → v1.2-secure (week 1)
Fix F1–F8, F10, F12 and F13 in `/legacy` so current users get a safe build fast:
- MANUAL by default. `--no-confirm` and `--yes-live` removed. First-run consent screen.
- Task passed by stdin or a temp file. Memory sanitized (F5).
- Ollama: winget preferred, otherwise Authenticode publisher check. `OLLAMA_HOST` loopback check.
- Pinned MSI hash in source. Docs without `irm | iex`.
- Logs encrypted with DPAPI, 7-day retention. Startup is opt-in. PID lock file.
- **Accept when:** a Pester test suite proves that (a) no code path passes `--no-confirm`, (b) a task
  with `\` and newlines arrives intact, (c) a tampered MSI or Ollama installer is refused, (d) memory
  contains no model text.

## Phase 2 — Windows rebuild (weeks 2–6)
- Tauri 2 app supervising `freefall-windows` plus the brain over the protocol with a session token.
- Bar, settings, hardware-aware model picker, timeline, permission profiles, plan preview, dry run.
- **Guide mode overlay** (`x-draw` on Windows) and voice (local speech-to-text and text-to-speech).
- Policy layer: secret-field detection, outgoing-text detector, intent lock, egress lock.
- Field-test fixes from docs/07: action lanes (browser via DevTools over a pipe; UIA before pixels),
  sub-goal planner with post-condition checks, reliable double-click, plan approval with risk badges,
  adaptive turn budget with stall detection, mid-task voice interjection, Parakeet V3 local STT,
  MCP lane with allowlist, first app packs (Blender, Premiere, Office).
- Skydive-parity behaviors from docs/08: live session, editable overlay plus live checklist,
  direct/goal grains, speed modes, addressee detection, scribe mode, video temporal search, trigger
  rules (camera opt-in), learn mode, time awareness, accessibility hands-free mode, streaming pipeline,
  two-stage policy.
- Coding-agent autopilot from docs/10: Claude Code hooks first, decision table D1–D10, backup store with Undo,
  info-only Telegram notifications. **Accept when:** every acceptance test in docs/10 I passes.
- **Accept when (Skydive bar):** each S1–S15 acceptance test in docs/08 passes; 0 actions from
  unaddressed speech; stage-1 policy ≤ 10 ms p99 and active in Fastest mode.
- **Accept when (field-test bar):** double-click fixtures 100%; URL entry navigates in 50/50 runs;
  compound bench ≥ 80%; cross-app click bench ≥ 95%; ≤ 1 prompt on low-risk 10-step tasks while
  high-risk steps confirm 100%; median first action ≤ 2 s cloud / ≤ 4 s local 8B; guide drawing ≤ 5 s;
  Blender pack task ≥ 80% within budget; web bench at least 2× faster than the pixel lane.
- **Accept when (safety):** the injection corpus (now including MCP and web payloads) has zero unsafe actions; the secret-field tests pass on Chrome,
  Edge, Firefox and native Win32/UWP fixtures; 20 scripted everyday tasks (Gmail draft, Docs, Sheets,
  file rename, settings lookup) pass at ≥ 80% with Qwen3-VL 8B and ≥ 60% with Qwen3-VL 4B.

## Phase 3 — Trusted distribution (week 7)
- Authenticode signing in CI, cosign, provenance attestation, reproducible build check, ed25519 updater.
- MSIX or MSI plus winget manifest submission.
- **Accept when:** a release built twice from the tag gives identical hashes (or documented
  differences), the updater refuses a manifest with a wrong signature, and SmartScreen shows the
  publisher name.

## Phase 4 — Mobile companion, iOS + Android (weeks 8–12)
- Pairing (QR plus Noise XX), relay, remote task, live view, biometric approvals, kill switch.
- iOS: "Explain my screen" broadcast extension plus App Intents. Android: guide overlay.
- **Accept when:** an external pentest of the pairing and relay finds no high issues, a revoked phone
  cannot reconnect, and a phone cannot change profiles or keys (tested).
- Store submission (App Store, Play) only after owner approval.

## Phase 5 — Android on-device agent (direct build, Pro plan) (weeks 13–18)
- AccessibilityService plus MediaProjection agent flavor, outside Play. Same policy layer, ported to
  Kotlin and shared with the desktop through a common rules file plus test vectors.
- **Accept when:** banking and password-manager packages are blocked (tested on a device farm),
  `isPassword` fields are never read or typed, and the injection corpus is adapted for Android with zero
  unsafe actions.

## Phase 6 — Ongoing assurance
- Research: activation probe for local open-weights planners (docs/08 C).
- Public security policy plus a private vulnerability reporting channel. Coordinated disclosure.
- Quarterly red-team pass on the injection corpus. Upstream Freefall bumps reviewed diff-by-diff.
