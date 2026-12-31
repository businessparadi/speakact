# Raccourcis vers verify.ps1, qui fonctionne aussi sans make.
VERIFY := powershell -NoProfile -ExecutionPolicy Bypass -File verify.ps1

.PHONY: test test-security

test:
	$(VERIFY) -Suite tout

test-security:
	$(VERIFY) -Suite securite
