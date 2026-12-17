# Facebook connector

Experimental offline planning for Facebook Pages. No network requests, OAuth, credentials or publication.

```sh
python -m renderer.facebook product.zip --page 123456789 --preset facebook-portrait
python -m renderer.facebook video.zip --page 123456789 --preset facebook-reels
python -m renderer.facebook video.zip --page 123456789 --preset square
```

Photo profiles: facebook-portrait, facebook-square, facebook-landscape. Video: square. Reels: facebook-reels. Story exports are intentionally excluded. Shared renderer.meta validates package checksums, product identity, HTTPS link and local text limits; media extension is checked, not decoded. Alternative text and audio license are retained locally, not asserted to be accepted by every API endpoint.

Before live implementation, review current Meta Graph API and Pages/Reels documentation at https://developers.facebook.com/docs/ . Verify app review, Page authorization, permissions, media upload requirements and current API version. Use secure external credential references, immutable approved plans, account ownership checks and remote reconciliation. Plans are not yet bound to Publishing Core jobs. No live calls are permitted.
