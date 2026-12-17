# Social media export

## Phase 1: static images (v0.4.0)

Default configurable presets (not hard platform limits):

| Platform | Preset | Pixels |
| --- | --- | --- |
| Pinterest | Standard Pin | 1000x1500 |
| Pinterest | Square | 1080x1080 |
| Facebook | Portrait | 1080x1350 |
| Facebook | Square | 1080x1080 |
| Facebook | Landscape | 1200x630 |
| Facebook | Story | 1080x1920 |
| Instagram | Portrait | 1080x1350 |
| Instagram | Square | 1080x1080 |
| Instagram | Story | 1080x1920 |

Export JPEG or PNG in sRGB. Preserve artwork aspect ratio; support fit, crop and padding with preview. Use configurable safe areas and brand overlays. Validate preset dimensions and avoid destructive changes.

## Phase 2: short-form video

After static exports and branding stabilize, implement local CPU-only FFmpeg rendering. Target TikTok, YouTube Shorts, Instagram Reels, Facebook Reels and Pinterest Video Pins. Default 1080x1920, 30 fps, MP4/H.264, yuv420p, optional AAC audio. Default duration 10–15 seconds, configurable. Support silent output, licensed user-supplied audio, product slideshows, pan/zoom, transitions, text and end cards. Do not bundle unlicensed music. Validate current platform requirements before release; presets are not guarantees of acceptance.

## Batch workflow

Select designs, templates, store profile and multiple export presets. Generate deterministic filenames, per-platform folders and a manifest containing product ID, destination URL, title, caption, alt text, hashtags and asset provenance where supplied. Support ZIP export, progress, cancellation and retries. Do not invent product URLs or claims. Preserve original assets.

## Architecture

Versioned preset registry independent of rendering engine. Separate composition, encoding and publishing. Use bounded worker queues and resource limits; test image dimensions, aspect ratio, video codec, duration and safe-area behavior. Verify FFmpeg availability and licensing for distributed builds.

## Future publishing

Optional platform adapters with OAuth, explicit approval before publishing, rate-limit handling and duplicate prevention. No external accounts or API keys required for local exports. Verify API access and platform policies independently before implementing publishing.
