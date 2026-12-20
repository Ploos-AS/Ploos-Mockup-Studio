# Ploos Mockup Studio

**Create once. Showcase everywhere.**

A planned self-hosted mockup generation studio for print-on-demand, e-commerce and social media. Build reusable templates and render product images locally without per-render fees or mandatory cloud services.

## Status

Pre-release: browser editor, model registry, template library, rendering and social export implemented. Virtual Fashion Studio V1 qualification is ongoing; not yet a validated production release.

## Goals

- Transparent PNG artwork, reusable photographic templates and non-destructive rendering.
- T-shirts first; hoodies, mugs and posters later.
- Perspective, print masks, fabric shading and optional displacement.
- Batch rendering, brand profiles and Pinterest-ready 1000 × 1500 exports.
- Browser-based workflow suitable for Chromebook.
- CPU-only Docker deployment on AMD64 and ARM64.
- Optional integrations with Ploos Asset Studio, Ploos Commerce and Ploos Deploy.

## Architecture

Go HTTP service, SQLite job metadata, local filesystem assets, Python/Pillow/OpenCV renderer and HTML/HTMX interface. Prefer Alpine where dependencies build reliably; use a slim Debian renderer image if necessary.

## Roadmap

| Version | Target |
| --- | --- |
| 0.0.1 | Bootstrap, CLI renderer, fixtures, tests and Docker |
| 0.1.0 | Perspective, masks, shading and displacement |
| 0.2.0 | Template editor |
| 0.3.0 | Batch jobs |
| 0.4.0 | Social export presets |
| 0.5.0 | Brand profiles |
| 0.6.0 | Limited PSD import, subject to feasibility |
| 0.7.0 | API and optional integrations |
| 1.0.0 | Validated production release |

See [technical specification](docs/SPECIFICATION.md) and [agent instructions](AGENTS.md).

Planned license: MIT. Template and artwork rights remain separate from software licensing.

Developed by Ploos AS.

## Social media exports

First priority: Pinterest, Facebook and Instagram static image presets. Later: TikTok, YouTube Shorts, Instagram/Facebook Reels and Pinterest video using local FFmpeg rendering. Direct publishing is a separate optional integration. See [export specification](docs/SOCIAL-EXPORT.md).

## CLI usage

Install dependencies with `pip install -r requirements.txt`.

```sh
python -m renderer shirt.png design.png mockup.png --box 300 400 600 800
python -m renderer template.json design.png mockup.png --template
python -m unittest discover -s tests
```

See [template example](examples/template.json). Supply your own licensed base image and adjust canvas and print coordinates. Optional mask and shading maps must match the canvas. Optional displacement maps use red/green inverse X/Y offsets (128 neutral), with displacement_strength in pixels (0–64, default 8). Template images are limited to 12 megapixels. Output must be a new PNG file.

## Experimental browser template editor

Run `docker compose up --build` and open http://127.0.0.1:8080 on the host. For remote Chromebook access use an SSH tunnel, not a public unauthenticated port. Alternatively run `go run ./cmd/studio` locally.

Select a base photo, mark four corners clockwise from top-left, drag to adjust and export template.json beside the original photo. Render with the CLI described above. The editor can submit a base image, PNG artwork and print quad to the local server for an experimental render preview and PNG download. Files are temporary and removed after the request. Mask, shading and displacement editing remain CLI-only. Use orientation-normalized photos and keep original filenames. Browser interaction and remote deployment remain unverified.

## Template library

Save new templates and reload them from the browser. SQLite stores normalized PNG images and manifests together in the `studio-data` Docker volume. IDs are unique; saving an existing ID fails rather than overwriting it. Back up the volume with the service stopped. Deletion, updates, advanced map storage and library quotas are not implemented yet. For local non-container use set STUDIO_DATA to a writable directory.

## Batch rendering (experimental CLI)

With Python dependencies installed and a local copy of the template database:

```sh
python -m renderer.batch --database templates.sqlite3 --artwork-dir ./designs --output ./batch-001 --template shirt --template hoodie
```

Processes up to 500 combinations sequentially, writes numbered PNG files under template ID folders, emits JSON progress and atomically updates manifest.json. Invalid artwork is recorded and the remaining jobs continue. Output directory must not exist. Exit status 1 indicates partial failure. Web job queue, cancellation, retry, storage quotas and ZIP export are not implemented yet.

## Browser batch export

Select up to 10 PNG artworks and 5 stored templates, with at most 20 combinations per request. The server runs a single synchronous batch (90-second render timeout) and returns a ZIP with manifest.json. Uploaded artworks are numbered in selection order. The shared temporary filesystem limit still applies; large outputs may fail. No persistent queue, live per-item progress, cancellation or retry yet. The CLI supports larger batches.

## Social image export (experimental CLI)

