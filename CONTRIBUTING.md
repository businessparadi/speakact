# Contributing

Thank you for helping. Bug reports, fixes and translations are all welcome.

## Set up

Keep the folder path short, for example `C:\dev\speakact`: the engine does not build on long paths.

```powershell
git submodule update --init
powershell -ExecutionPolicy Bypass -File verify.ps1 -Suite securite   # quick checks
powershell -ExecutionPolicy Bypass -File verify.ps1                   # everything, about 17 minutes
powershell -STA -ExecutionPolicy Bypass -File legacy\skycraft.ps1     # start SpeakAct (needs the Freefall engine)
```

## Before you open a pull request

- Change one thing at a time, and add a test for it.
- Use a clear title: `feat:`, `fix:`, `docs:`, `test:` or `chore:`.
- Update `CHANGELOG.md`.
- Never weaken a confirmation. Sending, paying, deleting and installing always ask the person.
- Add no dependency without discussing it first. Every download is pinned and checked.
- Never put a key, a password or a private screenshot in the repository.

The reasons behind our choices are in [docs/DECISIONS.md](docs/DECISIONS.md).
