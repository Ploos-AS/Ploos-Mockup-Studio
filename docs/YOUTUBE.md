# YouTube connector

Offline planning only. No OAuth, network calls, uploads or publication.

```sh
python -m renderer.youtube video.zip --channel YOUR_CHANNEL_ID --preset youtube-shorts
python -m renderer.youtube video.zip --channel YOUR_CHANNEL_ID --preset youtube-landscape
```

Private is the default intended visibility. Audience is unspecified until explicitly reviewed; do not infer made-for-kids status from merchandise. Public and unlisted options are local plans only. The adapter checks package and thumbnail hashes, metadata and selected profile, not actual media decoding or YouTube acceptance. Thumbnail upload availability and Shorts classification are not guaranteed. Local limits are conservative.

Before live implementation, verify current YouTube Data API v3 documentation at https://developers.google.com/youtube/v3/ , OAuth scopes, project audit and quota, resumable uploads, channel ownership, audience declarations, visibility restrictions, thumbnail eligibility, music rights and remote reconciliation. Require approval bound to immutable media and destination. No Publishing Core plan binding yet.