```sh
python -m renderer.social mockup.png pin.jpg --preset pinterest-pin --mode fit --background '#ffffff'
python -m renderer.social mockup.png instagram.png --preset instagram-portrait --mode crop
```

Nine presets cover Pinterest, Facebook and Instagram. Fit preserves the full image with padding; crop fills the canvas and may cut off content. PNG and JPEG export use sRGB and never overwrite existing files. Preset sizes are project defaults, not verified current platform requirements. Browser integration, batch social export, brand overlays and publishing remain pending.

## Social Export Studio

Use the latest rendered mockup or upload an existing image. Select one or more of nine presets, fit/crop, background and PNG/JPEG. Preview the first selected preset or export all selected presets (ZIP for multiple). The endpoint shares the single render slot and has a 90-second processing timeout. No publishing, persistent jobs or brand overlays yet.

## Batch social export (experimental CLI)

```sh
python -m renderer.social_batch ./batch-001 ./campaign-001 --preset pinterest-pin --preset facebook-portrait --preset instagram-portrait
```

Consumes the mockup batch manifest, skips failed renders, preserves originals and groups exports by preset. Writes an incremental manifest with artwork and template provenance. Up to 4500 sequential exports; ensure sufficient disk space. Existing output directories are rejected. Browser batch integration, persistent queues and campaign metadata remain pending.

## Brand profiles (experimental CLI)

```sh
python -m renderer.brands --database templates.sqlite3 add brand.json
python -m renderer.brands --database templates.sqlite3 list
python -m renderer.brands --database templates.sqlite3 get freshteez
```

The brand registry stores validated HTTPS URLs, optional colors, preferred social presets, template IDs and hashtags. See examples/brands.json for nine starter profiles (save one object per file for import). Colors, hashtags and template assignments are deliberately unset until approved. Duplicate IDs are rejected. Browser management, update/delete, logo/font assets and automatic application to rendering are not yet implemented.

## Brand overlays (experimental CLI)

```sh
python -m renderer.overlay pin.png branded.png --brand brand.json --title 'Product name' --campaign 'New collection' --logo logo.png
```

Adds optional campaign and product text at the top, a domain footer and optional logo. Uses brand colors named text and overlay, optional local font, configurable horizontal margin and top/bottom reserved areas. Default reserved areas are generic, not verified platform safe zones. Use an individual brand profile JSON object. PNG/JPEG output is exclusive; originals remain unchanged. Browser integration, arbitrary positioning, batch integration and font/logo asset management remain pending.

## Brand Studio (initial browser manager)

Create and load brand profiles, set text/overlay colors and hashtags, and save currently selected social presets and batch templates as preferences. Apply a saved brand's social presets using the dedicated button. Existing IDs are not overwritten; use a new ID to save a copy. Logo/font libraries, overlay previews, updates/deletion and automatic branded batch export remain pending.

## Visual Overlay Studio

Select a saved brand, choose the latest social preview, mockup or uploaded image, optionally upload a logo, enter campaign/product text and adjust margins. Render a server-side preview and download PNG. The endpoint uses temporary files, a shared render slot and a 45-second timeout. Fonts and logos are not yet persisted; layout positions remain fixed and safe areas are generic. Browser end-to-end testing remains pending.

## Logo and font library (experimental CLI)

```sh
python -m renderer.assets --database templates.sqlite3 add logo.png --kind logo --name 'Store logo' --license 'Owned artwork' --brand freshteez
python -m renderer.assets --database templates.sqlite3 list
python -m renderer.assets --database templates.sqlite3 extract SHA256 exported-logo.png
```

Stores PNG logos/watermarks and TTF/OTF fonts as SQLite blobs with required license metadata, optional attribution and brand ID. Maximum 10 MiB per asset, 12 MP for images. Duplicate bytes are rejected by SHA-256; extraction verifies integrity and refuses overwrite. Brand ID is metadata only, not a foreign key. Browser management, shared asset associations, storage quotas, deletion and automatic overlay integration remain pending. License metadata does not independently verify usage rights.

## Branded batch export (experimental CLI)

```sh
python -m renderer.branded_batch ./batch-001 ./campaign-001 --database templates.sqlite3 --brand freshteez --campaign 'New collection'
```

Uses a saved brand's preferred presets (or repeated --preset overrides), optional --logo and --font SHA-256 asset IDs, and successful mockup manifest entries. Produces PNG files grouped by preset with an incremental provenance manifest. Assets must match the selected brand or be unassigned. Fit mode, generic safe areas and sequential processing are used. Up to 4500 exports, not benchmarked. Browser integration, product-specific titles, publishing and persistent queues remain pending.

## PSD import (experimental inspection CLI)

```sh
python -m renderer.psd_import mockup.psd ./imported-mockup
```

