# Virtual Fashion Studio V1 candidate

## Deployment

On the Intel N150 homelab, clone the repository, run `docker compose up -d --build --wait` and inspect `docker compose ps`. The default port binds to loopback. From Chromebook use an SSH tunnel (`ssh -N -L 8080:127.0.0.1:8080 user@homelab`) and open http://127.0.0.1:8080/models. Do not expose the unauthenticated browser UI publicly. The Compose memory limit is 2 GiB; measure actual peak usage before increasing it.

## Release gates

- [ ] Latest CI passes including full model-to-social smoke test.
- [ ] Browser walkthrough including upload, review, template save/reload and rendering.
- [ ] Verify real backup and offline restore on disposable volume.
- [ ] Measure N150 memory, render latency and disk use with representative 12 MP references.
- [ ] Register six pilot identities and review commercial rights and reference consistency.
- [ ] Confirm rejection policy for previously saved templates; existing templates are not automatically revoked.
- [ ] Verify separate asset files and configuration backups.
- [ ] Record tested commit and release decision.

Do not mark V1 production-ready until gates are satisfied. No external AI provider is required for rendering. Model generation rights remain an operator responsibility.
