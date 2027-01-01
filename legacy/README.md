<p align="center">
  <img src="assets/skycraft-256.png" width="128" height="128" alt="SpeakAct icon">
</p>

<h1 align="center">SpeakAct: the full guide</h1>

<p align="center">
  <b>You speak. It acts. An AI that sees your screen, clicks and types for you on Windows. Free and open source.</b><br>
  Press <b>Ctrl+Alt</b> and say what you want, or <b>Ctrl+Space</b> to type it.
</p>

<p align="center">
  <a href="#install">Install</a> · <a href="#choose-your-model">Choose your model</a> · <a href="#use-it">Use it</a> · <a href="#safety-read-this">Safety</a> · <a href="README.fr.md">Français</a>
</p>

## What you see

- **The bar** is glass: you see the screen behind it, and its text turns light or dark to stay readable.
- **When a task starts, everything disappears** except a small drop at the bottom of the screen. It means the AI is looking at your screen. Clicks pass through it.
- **The drop opens** to ask for your permission or to give the result. If something failed, it says why and what to do.
- The bar and the drop don't appear in your screenshots or in a shared screen, and the model doesn't see them.

## Install

Double-click **Install SpeakAct** in the main folder. Or open **PowerShell** in the `legacy` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

SpeakAct does not start with Windows unless you ask: add `-AvecWindows` to the end of that command. Without it, an old startup shortcut of SpeakAct is removed.

Never paste a command that downloads a script and runs it at once: it runs whatever the server holds at that moment, unchecked. `install.ps1` only installs the files next to it. Don't install `SkyCraft-Setup.exe` from another page: it lacks our security fixes.

Installing again is how you **update** SpeakAct. It closes the old bar, and no other program. A bar older than version 1.2 can't be recognised: the installer asks you to close it, then try again.

You need 64-bit Windows 10 or 11. For a local model, a graphics card with 6 GB of memory or more is best. Without one it works, much more slowly. Otherwise, use an API key.

To build the installer from source, run `powershell -ExecutionPolicy Bypass -File installer\build.ps1`. It writes `dist\SpeakAct-Setup.exe` and its fingerprint in `dist\SHA256SUMS.txt`.

## Choose your model

Press **Ctrl+Space**, then click the **gear**.

<p align="center"><img src="../docs/images/settings.png" alt="The settings window" width="560"></p>