Extracts a composite base PNG, compositable individual layers and inspection.json with layer bounds, visibility, kind, mask presence and Smart Object identification. Limits: 100 MiB, 12 MP canvas, 100 layers. Does not extract linked Smart Object contents, replace Smart Objects, export standalone masks, reproduce all Photoshop effects or automatically create print geometry. Use the template editor to define the print quadrilateral manually. Only import trusted, licensed PSD files; parsing is not sandboxed beyond existing container restrictions. Real-world PSD compatibility and browser import remain pending.

## PSD Import Studio

Browser inspection accepts trusted PSD files up to 32 MiB. It returns a composite and layer metadata only (no individual layer PNGs), with a 45-second timeout. Select a layer to suggest rectangular print bounds or use manual corners. Verify the composite is free of placeholder artwork before saving a template. Smart Object replacement and perspective recovery are not implemented. Browser end-to-end tests remain pending.

## Integration API v1

Set STUDIO_API_TOKEN to a randomly generated secret of at least 32 characters before starting Compose. The versioned API is disabled otherwise. See docs/API.md. The existing browser endpoints remain local-only and are not protected by this token; do not expose the Studio port directly to untrusted networks.

## Asset Studio connector (offline pilot)

```sh
python -m renderer.asset_connector ./asset-collection ./designs-001
```

Reads the documented Asset Studio collection manifest assets array and imports produced PNG/JPEG masters with pinned SHA-256 into a new directory of PNGs for batch rendering. Originals are untouched; handoff.json records source and output hashes. Maximum 100 entries, 32 MiB and 12 MP per source. Larger wallpaper masters require a separately approved derivative. A failed import can leave partial files; do not use a directory without a completed handoff.json. Only use trusted local collections and verify rights before rendering. This is an offline adapter, not a live Asset Studio API client; logo/font import, remote search, deduplication across collections, license metadata transfer and write-back are pending.

## Commerce connector (offline pilot)

Consume a private, operator-validated single-store Pinterest CSV exported by Ploos Commerce (see its private Pinterest CSV procedure).

```sh
python -m renderer.commerce_connector cattees.pinterest.csv catalog.json --store cattees --host cattees.myspreadshop.no
```

Maps product IDs, group IDs, titles, descriptions, HTTPS purchase and image URLs into a local versioned catalog with source SHA-256. Requires an explicitly verified purchase hostname. Does not fetch images, validate current offers or storefront path roots, publish, or match artwork automatically. No shared database access. Maximum 32 MiB and 50,000 rows. Actual exporter interoperability is pending; synthetic CSV tests only. If no eligible private CSV exists, the pilot cannot run until a suitable Commerce export is available.

## Product marketing packages (experimental CLI)

```sh
python -m renderer.marketing_package catalog.json PRODUCT_ID ./campaign-001 package.zip --artwork cat.png --caption 'New collection' --hashtags '#cats' --alt 'Cat design on shirt'
```

Explicitly match a Commerce product ID and exact artwork identifier to successful branded batch manifest entries for the same store. The operator must verify that the artwork really belongs to the product. Includes platform PNGs, product.json, captions with purchase URL, hashtags, reviewed alt text and image SHA-256 manifest. Up to 100 images and 512 MiB of image data. No automatic publication, video, original artwork, per-image alt text or browser workflow. ZIP writes are exclusive but not atomic; discard incomplete archives on failure. Synthetic integration tests only until a real catalog and batch are qualified.

## Deployment

See [deployment and backup guide](docs/DEPLOYMENT.md) for local Compose, readiness, release images and the experimental Ploos Deploy manifest scaffold.

## Video engine (experimental CLI)

Requires FFmpeg with libx264; included in the Studio Dockerfile. Review FFmpeg and codec distribution licensing before publishing images.

```sh
python -m renderer.video campaign.mp4 mockup1.png mockup2.png --seconds 3
```

Produces silent 1080x1920 H.264 MP4 at 30 fps, yuv420p, faststart. White fit background, hard cuts, 1–10 images, 1–6 seconds each, 180-second encoding timeout, two encoder threads. Output is published without overwriting via a same-filesystem hard link. No browser video UI, music, transitions, or platform acceptance verification yet. Tests require FFmpeg and ffprobe.

### Video profiles

Use `--profile tiktok|youtube-shorts|instagram-reels|facebook-reels|pinterest-video|instagram-feed|square|youtube-landscape`, `--mode fit|crop` and `--background '#ffffff'`. Default remains vertical 1080x1920. These are composition presets, not verified platform upload requirements. Crop may remove artwork; review before publishing.

### Video motion

Use `--motion static|zoom-in|zoom-out|pan-left|pan-right|pan-up|pan-down|ken-burns` and `--strength 0.12` (range 0.02–0.25). Motion resets at each slide. Pan and zoom operate on the composed frame and may crop artwork or branding; review before publishing. Static remains the default. Motion uses FFmpeg zoompan with a doubled intermediate resolution and bounded filter threads. N150 performance and visual quality are not yet qualified.

