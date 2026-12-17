# TikTok connector

Offline planning only. No network calls, OAuth, account discovery, uploads or publication.

```sh
python -m renderer.tiktok video.zip --account freshteez --commercial own-brand --ai yes
```

Account is a local reference, not a verified TikTok identity. Privacy defaults to private; comments, duet and stitch default off. Commercial and AI declarations default to unspecified and require operator review. Settings are local intentions, not API enum values or proof of eligibility. Product URL is retained in metadata; clickable links are not guaranteed. Audio license metadata does not prove commercial rights. Media bytes are not decoded by this adapter.

Before live implementation review https://developers.tiktok.com/doc/content-posting-api-get-started/ and current developer policies, including app audit, eligible use cases, creator info, permitted privacy and interaction settings, disclosure rules, explicit consent, music rights, upload and status reconciliation. Internal account-management tools may not qualify for direct posting access; do not assume approval. Bind immutable approved plans to verified destinations. No Publishing Core plan binding yet.
