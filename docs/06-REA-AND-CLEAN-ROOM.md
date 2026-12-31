# 06 — Using REA (morluto/rea) legally, and the clean-room rule

REA ("Reverse Engineer Anything", MIT) connects a coding agent to Hopper, Ghidra, IDA, and to
.NET, JavaScript and Electron inspection tools. Its own DISCLAIMER says it does **not** support
"copying proprietary software or reproducing its protected code and assets", circumventing protections,
or evading AI providers' safety measures. We follow that strictly; it also protects this project from
takedowns.

## Allowed uses in this project
1. **Verify releases match source.** `SkyCraft-Setup.exe` is a .NET assembly with the PowerShell app
   embedded as resources (`installer/build.ps1`). Use REA's .NET tooling to extract those resources from
   the released exe and diff them against `eecbfb1`. Do the same for our own releases (gate item).
2. **Audit the Freefall MSI.** List files and check the bundled Python wheels against
   `scripts/brain-lock-windows.txt` hashes.
3. **Self-audit our builds**: hunt for embedded secrets, debug endpoints, or unsigned DLLs loaded from
   writable paths (DLL hijack).
4. **Study open-source code directly.** Freefall, SkyCraft and the original Clicky (`farzaa/clicky`,
   MIT) are readable source, so no binary reverse engineering is needed.

## Not allowed
- Decompiling, patching or extracting from the ChatGPT desktop app (Skydive) or the commercial
  HeyClicky app; intercepting their network traffic to copy protocols; reusing their assets, names
  or logos.

## Clean-room feature spec (from public sources only)
Write `docs/FEATURE-SPEC-PUBLIC.md` from public pages and keep the links. Example items:
- Skydive: real-time continuous screen and voice instead of screenshot loops; you can watch each click
  and change your mind halfway; voice-driven.
- Hey Clicky: hotkey, then it looks at the screen and listens, answers out loud, and draws circles or
  arrows showing where to click; can launch limited agents.
Implement each from these descriptions plus Freefall/Clicky open source, never from their binaries.

## Setup (owner, on the PC — after reading REA's own guide)
REA's documented setup is `npx rea-agents setup`, run from a trusted folder outside the project, and
it backs up agent config first. Review the plan it shows before approving. Only get REA from its
GitHub repo, rea.tools or the `rea-agents` npm package.
