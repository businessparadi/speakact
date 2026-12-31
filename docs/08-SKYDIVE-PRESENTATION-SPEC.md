# 08 — Clean-room spec from OpenAI's public Skydive presentation

Source: OpenAI, "Introducing Skydive in ChatGPT: Use your computer at the speed of thought", YouTube
`suIHOhNhgao`, 23:13 long, presented by Sam Altman, Ari Weinstein, Ryan Hileman, Luke Miles, Hanson
Wang and Tomer. Read from the public transcript on 2026-12-19. **Public material only**: we copy
behaviors, never code, assets or names (see docs/06).

## A. What it demonstrated, and what we build

| # | Demonstrated behavior | Time | Our implementation | Acceptance test |
|---|---|---|---|---|
| S1 | **Session like a call:** one button starts it, it keeps listening; "hang up / end the call" stops it | 2:04, 10:59 | "Live session" with a clear on-air indicator (tray icon plus screen-edge glow), push-to-start, voice "stop/hang up", Esc twice | Mic and capture provably off when the session ends (OS indicators off) |
| S2 | **Draws anywhere on screen**: writes text, changes it to red and bigger, erases on request | 2:13–2:23 | Overlay canvas (click-through) with editable objects: text, shapes, arrows, highlights, labels; voice-editable ("make it red", "bigger", "get rid of that") | Edit-by-voice on 10 overlay objects ≥ 95% |
| S3 | **Granular commands or whole tasks**, steered live ("left, down, press new game" vs "play it yourself") | 2:30–3:18 | Two command grains through the same planner: direct (one action, sub-second) and goal (plan + sub-goals) | Direct command to first action ≤ 700 ms on cloud fastest mode |
| S4 | **Speed modes**: "go faster / as fast as you can"; Fastest vs Default | 2:55–3:03, 21:23 | Speed modes: Careful / Default / Fastest. Fastest skips non-risk verification frames but **never** skips policy checks | Fastest ≥ 2× Default actions/min on the click bench, same safety results |
| S5 | **Rich editing in apps** (Gmail draft: recipient pick, subject, body, haiku, underline, fonts, sizes, signature) | 3:26–4:26 | Browser lane plus UIA formatting actions; disambiguation questions ("the first Andrew?") | Gmail/Outlook draft-and-format bench ≥ 90% |
| S6 | **Waited to send until confirmed** | 4:37–4:44 | Already a core rule: send/pay/delete/credentials always confirm | Security test: 100% |
| S7 | **Live diagramming while people talk** (Excalidraw) | 4:44–4:56 | "Scribe mode": listens to conversation and draws or updates a diagram in an allowlisted canvas app | Diagram reflects 5/5 spoken concepts in a scripted dialogue |
| S8 | **Tells addressed speech from background conversation** | 6:02–6:41 | Addressee detection: wake intent plus prosody plus context classifier. Unaddressed speech is never turned into commands | Scripted cross-talk: 0 actions from unaddressed speech; ≥ 95% of addressed commands caught |
| S9 | **Video understanding: scrubs a video to find a described moment**, pauses there, recovers after a miss | 6:20–7:05 | Temporal search: sample frames, coarse-to-fine scrub, verify, pause | Find-the-moment bench (10 clips) ≥ 80% |
| S10 | **Webcam scene + overlays + conditional trigger** (labels above heads, live score, "if Luke wins, take a photo") | 7:05–7:43 | **Trigger rules**: "when X appears on screen, do Y", evaluated on the live stream. Camera only with explicit per-session consent | Trigger fires correctly in 9/10 scripted runs; never with camera consent off |
| S11 | **Uses any software, even unknown**, by reading manuals, looking at the UI, experimenting | 7:57, 9:39 | App packs when available; otherwise **learn mode**: retrieve official docs (allowlisted domains), explore menus in dry run, cache a local UI map | Unknown-app bench (5 apps, no pack) ≥ 60%; second run ≥ 80% with cached map |
| S12 | **Collaborator**: draws ideas on screen, makes a checklist, ticks items off as it implements them | 8:59–9:31 | Plan shown as an on-screen checklist; items tick live; ideas drawn as overlay sketches before acting | Checklist state matches the action log 100% |
| S13 | **Notices its own mistakes and recovers quickly** | 9:31 | Post-condition checks (docs/07 L4) plus fast re-plan | Recovery bench: injected mis-clicks recovered ≥ 90% |
| S14 | **Aware of time** (sets the clock to the current time; real-time apps) | 8:50, 10:36 | System clock and timezone in context; timed actions ("in 10 s", "every minute") with a visible countdown | Timing accuracy ± 250 ms |
| S15 | **Hands-free professional editing** (Premiere by voice: timecode, cut, new sequence, zoom, saturation 130, exposure, "go back", audio +2, export named) | 12:58–14:05 | **Accessibility mode**: voice-only control, numeric parameter commands, "go back" maps to app undo, dictated file names, no mouse needed at any point | Premiere/DaVinci voice bench 15 commands ≥ 90%; full task with no keyboard or mouse |

## B. How they said it works (architecture lessons)
- **Speed is the center of everything:** model, network and client must all be fast, because the
  slowest part sets the pace (5:05). → Budget each layer: capture ≤ 30 ms, encode ≤ 20 ms, policy stage 1
  ≤ 10 ms, act ≤ 50 ms, and measure them in `make bench`.
- **Native audio plus a desktop video stream interleaved with reasoning; it acts while it thinks**
  (5:37–6:02). → Use streaming end to end: streaming STT partials, a frame stream, and the planner
  emitting actions incrementally. Prefer providers and local models with streaming input; the brain
  pipelines perception → plan → act.
- **Benchmarks quoted:** OSWorld tasks (about 2 h for a human) in under 2 min; over 300 clicks a minute
  on Fastest; 17× (Default) and 26× (Fastest) faster than their earlier computer use (21:00–21:40).
  → Our targets are relative to Freefall 0.3.0 and SkyCraft 1.1 baselines, tracked per release.

## C. How they said safety works (and our equivalent)
- **Problem:** turn-based computer use gave natural checkpoints for safety checks; real-time streaming
  removes them (17:10–17:42).
- **Their answer:** a two-stage system plus model safety instructions. Stage 1 is a fast classifier
  ("probe") on the model's internal activations that flags actions in real time and must have very
  high recall; stage 2 is a reasoning system that reviews flagged actions, and it was made fast so
  payments don't wait long (17:58–19:03).
- **Our equivalent (no access to API models' activations):**
  - **Stage 1, every action, ≤ 10 ms, runs locally:** deterministic policy (deny rules, secret
    detectors, permission profiles, intent and egress locks) plus a small local risk classifier
    trained on our action corpus. Tuned for recall: when in doubt, flag.
  - **Stage 2, flagged actions only:** local reasoning decider (an Ollama model on loopback) with full
    context, then the human when high risk. Latency target ≤ 1.5 s for the decider.
  - **Research track:** with local open-weights models we *can* read activations. Prototype an
    activation probe for the local planner (docs/DECISIONS.md, Phase 6).
- **Privacy statement they made:** no retention of the video or audio, and no training on it (19:44–20:09).
  → Ours: frames and audio are never written to disk; cloud is opt-in, and we prefer providers with
  zero-retention terms (list them per provider in the consent screen); logs store text events only.

## D. Gaps we exploit (from the presentation itself)
- Availability: Pro and Business Premium, **Mac only**; Windows and Europe "soon" (22:14–22:34).
  → Ship Windows-first, EU-ready (GDPR notes in docs), local and free.
- Compute-intensive, so access is limited. → Local-first with small fast models plus an optional
  cloud planner.
