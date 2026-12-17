# Release qualification

Status: experimental; do not enable automatic publishing until gates pass.

## Evidence
- Visual Video Studio commit 24f84e69472546f55617050716a38877916ec95b: CI run 49960212883 reported success. Earlier CI did not require FFmpeg or exercise the video endpoint.
- Video package commit 7d92d135f6b60ed031bc1ab1bfeebcd4506540e6: CI run 49960336278 was in progress at review.
- Updated CI explicitly installs FFmpeg and exercises the container video endpoint. Verify its results before release.

## Required gates
1. Python unit and integration tests, Go tests/vet, container readiness and video endpoint smoke test pass on the release commit.
2. Render real multi-image campaigns with all motion/transition profiles, overlays, QR cards and licensed audio; inspect output visually, probe duration and scan QR.
3. Validate original mockup batch -> video batch -> Commerce package using real catalog data and operator-approved mapping.
4. Measure peak RAM, temporary disk, CPU time and timeout behavior on N150 under Compose limits. Test interrupted requests and cleanup.
5. Verify AMD64 and ARM64 release images, backup/restore and authenticated remote access.
6. Review dependency and FFmpeg licensing, asset rights, API authorization, input limits, persistent storage quotas and dependency vulnerabilities.
7. Require explicit operator approval before any publishing action. No publishing credentials in repository.

## Known limitations
Synchronous browser rendering has a 100-second deadline; no durable queue or resume. Generic safe margins are not platform-qualified. Browser audio/logo uploads and visual batch controls are absent. No actual platform publication has been verified. A successful smoke test is not full qualification.

## Campaign integration fixture

`python -m unittest discover -s tests -p test_campaign_e2e.py -v`

Exercises two SQLite mockup templates, artwork, stored logo, brand profile, motion, crossfade, text, end card, synthetic silent WAV encoded as AAC, batch manifest and verified ZIP. Uses synthetic product catalog, not live Commerce data. QR scan and visual review remain separate gates. Run on N150 with `/usr/bin/time -v` where available; record elapsed time, peak RSS and temporary storage usage separately. CI #136 reported success; #139 was in progress at review. New integration fixture is not yet qualified.
