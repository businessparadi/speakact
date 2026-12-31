<p align="center">
  <img src="docs/images/banner.svg" alt="SpeakAct. You speak. It acts." width="100%">
</p>

<p align="center">
  <b>Press F8, say what you want, and SpeakAct does it on your Windows PC.</b><br>
  It sees your screen, clicks, types, checks the result, then listens for what comes next.
</p>

<p align="center">
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0868D8">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-19C8D6">
  <img alt="Status: preview" src="https://img.shields.io/badge/status-preview-E08A1E">
  <img alt="Voice in English and French" src="https://img.shields.io/badge/voice-English%20%7C%20French-114F86">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-you-can-say">What you can say</a> ·
  <a href="#safety">Safety</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="README.fr.md">Français</a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" alt="A water bubble opens, listens to a request, works, reports that it is done, then closes" width="760">
</p>
<p align="center"><sub>Illustration made with SpeakAct's real interface, drawn on a plain background. The timing is shortened.</sub></p>

## Why SpeakAct

- **It stays in the conversation.** One key turns it on. You keep talking until you say "that's all".
- **It gets out of the way.** The interface is clear glass. When a task starts, everything disappears except a small drop.
- **Your voice stays on your PC.** Speech is understood locally, in English and French.
- **You choose the brain.** Use a free local model, an Ollama account, or your own OpenRouter, Anthropic or OpenAI key.
- **It asks before what matters.** Sending, paying, deleting and installing wait for your Enter key.

## What you can say

| You do or say | What happens |
|---|---|
| **F8** | SpeakAct opens and listens. F8 again turns it off |
| "Open Notepad and write hello" | It does it, then waits for the next request |
| "Show me where to click" | It circles the spot on your screen |
| "Stop" | It stops the task |
| "Robot" | It stands in for you in Claude Code or OpenCode |
| "Bitcoin" | It reads the chart and explains it |
| "That's all" | It turns off. It also turns off after 15 minutes without a request |

If a video is playing, start with "SpeakAct", so the video can't give orders. Prefer typing? Press **Ctrl+Space**.

<p align="center"><img src="docs/images/bar.png" alt="The SpeakAct bar, in clear glass" width="760"></p>

## It can keep a coding project moving

Leave Claude Code or OpenCode working and step away. SpeakAct reads the agent's questions and answers them from the
mission you wrote. It accepts tests, builds, local commits and package installs inside the project. Deleted files are
backed up first, with an Undo button.

Pushing, publishing, paying and anything about access always wait for you. It can message you on Telegram when the agent
needs you.

<p align="center"><img src="docs/images/stand-in.png" alt="The stand-in window: project, mission, duration" width="680"></p>

## It can edit videos and help you trade

- **Video:** "Edit the videos in the Holidays folder as a TikTok." SpeakAct plans the cut, builds it in
  [Concat](https://github.com/jub0t/Concat), checks it and exports it. Your originals are never changed.
- **Trading (experimental):** it reads the market, sizes the position, and shows the stop and the possible loss before
  you decide. It connects to BloFin, in demo or real mode, and **every order waits for Enter**. It has not been tried with
  a real BloFin key yet, and our tests on past prices do not prove a profit. You can lose money. Read
  [docs/11-TRADING.md](docs/11-TRADING.md) first.

<p align="center"><img src="docs/images/trade.png" alt="A demo order, with its stop, its target and the money at risk" width="680"></p>

## Install

You need 64-bit Windows 10 or 11. For a local model, a graphics card with 6 GB of memory or more is best. Otherwise, use an
API key.

1. On this page, click **Code**, then **Download ZIP**, and unzip it.
2. Open PowerShell in the `legacy` folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. Press **F8**. The first time, the bar opens: choose your AI model with the gear, then click the microphone to download the
   voice model (about 790 MB). After that, F8 listens at once.

The installer downloads the Freefall engine and refuses it if its fingerprint differs from the one written in our source.
SpeakAct does not start with Windows unless you ask for it. To remove it, use **Settings > Apps** or `uninstall.ps1`.

## Safety

An agent that controls a real mouse needs real limits.

<p align="center"><img src="docs/images/confirm.png" alt="SpeakAct asks before clicking Send in WhatsApp" width="680"></p>

| Risk | What SpeakAct does |
|---|---|
| Sending, paying, deleting, installing | Asks every time. A spoken yes is not enough: you press Enter. One exception: the stand-in may install packages in your project, and delete files there after a backup |
| A web page that tries to give orders | Text on the screen is treated as information, never as instructions |
| Card numbers and IBANs | Refuses to type them, even if you ask |
| API keys | Encrypted by Windows for your account only |
| History and logs | Encrypted on your PC. Task logs are deleted after 7 days |
| Microphone | A red dot shows when it is open. Sound is never written to disk |

**Know this before you start:**

- With an online model, a picture of your screen goes to that provider at each step. With a local model, it stays on your PC.
- A few apps, such as games and remote desktops, don't name their buttons, so SpeakAct can miss a risky one. Stay in front
  of the screen for anything sensitive.
- AI models make mistakes. Check important work.

Found a security problem? See [SECURITY.md](SECURITY.md).

## How it works

```mermaid
flowchart LR
  Y[You: voice or text] --> B[SpeakAct bar]
  B --> R{Known action?}
  R -->|yes| A[Windows action]
  R -->|no| M[AI model looks at the screen]
  M --> G[Safety gate]
  G -->|ordinary| A
  G -->|risky| Q[You press Enter]
  Q --> A
  A --> C[Check the result]
  C --> B
```

Simple actions, such as opening an app, run at once without an AI model. The rest goes through
[Freefall](https://github.com/walidboulanouar/freefall), an open-source engine that sees the screen and acts on it.

## Status and roadmap

SpeakAct is a **preview**. More than 450 automated tests cover its safety rules and everyday behaviour. It is not signed
yet, so Windows may show a warning, and its interface is in French for now.

- [x] Voice conversation, one-key start, clear glass interface
- [x] Stand-in for Claude Code and OpenCode
- [x] Video editing with Concat
- [x] Market analysis and protected orders (experimental)
- [ ] 90% success on our ten real tasks, repeated ten times
- [ ] Prepare and publish videos and posts, YouTube first
- [ ] Interface in English
- [ ] Android and iPhone apps

## Go further

| Folder | Content |
|---|---|
| [`legacy/`](legacy/README.md) | The Windows app and its full guide, in French |
| [`docs/`](docs) | Architecture, threat model, decisions and roadmap |
| [`tests/`](tests) | Safety and behaviour tests |

To work on the code, read [CONTRIBUTING.md](CONTRIBUTING.md). If you like SpeakAct, a star helps other people find it.

## Credits and license

[MIT](LICENSE). SpeakAct is built on [SkyCraft](https://github.com/AlanECE/skycraft) by AlanECE and
[Freefall](https://github.com/walidboulanouar/freefall) by Walid Boulanouar, both MIT. Every credit is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

SpeakAct is independent. It is not affiliated with OpenAI, Anthropic, Microsoft, BloFin or any other company named here.