### Video transitions

Use `--transition crossfade --transition-seconds 0.4` with two or more images. Other presets: cut, fade-black, fade-white, slide-left, slide-right, slide-up, slide-down, dissolve, wipe. Default is cut. Overlap is quantized to 30 fps and limited to 0.1–1.5 seconds and half the slide duration. Total duration decreases by one overlap per boundary. Motion may be combined with transitions; visual quality, memory and runtime on real hardware remain unqualified. The transition pipeline is experimental.

### Video text overlays

Add `--title 'New collection' --campaign 'Summer' --cta 'Shop now' --website freshteez.no --text-color '#ffffff' --text-fade 0.3` to the video command. Optional `--font` accepts a trusted local font file. Text is rasterized with Pillow into a transparent layer, then composited after motion and transitions in a second FFmpeg pass. Generic safe margins are not platform-verified. Text fade is 0–0.5 seconds; no text means no extra pass. Brand and Commerce values are supplied manually for now. Review typography, contrast and cropping before publishing.

### Video branding and end cards

Use `--logo logo.png --logo-position top-right --logo-opacity 0.8 --end-seconds 3 --website example.com --cta 'Shop now' --qr-url https://example.com`. Logo positions include all four corners. End cards add 1–5 seconds (0 disables), with a short fade from black. QR generation is offline; verify the destination and scan the final encoded video before publishing. Logo/font files and brand values are supplied manually. Intro cards, automatic library lookup and brand profiles remain future work. Additional encoding passes increase CPU and temporary disk usage. Generic logo placement may conflict with text or platform UI. CI and actual video integration remain unqualified.

### Video audio

Add `--audio music.wav --audio-license 'Original recording; commercial rights held by operator' --audio-volume 0.25 --audio-fade 0.5`. Local MP3/WAV/OGG up to 50 MiB; AAC stereo 48 kHz 128 kbps. Audio loops by default; `--no-audio-loop` pads short tracks with silence. Audio is attached after end cards without re-encoding video. License note is embedded in MP4 comment metadata, not independently verified and may be stripped by platforms. No audio means silent output. Persistent audio library and license evidence management remain future work. Only use trusted local files and audio cleared for commercial use. CI and real audio integration remain unqualified.

### Batch video campaigns

`python -m renderer.video_batch ./batch-001 ./videos-001 --database templates.sqlite3 --brand freshteez --preset tiktok --preset pinterest-video --campaign 'New collection' --motion ken-burns --end-seconds 2`

Reads successful mockup manifest rows, groups by exact artwork identity, and renders sequentially into profile folders. Maximum 100 exports, 10 unique source images per artwork. Brand URL and text color come from the database; optional logo/font asset digests are checked against the brand. Optional audio requires license metadata. Each completed job updates an atomic manifest with status, source paths and successful output SHA256. Nonzero exit on partial failure. Use original mockup batches rather than already branded social images to avoid duplicate overlays. No persistent queue, resume, automatic product mapping or disk quota yet. Tests mock rendering; actual batch encoding and N150 performance remain unqualified.

### Visual Video Studio (experimental)

Open `/video` in Studio. Upload 1–5 PNG/JPEG images (10 MiB each, 32 MiB request limit), select profile, motion, transition, text, brand URL/color and optional QR end card. Render synchronously, preview MP4 and download. Shared render slot, 100-second deadline, temporary files cleaned up. Browser audio/logo uploads, editable timeline, persistent jobs and batch UI remain future work; CLI supports additional options. Protect all routes behind authentication when exposing remotely. Browser integration and CI are not yet verified.

### Video marketing packages

`python -m renderer.video_package catalog.json PRODUCT_ID ./videos-001 product.zip --artwork design.png --caption 'New collection' --hashtags '#streetwear' --alt 'Product video description'`

Packages successful video batch rows matching the selected artwork and Commerce store. Verifies SHA256, MP4/H.264, profile dimensions, duration and AAC/license metadata when audio is present. Includes JPEG thumbnails, captions, hashtags, reviewed alternative text, product JSON, audio license notes and manifest. ZIP is published atomically without overwrite. Limits: one video per profile, 100 MiB per video and 512 MiB total video data. Operator must verify product mapping, rights, accessibility and platform requirements; no publishing occurs. CI and real campaign compatibility remain unverified.

## Virtual Fashion Studio (V1 candidate)

Open `/models` to register fictional adult models, record generation prompts and rights, import PNG/JPEG/WebP references and review them. Approved references can be used in the template editor. Saved model-backed templates validate source pixels and record registry provenance. Character ZIP packages are for interchange, not disaster recovery. See [backup and recovery](docs/BACKUP-RECOVERY.md) and [V1 release checklist](docs/VIRTUAL-FASHION-V1.md).
