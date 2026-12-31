# Security

SpeakAct controls a real mouse and keyboard, so we take security reports seriously.

## Report a problem

Please don't open a public issue. On this repository, open the **Security** tab and choose **Report a vulnerability**. Say
what you did, what happened and which version you used. Never include passwords, API keys or private screenshots.

Only the latest version on `main` is supported during the preview.

## Most useful reports

- An action that sends, pays, deletes or installs without asking.
- Text on a page or a voice in a video that gives SpeakAct an order.
- A password, card number or key that is typed, saved or sent.
- A way to run a file that the installer did not check.

The full picture is in the [threat model](docs/03-THREAT-MODEL.md) and the [audit](docs/01-AUDIT-FINDINGS.md).
