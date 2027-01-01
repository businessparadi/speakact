# DESIGN.md — SpeakAct

Written before the desktop app, applied first to the inherited bar. The owner's words decide; then accessibility; then
the anti-slop rules; then the leading tool of `Design Skills/`.

## Direction
- **Owner's words (2026-12-21 and 12-23):** friendly, transparent, glassmorphism, fluid glass, liquid water, "blends with
  the current screen colour and background". When a task starts, "the bar and everything disappears" and the AI works.
- **Character, in three words:** clear, liquid, calm.
- **World:** a drop of water on the screen. It has no colour of its own; it bends and borrows what is behind it.

## Signature
**The living water** (owner's choice of 2026-12-30, replaces the pointed drop). A bubble of water, calm when you are silent; your voice makes it ripple. The bar is a capsule of water. When a task starts, it leaves one small drop at the bottom of the screen.
The drop opens to ask or to answer, then closes again in the same place.

## Tokens
| Token | Value | Why |
|---|---|---|
| Ink | `#FAFAFF` on dark, `#0E101A` on light, chosen from the background | Readable on any screen |
| Contrast | aim 7:1 for text, 4.5:1 minimum for secondary text | WCAG AA, tested on 7 backgrounds |
| Tint | smallest one that reaches the contrast (16% and up) | As transparent as legible allows |
| Water | `#19C8D6` to `#0868D8`, light `#C9FFF4` | The bubble only |
| Accent | water blue `#0868D8`, border `#46A8F0`, hover `#0C7AE2` | Only the main button and the chosen option |
| Light accent | `#7ADEE8` | Icons and good news on dark glass |
| States | green done, amber question or doubt, red failed | Always with words, never colour alone |
| Type | Figtree 9 / 9.5 / 12 / 14.5 | Already bundled (OFL) |
| Shape | radius = half the height for bars, 22 to 28 for panels | A drop has no corners |
| Icon states | ready: a still, round bubble; listening: the outline ripples and rings spread with the voice; microphone open but silent: still, with a red dot; working: turning dots; needs you: ?; done: check; paused: two bars; problem: cross | Shape first, colour second |
| Sound | two rising notes when done, one for a question, two falling for a problem | Heard without looking |
| Motion | only opening, listening, working and closing move; a still image if Windows animations are off. Opening: the bubble grows in 0.55 s, waits for the microphone, then drops to the bottom in 0.38 s. Closing: 0.62 s | Calm, and reduced-motion friendly |

## Screens and states
| Screen | Empty | Working | Error | Done |
|---|---|---|---|---|
| Bar | "Que veux-tu faire ?" | hidden | hidden, the drop speaks | hidden |
| Drop | not shown | small, clicks pass through | open, says what to do next | open, model's answer |
| Settings | "Je cherche tes modèles…" | progress on the row | amber sentence | saved, closes |

## Exceptions
- The skill allows glass only over video. The owner explicitly wants glass everywhere, so glass is the material here.
- "Everything disappears" keeps one exception: the drop. Rule 16 and `docs/08` S1 require a visible sign while the
  screen is being watched.
- Settings panels always use light ink and capture their background when they open or move, not continuously.

## Not decided yet
Plan checklist, guide drawings and the Tauri components. Astryx leads those screens (Phase 2).
