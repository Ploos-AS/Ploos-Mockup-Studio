# Technical specification

## Scope
Local-first product mockups for Ploos Commerce. First milestone is a deterministic CLI renderer, not a complete web application.

## Template format v1
A directory with template.json, base.png and optional mask.png, shading.png and displacement.png. JSON fields: schema_version (1), id, product_type, canvas_width, canvas_height, print_quad (four pixel-coordinate points clockwise from top-left), assets (relative paths), attribution and license. Validate dimensions, convex nondegenerate quad and asset containment. Reject unknown schema versions. Mask defines printable area; shading is neutral at mid-gray; displacement is optional and must have documented units.

## Rendering
Decode and validate inputs; preserve alpha; fit artwork without stretching; warp onto print quad; apply optional displacement, clipping and shading; alpha-composite onto base; export PNG or JPEG with explicit background. Use premultiplied alpha during interpolation to avoid halos. Preserve originals. No external network calls. Record template version and input hashes for reproducibility.

## Architecture
Go HTTP/API and job orchestration, SQLite migrations and metadata, Python Pillow/OpenCV renderer, HTML/HTMX UI. Renderer accepts explicit input/output paths and validated template manifest; return structured errors. Use a bounded worker pool, timeouts and cancellation. Store assets outside public web root. Use generated IDs and atomic output writes. Set configurable upload, pixel, disk and concurrency limits.

## v0.0.1 acceptance
- CLI renders transparent artwork onto a synthetic blank product fixture using rectangular placement.
- Tests verify placement, alpha, invalid inputs and unchanged originals.
- Docker build and smoke test; CI runs tests on pushes and PRs.
- Document local commands, dependencies and limitations.
- Include no third-party commercial assets.

## Later milestones
Perspective and masks, shading and displacement; visual template editor; persistent batch jobs with progress and retries; social presets (Pinterest 1000x1500, square 2000x2000, portrait 1080x1350, stories 1080x1920); per-store branding; PSD import feasibility investigation; versioned API and optional Ploos integrations.
Use fit/crop policies explicitly. Do not imply mockups are verified representations of actual supplier products.

## Deployment
Docker Compose, persistent data volume, non-root containers, localhost binding by default. Prefer Alpine for Go; use Debian slim for Python if binary dependencies require it. Target AMD64 and ARM64; verify each before claiming support. No GPU requirement. Authentication and TLS required before public deployment.

## Licensing
MIT is the intended software license. Track template provenance and commercial-use rights independently. Never bundle unlicensed imagery.

## Social export requirements

Implement platform-neutral export presets and batch export packages as specified in [SOCIAL-EXPORT.md](SOCIAL-EXPORT.md). Static image support for Pinterest, Facebook and Instagram is required for v0.4.0. Add local FFmpeg video export after static export and branding are stable, before v1.0 if validated. Publishing integrations are optional and separate from rendering.
