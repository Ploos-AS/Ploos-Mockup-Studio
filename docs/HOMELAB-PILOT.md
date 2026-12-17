# Homelab pilot

Target: Intel N150, 32 GB RAM, 2 TB storage. Experimental, not production qualified.

## Install
Clone the repository, review the commit and CI results, then from its root:
```sh
docker compose -f compose.yaml -f compose.homelab.yaml config
docker compose -f compose.yaml -f compose.homelab.yaml up -d --build --wait
curl -f http://127.0.0.1:8080/readyz
```
The override limits Studio to 2 CPU equivalents, 4 GiB RAM and 192 processes, with a 768 MiB temporary filesystem. It preserves localhost binding and existing data volume. These are pilot assumptions, not measured requirements.

From another machine use SSH forwarding: ssh -L 8080:127.0.0.1:8080 USER@HOST. Open http://127.0.0.1:8080/video. Do not expose unauthenticated browser endpoints.

## Benchmark
Run `sh scripts/benchmark-pilot.sh` while no other rendering is active. Record elapsed time, output duration, dimensions, container lifetime memory peak and temporary filesystem capacity. The benchmark bypasses the HTTP deadline; separately test browser export. No actual N150 results yet.

## Backup and rollback
Follow DEPLOYMENT.md. Stop the service before copying its SQLite volume, verify checksums, restore into a separate test volume and verify readiness and library contents. Never delete the production volume during rollback.

## Release gates
Require green CI on the candidate commit, actual campaign fixture, browser smoke test, AMD64/ARM64 build and pilot measurements. Existing tag-triggered GHCR workflow can publish a reviewed tag after qualification. Do not tag or deploy automatically. See QUALIFICATION.md.
