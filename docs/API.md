# Integration API v1 (experimental)

Base URL: http://127.0.0.1:8080/api/v1. Every request requires Authorization: Bearer TOKEN. Generate a random token with openssl rand -hex 32; keep it outside Git. Use TLS for remote access. Existing browser endpoints are not authenticated; expose only /api/v1/ through an appropriately configured reverse proxy, never the whole service.

| Method | Path | Request | Response |
|---|---|---|---|
| GET | /capabilities | none | JSON service and capabilities |
| GET | /templates | optional id query | JSON list or PNG |
| GET | /brands | none | JSON list |
| POST | /render | multipart base, artwork, template JSON | PNG |
| POST | /social | multipart image, repeated presets, mode, format, background | image or ZIP |
| POST | /overlay | multipart image, brand, optional logo, title, campaign, margin, safe-top, safe-bottom | PNG |

The API delegates to existing bounded synchronous handlers. Shared worker capacity can return 429; retry with bounded backoff. Missing configuration returns 503; invalid credentials return 401. Existing handler errors are plain text, not yet a standardized JSON error envelope. No remote URL fetching, persistent jobs, write access to brand/template libraries, or publishing. Integration clients must not assume these capabilities. Version 1 is experimental until compatibility tests are complete.
