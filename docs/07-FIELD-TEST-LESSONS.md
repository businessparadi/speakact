# 07 — Lessons from a public field test of Freefall vs Skydive

Source: Jack Roberts, "Someone Cloned ChatGPT Skydive… So I Tested It", YouTube `iX0Aly05eNs`,
published 2026-12-18, 11:37 long. Read from the video's transcript on 2026-12-19. Timestamps below
are in the video. Tested on a Mac with Freefall 0.3.x, mostly through ChatGPT sign-in, plus a note on
running locally with Ollama.

## What worked (keep and amplify)
| # | Observation | Time | What we do with it |
|---|---|---|---|
| W1 | Choice of brain: API key, ChatGPT sign-in, or local model | 1:58–2:15 | Keep; model setup is fully in-app (SkyCraft picker), with no need to ask another AI to edit configs (10:16) |
| W2 | Local speech: **Parakeet V3 was the fastest** local speech-to-text the reviewer tried | 2:32 | Default local STT = Parakeet V3; Whisper as fallback for languages it lacks (French check) |
| W3 | **Background mode** works without taking over the screen; **Drive mode** (real mouse and keyboard) is a separate opt-in under Safety | 2:47–3:03 | Adopt as our default: Background / Guide first, Drive explicitly enabled per app |
| W4 | Side panel shows the current command and how long it takes | 7:33 | Keep, as a live timeline with per-step timing |
| W5 | **Guide mode** circles and highlights without clicking (about 15 s for a full-page highlight) | 8:20–8:53 | Core feature (Hey Clicky parity). Target: first drawing in ≤ 5 s |
| W6 | "Find the settings page" worked quickly; finding things and helping with forms is the strongest use case | 9:01–9:16 | Make "Find / Show me" a first-class quick action |
| W7 | Shines on **local desktop apps** (Premiere, Blender) at $0 with local models | 11:03–11:17 | Position on desktop apps plus privacy; add app packs (below) |

## What failed (must fix)
| # | Failure | Time | Root cause (likely) | Fix in our build | Acceptance test |
|---|---|---|---|---|---|
| L1 | Noticeably **slower than Skydive** | 6:51, 10:47 | Screenshot/plan loop, slow model turns | Live frame stream, a small fast "act" model plus a larger planner, speculative pre-fetch of the accessibility tree, local Parakeet STT | Median time to first action ≤ 2.0 s (cloud) / ≤ 4 s (local 8B); measured in CI on the bench |
| L2 | **Compound tasks fail**; simple commands work better | 7:00–7:16 | No explicit decomposition or sub-goal checks | Planner splits the task into sub-goals, shows them (plan preview), verifies each on screen before moving on | "Find the most-viewed of my last 9 videos and open it" class: ≥ 80% on a 30-task compound bench |
| L3 | **Double-click did not happen** | 7:25–7:43 | Missing or flaky double-click primitive and timing | Native double-click through UIA `Invoke` where possible, else `SendInput` with system double-click time and same coordinates; verify the outcome | Double-click fixtures (Explorer, desktop icons, YouTube tile, Win32 list): 100% |
| L4 | Typed `notion.com` in the address bar but **didn't press Enter** | 8:05 | Action marked done without checking the effect | **Post-condition check**: every action declares an expected effect (URL changed, window opened, value set) and is retried or escalated if not met | URL-entry fixture: navigates in 100% of 50 runs |
| L5 | **Clicking inconsistent across apps** | 9:16–9:25 | Pixel clicks where element actions exist; app-specific quirks | Action lanes (below), with UIA element actions before pixels; per-app adapters | Cross-app click bench (Chrome, Edge, Office, Explorer, Settings, Premiere, Blender): ≥ 95% |
| L6 | **Blender task ran too long and failed after 10 turns** | 8:13 | Fixed turn cap, no progress detection, no app knowledge | Adaptive turn budget tied to measured progress; stall detection (same screen 3×) asks the human; signed **app packs** with shortcuts and UI maps for Blender, Premiere, Office | Blender "add a cube, scale 2×, render" passes within budget ≥ 80% |
| L7 | **"Permission hungry"**: too many confirmations on bigger tasks | 7:00 | Per-step prompts for low-risk steps | **Plan approval**: approve the whole plan once; only truly high-risk steps (send, pay, delete, credentials, install) ask again. Show a risk badge per step. *Never* an off switch | ≤ 1 prompt for low-risk 10-step tasks; high-risk steps still 100% confirm (security test) |
| L8 | For web tasks, **native browser use in Claude/ChatGPT was often quicker** | 10:55 | Pixel driving of web pages | **Browser lane**: drive Edge/Chrome through the DevTools protocol over a pipe in a dedicated agent profile (DOM-level, fast, exact) | Web bench 2× faster than pixel lane at the same or better success |
| L9 | Install by "drop the repo into Codex and say install"; reviewer adds "ask your AI to check it's safe first" | 1:18–1:34 | No trusted installer | Signed one-click installer plus winget; docs warn against agent installs from unverified repos | Covered by release gate |

## What the Skydive "gold standard" showed (to match)
| # | Capability | Time | Our design |
|---|---|---|---|
| G1 | Combines **MCP tool calls** (Higgsfield image/video generation) with screen control in one task | 3:48–5:34 | **MCP lane** with allowlisted, pinned MCP servers. Prefer an API/MCP action over clicking when one exists |
| G2 | **Interject by voice mid-task** ("one with tongue out", "fix that cut") and it adapts | 4:43, 5:59 | Full-duplex voice; interjections amend the plan without restarting; the intent lock updates only from the human's voice |
| G3 | Multi-app pipeline (Blender → image → video → Premiere) with no hands on keyboard | 3:31–6:07 | Sub-goal planner plus app packs plus MCP lane; a checkpoint after each app |
| G4 | Skydive limits: price, few hours of ultra-fast mode a week, **no Windows, not in EU** | 0:55–1:10, 10:31 | Our edge: Windows-first, EU-available, local and free, with optional cloud |

## New architecture element: action lanes (best lane first)
1. **MCP / API lane**: structured tool calls (allowlisted servers only).
2. **Browser lane**: DevTools protocol over a pipe (never a TCP debug port), in a dedicated profile
   with no saved passwords or cards.
3. **UIA element lane**: Invoke / Value / Toggle patterns (Freefall Background mode).
4. **Pixel lane**: SendInput (Freefall Drive mode), only when 1–3 can't do it, and only if Drive is
   enabled for that app.
Every lane passes through the same policy layer and post-condition checks.
