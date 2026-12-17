# Deployment (experimental)

Use Docker Compose on the private homelab first. The default port is loopback only; use an SSH tunnel from a Chromebook. Do not expose the browser API publicly. A Caddy reverse proxy must enforce authentication and TLS for the entire browser service; the separate integration API also requires its bearer token.

```sh
docker compose up -d --build --wait
curl -f http://127.0.0.1:8080/healthz
curl -f http://127.0.0.1:8080/readyz
```

Readiness checks writable data storage and Python availability, not a complete render or SQLite integrity. Compose limits memory to 2 GiB and temporary storage to 256 MiB.

## Backup and restore

Stop the service before copying the complete data directory, including SQLite sidecars. Use a private backup directory and keep checksums separately.

```sh
umask 077
mkdir -p backups
docker compose stop studio
docker compose cp studio:/data/. ./backups/
docker compose start studio
```

Use a fresh empty backup directory for every backup; never merge snapshots. Check the copy exit status before accepting it. Verify checksums and SQLite integrity offline. Restore only into a fresh isolated volume with matching runtime ownership, then test library reads and rendering. Never overwrite the live volume during rehearsal. Preserve the old volume and image digest for rollback. Back up configuration and secrets separately.

## Ploos Deploy

The example manifest follows the documented multi-service schema but deliberately contains invalid image placeholders. Replace them with a real release tag and registry digest after qualification. The release workflow builds AMD64 and ARM64 images when a version tag is pushed. No tag has been created by this change. Verify both architectures and registry access before use.

The current manifest is a planning scaffold, not an executable production release: health probe compatibility, environment secrets, tmpfs, resource limits, read-only root and private ingress must be qualified against the installed Ploos Deploy version. Do not deploy until equivalent controls are verified. Use app plan and reviewed app render per Ploos Deploy documentation. Do not expose an external proxy network merely to make the pilot accessible. No deployment or server changes are performed here.
