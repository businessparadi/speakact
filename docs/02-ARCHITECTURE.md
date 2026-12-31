# 02 — Target architecture

## Feature target ("better than Skydive + Freefall + SkyCraft + Hey Clicky")

| Capability | Source of the idea | How we deliver it |
|---|---|---|
| Live, continuous screen understanding, not screenshot-per-step | Skydive (public launch material) and Freefall Live | Freefall Live mode over the WS protocol; frames streamed with JPEG fit to a 1920 px long edge |
| Voice in, voice out, interrupt mid-action | Skydive, Freefall | Push-to-talk plus full duplex. Local speech-to-text (Freefall's local speech: Parakeet/Whisper) and local text-to-speech (Kokoro) by default; cloud optional |
| **Guide mode**: point, circle and arrow on screen without clicking | Hey Clicky; Freefall `x-draw` (macOS only) | Implement `x-draw` on Windows as a transparent click-through overlay (Tauri window plus `WS_EX_TRANSPARENT`). Answer card next to the cursor |
| **Do mode**: actually click and type | Freefall, SkyCraft | Freefall Windows client in Drive mode; Background mode for allowlisted apps |
| **Private mode**: one app only, rest blacked out | Freefall | `--private APP` binding with pid plus creation-time check |
| Any model: local or API | SkyCraft, Freefall | Local Ollama (Qwen3-VL family) as default; OpenRouter, Anthropic, OpenAI, Gemini by key |
| Hardware-aware model picker | SkyCraft | Ported to the Rust/TS UI with VRAM/RAM detection |
| Memory across tasks | SkyCraft | Rebuilt safely (finding F5): structured and untrusted-labelled |
| **Plan preview + dry run** | Freefall dry-run | "Show me the plan first" button; dry run highlights targets without acting |
| **Action timeline + undo hints** | new | Every action listed with a thumbnail. Ctrl+Z hints where the app supports it |
| **Per-app permission profiles** | new | Never / Guide only / Ask each step / Trusted. Password managers and banking apps are locked to Never |
| **Phone as remote + approver** | new | Start tasks, watch live, approve with Face ID or fingerprint, kill switch |
| **Android on-device agent** | new | Separate build flavor (see Mobile) |
| Signed auto-update | Freefall design | ed25519 manifest with our keys, plus Authenticode |
| **Action lanes** (MCP/API → browser DOM → UIA → pixels) | field test L5/L8, Skydive G1 | See docs/07. Fastest and most exact lane wins; one policy layer for all |
| **Sub-goal planner + post-condition checks** | field test L2/L4 | Plan → sub-goals → act → verify the effect → next; retries, then asks |
| **Plan approval + risk badges** | field test L7 | Approve once; high-risk steps re-confirm; no off switch |
| **Adaptive turn budget + stall detection** | field test L6 | Budget grows with measured progress; same screen 3× means ask the human |
| **App packs** (Blender, Premiere, Office…) | field test L6/W7 | Signed, versioned UI maps, shortcuts and tests per app |
| **Mid-task voice interjection** | Skydive G2 | Full-duplex; amends the plan live |
| **Live session ("call")** with on-air indicator, voice stop | Skydive S1 | docs/08 |
| **Editable overlay canvas** (text, shapes, labels, checklist that ticks live) | Skydive S2/S12, Hey Clicky | Voice-editable objects; plan shown as live checklist |
| **Direct vs goal commands; speed modes** Careful / Default / Fastest | Skydive S3/S4 | Same planner, two grains; policy never skipped |
| **Addressee detection** | Skydive S8 | Background talk and media audio ignored |
| **Scribe mode** (draws diagrams while you talk) | Skydive S7 | Allowlisted canvas apps |
| **Video temporal search** | Skydive S9 | Coarse-to-fine scrub + verify |
| **Trigger rules** ("when X appears, do Y") incl. webcam scenes | Skydive S10 | Camera opt-in per session |
| **Learn mode for unknown apps** (docs retrieval + dry-run exploration + cached UI map) | Skydive S11 | Allowlisted doc domains |
| **Time awareness + timed actions** | Skydive S14 | Visible countdowns |
| **Accessibility mode**: fully hands-free, voice undo, numeric params | Skydive S15 | No mouse or keyboard needed anywhere |
| **Fast path**: small "act" model + larger planner, Parakeet V3 local STT | field test L1/W2 | Targets: first action ≤ 2 s cloud, ≤ 4 s local; guide drawing ≤ 5 s |

## Desktop (Windows) components

```
┌──────────── Tauri 2 desktop app (Rust core + TS UI) ────────────┐
│  Bar (Ctrl+Space) · Settings · Overlay (guide drawings) · Voice │
│  Pairing · Permission profiles · Timeline · Updater             │
└───────────────┬─────────────────────────────────────────────────┘
                │ spawns, supervises (pid + creation time)
     ┌──────────▼──────────┐   loopback WS 127.0.0.1:8765/v1/session
     │ freefall-windows    │◄──────────────────────────┐
     │ (Rust client:       │                           │
     │ capture, UIA, input,│                ┌──────────┴─────────┐
     │ hooks, secure-field │                │ Freefall brain     │
     │ rules)              │                │ (Python, hash-     │
     └─────────────────────┘                │ locked) + gate     │
                                            │ + our policy layer │
                                            └──────────┬─────────┘
                                                       │ HTTPS only to
                                                       │ user-chosen provider
                                                       ▼ (egress allowlist)
                                       Ollama 127.0.0.1:11434 / API provider
```

- **Streaming pipeline** (docs/08 B): streaming STT partials + frame stream + incremental action
  emission; a per-layer latency budget is enforced by `make bench`.
- **Policy layer** (new, in front of Freefall's gate), **two-stage** (docs/08 C): stage 1 local
  deterministic plus small classifier on every action (≤ 10 ms); stage 2 reasoning decider for flagged
  actions, then the human. permission profiles, the secret-field and
  outgoing-text detectors (Luhn, IBAN, OTP patterns), the injection screen (see threat model), and the
  "no global off" rule. Deny wins over everything.
- **Browser lane:** launches Edge/Chrome with `--remote-debugging-pipe` (never a TCP port) in a
  dedicated agent profile with password saving, autofill and payment methods disabled by policy.
  The user's everyday profile is never driven over DevTools.
- **MCP lane:** only servers on a signed allowlist, pinned by version and hash, started with least
  privilege. Tool outputs are untrusted data, like screen text. Per-server consent shows what data
  it receives.
- **Session token:** the brain WS requires a random per-launch token passed over an inherited handle, so
  other local processes cannot attach to the brain.
- **Updater:** fetches a manifest from GitHub Releases, verifies an ed25519 signature with keys compiled
  in, and runs an installer only if its Authenticode signature and pinned hash both match.

## Mobile: what each platform really allows

### iPhone (iOS / iPadOS)
Third-party apps **cannot** see or tap inside other apps. The sandbox forbids it and Apple offers no
public API for it; cross-app actions go only through Siri, Shortcuts and App Intents that other apps
choose to expose. So "work on the phone exactly like on Windows" is **not possible on iPhone** for any
App Store app. What the iOS app does:
1. **Remote + approver for the PC agent:** type or speak a task, watch the live PC view, approve risky
   steps with Face ID, kill switch.
2. **"Explain my screen" (Hey Clicky style):** a user-started ReplayKit broadcast extension shares the
   screen. The assistant answers by voice and, in a Picture-in-Picture or Live Activity card, says where
   to tap. It cannot tap for you.
3. **App Intents:** expose our own actions ("Ask SpeakAct", "Run my saved task on my PC") so Siri
   and Shortcuts can call them.

### Android
Technically possible through `AccessibilityService` (read the UI tree, tap, type) plus `MediaProjection`
(screen frames). **But Google Play policy prohibits any Accessibility API use that lets an app
autonomously initiate, plan and execute actions** (updated policy effective 2026-01-01). Therefore:
- **Play Store build ("companion")**: remote + approver for the PC, guide mode with a drawn overlay
  (`SYSTEM_ALERT_WINDOW`), voice. No autonomous Accessibility actions.
- **Direct build ("agent")**: distributed as a signed APK on GitHub Releases and F-Droid or other
  stores, with the on-device agent: AccessibilityService + MediaProjection, every step shown, the same
  confirmation rules, and per-app profiles. Banking and password-manager packages are hard-blocked, and
  fields with `isPassword` or credential autofill hints are never read or typed. Owner must check
  Android developer-verification requirements for sideloaded apps in target countries before publishing.

### Shared mobile stack
Tauri 2 mobile or React Native for shared UI (decide in `DECISIONS.md`; Tauri keeps one Rust core).
Native modules in Kotlin and Swift for platform services. Keys live in iOS Keychain (Secure Enclave
backed) or Android Keystore (StrongBox where available).

## Phone ↔ PC link (zero inbound ports)
- **Pairing:** the PC shows a QR code with a one-time code plus the PC's X25519 public key. The phone
  scans it and both run a Noise XX handshake (or WebRTC with DTLS key pinning). The PC user confirms
  "Pair iPhone of Sam?" on the PC.
- **Transport:** both sides connect **outbound** to a tiny relay (self-hostable) that forwards
  ciphertext only, or directly on the LAN with mDNS when on the same network. Always end-to-end
  encrypted with keys pinned at pairing.
- **Limits:** a paired phone can start tasks, view, approve and stop. It **cannot** change permission
  profiles, install anything, add providers or keys, or disable confirmations. Each device can be
  revoked on the PC. Sessions expire. Every remote approval needs biometrics.
