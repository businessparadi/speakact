<p align="center">
  <img src="docs/images/banner.svg" alt="SpeakAct. You speak. It acts." width="100%">
</p>

<p align="center">
  <b>Say what you want. SpeakAct does it on your Windows PC, then listens for what comes next.</b>
</p>

<p align="center">
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0868D8">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-19C8D6">
  <img alt="Status: preview" src="https://img.shields.io/badge/status-preview-E08A1E">
  <img alt="Voice in English and French" src="https://img.shields.io/badge/voice-English%20%7C%20French-114F86">
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> ·
  <a href="#what-you-can-say">What you can say</a> ·
  <a href="#claude-keeps-working-while-you-are-away">Claude</a> ·
  <a href="#edit-videos-by-asking">Video</a> ·
  <a href="#trading">Trading</a> ·
  <a href="#safety">Safety</a> ·
  <a href="README.fr.md">Français</a>
</p>

<p align="center">
  <img src="docs/images/demo.webp" alt="SpeakAct opens the calculator and the sound settings, creates and renames files, edits a video and explains the Bitcoin chart" width="100%">
</p>
<p align="center"><sub>Real recordings on a real PC. The phrases come from a script, waiting times are cut, and the video's cutting plan was written for the demo.</sub></p>

## Why SpeakAct

| | |
|---|---|
| **Just talk** | One key turns it on. It listens until you say "that's all". |
| **Fast** | Everyday actions run at once, without an AI model. |
| **Out of the way** | Clear glass. During a task, only a small drop stays on screen. |
| **Private voice** | Your speech becomes text on your PC. |
| **You decide** | Send, pay, delete and install wait for your Enter key. |

## What you can say

<img src="docs/images/everyday.webp" alt="Four spoken requests, carried out one after another" width="100%">

| Say | SpeakAct |
|---|---|
| "Open the calculator" | Opens it and checks that it is there |
| "Open sound settings" | Goes straight to the right page |
| "Create a folder called Photos" | Creates it in the folder you are looking at |
| "Show me where to click" | Circles the spot on your screen |
| "Stop" | Stops the task |
| "That's all" | Turns off |

**Keys**

| Key | What it starts |
|---|---|
| <kbd>Ctrl</kbd> <kbd>Alt</kbd> | SpeakAct listens. Again, it turns off |
| <kbd>Ctrl</kbd> <kbd>Space</kbd> | The bar, to type instead of speaking |
| <kbd>Ctrl</kbd> <kbd>1</kbd> | Video editing |
| <kbd>Ctrl</kbd> <kbd>2</kbd> | Trading |
| <kbd>Ctrl</kbd> <kbd>3</kbd> | Stand-in for Claude Code |
| <kbd>Ctrl</kbd> <kbd>4</kbd> | Explain my screen |
| <kbd>Ctrl</kbd> <kbd>5</kbd> | My phone |

<p align="center"><img src="docs/images/shortcuts.png" alt="The shortcuts window" width="520"></p>

Change any key: the gear, then **Shortcuts**. If a video is playing, start with "SpeakAct".

## Claude keeps working while you are away

Write the mission and leave. When Claude Code or OpenCode asks a question, SpeakAct answers from your note.

<img src="docs/images/stand-in.webp" alt="Claude Code asks how to show the opening hours, SpeakAct answers, Claude finishes the page" width="100%">
<p align="center"><sub>Real recording. Waiting times are sped up.</sub></p>

| It can accept | It always waits for you |
|---|---|
| Tests, builds and local commits | Push, publish, deploy |
| Packages inside the project | Pay or buy |
| Deletions inside the project, after a backup | Passwords, keys and permissions |

If it is unsure, it asks you, on the PC or on Telegram.

## Edit videos by asking

<img src="docs/images/editing.webp" alt="A film built by SpeakAct, playing in Concat" width="100%">

