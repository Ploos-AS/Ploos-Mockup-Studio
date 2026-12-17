# Pinterest connector (experimental)

Offline planning only; no HTTP requests, OAuth implementation, tokens, board discovery or publication.

```sh
python -m renderer.pinterest product.zip --board 123456789 --preset pinterest-pin
python -m renderer.pinterest video.zip --board 123456789 --preset pinterest-video
```

Use your actual board ID. Supports pinterest-pin, pinterest-square and pinterest-video package exports. Checks package integrity, product identity, HTTPS link and local conservative text limits. Output is a local plan, not a complete Pinterest API request. Media bytes are not uploaded or decoded by this adapter.

Before enabling live publishing, verify current Pinterest API v5 documentation at https://developers.pinterest.com/docs/api/v5/ and obtain app access, OAuth authorization and appropriate board/pin permissions. Implement image media source and video registration/upload/status workflow, immutable staging, account/board ownership verification, approval bound to the exact plan, secure token storage, redacted logs and remote reconciliation. Do not treat catalog approval as API publishing approval. No credentials should be committed. Existing publishing jobs are not yet bound to these plans.
