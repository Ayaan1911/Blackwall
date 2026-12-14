# Changelog

## Unreleased

- Added classic ESP32 Phase 0/1 scaffold: serial heartbeat, targeted I2C probe
  and optional SSD1306 display test.
- Added pinned dependencies, upstream notices and a targeted reuse audit.
- Added phased roadmap, bench guide, hardware gates and verification ledger.
- Added Windows project-local tool helper and GitHub compile workflow.
- Verified all three smoke environments compile in GitHub Actions run 1 for
  firmware commit `66eb619a471bdb729c21b272606fe40e65e12f6b`; hardware tests remain pending.

Hardware identity/4 MB flash were confirmed from owner-run esptool output.
Compile, upload and bench results are separate; no phase-complete release is declared.
