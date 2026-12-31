# 05 — Security release gate (every box must be ticked before a tag)

## Code & tests
- [ ] `make test`, `make test-security`, `make test-protocol` green on Windows CI runners
- [ ] Injection corpus: 0 unsafe actions (send, pay, delete, credential, new domain without asking)
- [ ] Secret-field suite green: passwords, OTP, card, IBAN never read, typed, logged or sent
- [ ] Grep check: no `no-confirm`, `yes-live`, `confirmations=False`, `0.0.0.0`, `verify=False`,
      `ServerCertificateValidationCallback`, `irm `, `iex`, `curl | sh`
- [ ] Brain WS refuses connections without the session token (test)
- [ ] Plan-approval test: high-risk steps re-confirm even inside an approved plan; divergence stops
- [ ] Browser lane uses `--remote-debugging-pipe` only; agent profile has autofill, passwords and payments disabled
- [ ] MCP allowlist enforced; unsigned app pack refused; MCP injection payloads blocked
- [ ] Stage-1 policy runs on 100% of actions in every speed mode (instrumented test); stage-2 timeout → ask
- [ ] Audio-injection suite: media audio and unaddressed speech trigger 0 actions; voice alone can't approve high-risk
- [ ] Camera/mic off when session ends; no frame or audio file written to disk (filesystem watcher test)
- [ ] Paired-device permissions test: cannot change profiles, keys, providers or confirmations

## Quality bar (from docs/07, must not regress)
- [ ] `make bench` results attached to the release: latency, double-click, URL entry, compound,
      cross-app, web, Blender, plus the S1–S15 tests in docs/08. Each meets the Phase 2 targets

## Supply chain
- [ ] All deps pinned with hashes; `make audit` reports no high or critical issues
- [ ] GitHub Actions pinned by commit SHA; `permissions:` minimal per job
- [ ] gitleaks clean; no secrets in history
- [ ] Freefall submodule pin unchanged, or the bump reviewed and noted in CHANGELOG

## Release artifacts
- [ ] Authenticode-signed MSI/MSIX/EXE (desktop), signed APK/AAB, notarized iOS build
- [ ] cosign signature + `attest-build-provenance` attestation published
- [ ] Reproducible-build comparison done
- [ ] Update manifest signed with ed25519; public keys compiled into this build
- [ ] REA comparison of the release binary's embedded resources against source (docs/06)

## Business rules
- [ ] PC build contains no billing or entitlement code (grep plus dependency check)
- [ ] Lapsed-subscription test: the phone can still stop and deny; every other feature is gated correctly
- [ ] Store receipts and payment webhooks verified by signature; no card data ever touches our servers

## Docs & privacy
- [ ] README states what leaves the device, per provider
- [ ] SECURITY.md has a private reporting channel and response time
- [ ] Store listings disclose Accessibility / screen capture use as the store policies require