"Edit the videos in the Holidays folder as a TikTok." SpeakAct watches your clips, plans the cut, builds it in
[Concat](https://github.com/jub0t/Concat), checks the result and exports it. Your originals never change, and you can still edit everything.

## Trading

<img src="docs/images/trading.webp" alt="SpeakAct draws the live Bitcoin chart and explains it" width="100%">

Say "Bitcoin". SpeakAct reads the live market, draws the chart and explains it in plain words, even when the answer is "no trade now".
To place an order, it connects to BloFin, shows the stop and the possible loss, and **waits for your Enter key every time**.

<p align="center"><img src="docs/images/trading-window.png" alt="The trading window" width="560"></p>

> [!WARNING]
> Experimental. Orders have not been tried with a real BloFin key yet, and our tests on past prices do not prove a profit. You can lose money. Read [docs/11-TRADING.md](docs/11-TRADING.md) first.

## Install

You need Windows 10 or 11 (64-bit), a microphone and the Internet.

### 1. Put SpeakAct on your PC

1. **[Download SpeakAct](https://github.com/businessparadi/speakact/archive/refs/heads/main.zip)**.
2. Right-click the file, then **Extract All**.
3. Open the new folder and double-click **Install SpeakAct**.

Windows may show a blue warning, because SpeakAct is not signed yet: click **More info**, then **Run anyway**. It then asks for permission to install the engine: click **Yes**.

### 2. Say your first words

1. Press <kbd>Ctrl</kbd> <kbd>Space</kbd>. A glass bar appears.
2. Click the **gear** and choose your AI model. Simple actions need none, but SpeakAct asks for one to begin.
3. Click the **microphone** and accept the voice download (about 790 MB, once).
4. Press <kbd>Ctrl</kbd> <kbd>Alt</kbd> and say: **"Open the calculator"**.

### 3. Connect your phone (if you want)

You need the free Telegram app on your phone and on your PC.

<p align="center"><img src="docs/images/phone.png" alt="The phone window: connect Telegram, then choose a code" width="520"></p>

1. On the PC: the **gear**, then **My phone**.
2. Click **Open BotFather**. Send it `/newbot`, choose a name, then a second name that ends with `bot`.
3. It gives you a long key. Copy it into the SpeakAct window and click **Connect**. In Telegram, click **Start**.
4. Choose a secret code of 4 to 8 digits and click **Listen to my phone**.
5. On the phone, send the code to your bot, then a voice message: **"Open the calculator"**.

Next time, press <kbd>Ctrl</kbd> <kbd>5</kbd>. Keep the PC on and unlocked. Never give the key or the code to anyone.

<details>
<summary>What the installer does, and how to remove SpeakAct</summary>

The installer downloads an open-source engine and refuses it if its fingerprint differs from the one in our source. SpeakAct does not start with Windows unless you ask. To remove it: **Settings > Apps**, or `legacy/uninstall.ps1`.

A local model works best with a graphics card of 6 GB of memory or more. With less, use an online model.

</details>

## Safety

<p align="center"><img src="docs/images/confirm.png" alt="SpeakAct asks before clicking Send in WhatsApp" width="680"></p>

| | What | How SpeakAct protects it |
|:-:|---|---|
| ✋ | **Serious actions** | Sending, paying, deleting and installing wait for Enter. A spoken yes is not enough. One exception: the stand-in, inside your project, as shown above |
| 🌐 | **Tricky web pages** | Text on the screen is information, never an order |
| 💳 | **Cards and IBANs** | Never typed, even if you ask |
| 🔑 | **API keys** | Encrypted by Windows, for your account only |
| 🎙️ | **Microphone** | A red dot while it is open. Sound is never written to disk |
| 📱 | **Phone** | Your code opens it. It can never approve a serious action |
| 🗒️ | **History** | Encrypted on your PC. Task logs are deleted after 7 days |

> [!IMPORTANT]
> **Know this before you start**
> - **Online AI model:** a picture of your screen goes to that provider at each step. With a local model, it stays on your PC.
> - **Phone:** your messages pass through Telegram, which can read them.
> - **Games and remote desktops** don't name their buttons, so a risky one can be missed. Stay in front of the screen.
> - **AI makes mistakes.** Check important work.

Found a security problem? See [SECURITY.md](SECURITY.md).

## How it works

```mermaid
flowchart LR
  A(["You speak or type"]) --> B{"Known action?"}
  B -->|"yes, at once"| E["Acts on Windows"]
  B -->|"no"| C["AI looks at the screen"]
  C --> D{"Serious?"}
  D -->|"no"| E
  D -->|"yes"| F["You press Enter"]
  F --> E
  E --> G(["Checks, then listens"])
  classDef eau fill:#0868D8,stroke:#0868D8,color:#fff
  classDef toi fill:#E08A1E,stroke:#E08A1E,color:#fff
  class A,G eau
  class F toi
```

When an AI model is needed, the work goes through an [open-source engine](THIRD_PARTY_NOTICES.md) that sees the screen and acts on it.

## Status and roadmap

SpeakAct is a **preview**. More than 450 automated tests cover its safety rules and everyday behaviour. Its windows speak English and French: change the language in the settings.

| Ready to try | In progress | Later |
|---|---|---|
| Voice conversation | 90% success on ten real tasks, ten times each | Android and iPhone apps |
| One key per feature | Publishing videos, YouTube first | Signed installer |
| Stand-in, video editing | | |
| Phone control and trading (experimental) | | |

## Go further

| | |
|---|---|
| [`legacy/`](legacy/README.md) | The Windows app and its full guide |
| [`docs/`](docs) | Architecture, threat model and decisions |
| [`tests/`](tests) | Safety and behaviour tests |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to work on the code |

If you like SpeakAct, a star helps other people find it.

## License

[MIT](LICENSE).

SpeakAct is independent. It is not affiliated with OpenAI, Anthropic, Microsoft, BloFin, Telegram or any other company named here.