| Choice | What you need | Price |
|---|---|---|
| **Local model** | a graphics card is better | **free**, everything stays on your PC |
| **LM Studio** | LM Studio with a "Vision" model already downloaded | **free**, everything stays on your PC |
| **LFM3-Omni 2B**, on trial | [llama.cpp](https://github.com/ggml-org/llama.cpp) and the model `IndrasMirror/LFM3-Omni-2B-XQ-Uncensored` (Q8_0, 2.4 GB) | **free**, everything stays on your PC. It was changed to refuse almost nothing; SpeakAct's permission questions remain |
| **Ollama account**, cloud models | a free account on [ollama.com](https://ollama.com) | free within their limits |
| **OpenRouter**, API key | a key from [openrouter.ai](https://openrouter.ai) | a few cents per task, or free with a `:free` model |
| **Anthropic**, API key | a key from the Anthropic console | per token |
| **OpenAI**, API key | a key from the OpenAI platform | per token |

### Local model

Choose **Local model**. SpeakAct shows your graphics card and memory, then the models, with what your PC can handle. Click **Download**, confirm, and the model is ready.

| Model | Size | Good for |
|---|---|---|
| Gemma 4 E4B (Google) | 6.6 GB | light and fast |
| Gemma 4 12B (Google) | 7.7 GB | the best balance |
| Qwen3-VL 8B (Alibaba) | 6.2 GB | very good at reading the screen |
| Qwen 3.5 9B (Alibaba) | 6.6 GB | recent, does a bit of everything |
| Qwen3-VL 4B (Alibaba) | 3.3 GB | small graphics cards |
| Gemma 4 26B (Google) | 16 GB | more precise, big card |
| Qwen 3.5 27B (Alibaba) | 17 GB | more precise, big card |
| Qwen3-VL 32B (Alibaba) | 21 GB | the most precise on a PC |
| GPT-OSS 20B (OpenAI) | 14 GB | text only: **it can't see the screen**, not advised for clicking |

**Recommended** means it fits in your graphics card's memory. **Possible, slow** means it spills into the PC's memory. **Too heavy** means neither. The first time, SpeakAct also installs [Ollama](https://ollama.com), the open-source program that runs the models, from its official source. Models are kept in `%USERPROFILE%\.ollama\models`.

A local model is slower and less precise than a large online one. For long tasks, take the biggest your PC can handle, or use an API key.

### Ollama account

Choose **Ollama account**, sign in through the browser, then download a model from the list. These models run on Ollama's servers: your graphics card does nothing, but **the pictures of your screen go to them**.

### API key

Choose the provider, paste your **key**, choose the **model**, then **Save**. Windows encrypts the key for your account only.

| Model (OpenRouter) | Name to paste | Good for |
|---|---|---|
| DeepSeek V4.1 Flash 1214 | `deepseek/deepseek-v4.1-flash-1214` | fast and very cheap |
| Claude Sonnet 5.5 | `anthropic/claude-sonnet-5.5` | the most reliable on long tasks |
| Gemma 4 31B | `google/gemma-4-31b-it:free` | free, sees the screen |
| Nemotron 3.5 Super VL | `nvidia/nemotron-3.5-super-vl:free` | free, sees the screen |

The model must **see images**. On [openrouter.ai/models](https://openrouter.ai/models), the button next to a model's name copies its exact name.

### My ChatGPT or Claude subscription?

Not for controlling the screen. The engine refuses ChatGPT sign-in on Windows, because it can't check there who owns its sign-in files. Anthropic does not allow other apps to use a Claude subscription. The stand-in opens your normal Claude Code window, and decides with your OpenRouter key. Without a key, every question waits for you. OpenRouter receives your mission and the agent's last message, with keys hidden.

## Use it

- **Ctrl+Alt** (left Alt) turns SpeakAct on, and it listens at once. Press again to turn it off: the microphone closes, and only a small program waits for the key.
- **Ctrl+Space** opens the bar to type. Press **Enter**, then let go of the mouse.
- **Ctrl+1** video editing, **Ctrl+2** trading, **Ctrl+3** stand in for me, **Ctrl+4** explain my screen, **Ctrl+5** my phone. After 1, 2 or 3, a few words are enough. The same key again, or "normal mode", goes back.
- **Change the keys**: the gear, then "Shortcuts", or say "shortcuts".
- **Language**: SpeakAct speaks English. The gear, then the language button, switches it to French.
- **Stop everything**: **Ctrl+Space** during a task, or **Esc twice**.
- **Speed**: careful, balanced or fast, in the settings. The safety checks are the same in all three.

### Voice

- Speak normally: it stays in the conversation. "Stop" ends the task, "that's all" turns it off. After 15 minutes without a request it turns itself off; if it is standing in for you or following a trade, it only closes the microphone.
- The microphone stays open during a task, and a red ring shows it. Correct it on the way: "no, Firefox instead".
- Your voice is understood on your PC and sent nowhere. The first time, it downloads about 790 MB.
- If a video or a call is playing, start with "SpeakAct". Otherwise the video could give orders.
- It asks its questions **aloud**. Answer "yes" or "no" and add what you want: "yes, and close the window after". "Yes, but…" does not accept: it corrects first.
- Sending, paying, deleting, installing and signing in: only **Enter** accepts. A video or someone else could say "yes" for you.
- **Drawings**: say "show me where to click". It circles, points or writes on top of the screen. Your clicks pass through.

### Stand in for me in Claude Code

<p align="center"><img src="../docs/images/stand-in.png" alt="The stand-in window" width="560"></p>

Press **Ctrl+3** or say "stand in for me". Choose the project, keep the sample mission or write yours, and click **Start**. If Claude was waiting for your answer, it continues in a new window; if it is already working, SpeakAct answers its next questions. It decides with your Claude subscription.

- It accepts tests, builds, reading git, local commits, packages inside the project, and deletions after a backup kept for 7 days.
- Pushing, publishing, paying, access and every other command wait for you.
- OpenCode 2 works the same way. Click **Stop** when you are back, to give it its settings back.
- When your mission doesn't cover a question, answer on Telegram or on the PC: the first answer counts. Pushing, paying and deleting are always decided on the PC.
- "**Continue the project my-site**" reopens Claude Code in that project and turns the stand-in on for 2 hours.

### From your phone

The gear, then "My phone": connect Telegram and choose a code. Then press **Ctrl+5**, send the code, and send a voice message or a text. "Stop" ends everything. Sending, paying or deleting waits for Enter on the PC. The PC must stay on and unlocked.

### Trading

Say "trading" to connect BloFin (play money or real money), then "Bitcoin", "trade", "watch" or "my results". Every order waits for Enter. Details and results on past prices: [docs/11-TRADING.md](../docs/11-TRADING.md).

### What the bar remembers

Each task joins the current conversation: your request and how it ended. What the model writes is not kept, because a tricky web page could use it to influence the next tasks.

- **+ New** (or **Ctrl+N**) starts again with no memory. **History** reopens one of the last 10 conversations. "Erase all" deletes them, with the logs.
- **Standing instructions** in `consignes.txt` are added to every task. You can edit them.
- **The ?** opens the help and lists your local models, each with a **Delete** button.

## Edit a video

Put your clips, music and voice-over in one folder, then say: "**Edit the videos in the Holidays folder as a TikTok, cinema mood**". SpeakAct watches and listens on this PC, a strong AI writes the edit, Concat builds it, SpeakAct checks it and exports. The film arrives in `Videos\SpeakAct`, with the Concat project.

- You need [Concat](https://github.com/jub0t/Concat), FFmpeg, the voice installed and an OpenRouter key.
- OpenRouter receives small pictures from the videos, the written speech and your request. Never the videos.
- Your files never change. 40 files at most per film. SpeakAct doesn't supply the music.
- To use your own LUT, put the `.cube` file in the folder and name it.
- **Synthetic voice-over**: add "with a voice-over" to your request. Install it once with `powershell -ExecutionPolicy Bypass -File .\install-voix.ps1 -VoixOff` (about 400 MB). It speaks on this PC. Its licence asks you to say in the video's description that the voice is computer-generated, and forbids imitating someone without their permission.

## Safety: read this

- **With an API key or an Ollama account, a picture of your screen goes to the model's provider** at each step. Close what must not be seen. With a local model, pictures stay on your PC.
- It clicks and types **for real** on your main screen. Don't touch the mouse during a task: that pauses it.
- **Before each click, SpeakAct reads the button's name.** Send, Delete, Pay and Install always ask. A few apps (games, remote desktops) don't name their buttons: stay in front of the screen.
- **Cards and IBANs**: it refuses to type them, even if you ask.
- Before the first task, and each time the provider changes, a screen says who receives the pictures.
- For anything sensitive (bank, important email, work accounts), read each question before you accept.
- Give your API key a **spending limit**.
- Models make mistakes, small local ones more often. Check what it did.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\SkyCraft\` | the bar, its settings, `consignes.txt`, `conversations\` and `runs\` (task logs, kept 7 days). Windows encrypts conversations and logs for your account |
| `%APPDATA%\SkyCraft\` | API keys, encrypted for your Windows account |
| `%USERPROFILE%\.config\freefall\config.toml` | engine settings, written only if the file doesn't exist |
| `%USERPROFILE%\.ollama\models\` | downloaded local models |

## Something is wrong

- **Ctrl+Space does nothing**: another program uses it. Free it or change it in the shortcuts, then start "SpeakAct" from the Start menu.
- **It clicks in the wrong place**: with two screens, it works on the **main** one only. Move the window there.
- **It can't find my Chrome window**: open Chrome first.
- **The local model is very slow**: it is too big for your card. Take a "Recommended" one and close your games.
- **A model's download stops**: start it again, it continues where it was.

## Uninstall

**Settings > Apps > SpeakAct > Uninstall**, or from the `legacy` folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

Local models are not removed with SpeakAct: delete them first with the **?** button, then uninstall **Ollama** if nothing else uses it.

## Work on SpeakAct

```powershell
git submodule update --init                                   # fetch the engine
powershell -ExecutionPolicy Bypass -File verify.ps1           # check the repository
powershell -ExecutionPolicy Bypass -File legacy\skycraft.ps1  # start the bar (the engine must be installed)
```

## License

MIT. The notices of the open-source projects used are in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). SpeakAct is not affiliated with OpenAI, Anthropic, Google, Alibaba or Ollama.
