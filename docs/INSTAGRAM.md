# Instagram connector

Offline planning only, using the shared Meta module. No OAuth, HTTP requests, account discovery or publication.

```sh
python -m renderer.instagram product.zip --account 123456789 --preset instagram-portrait
python -m renderer.instagram video.zip --account 123456789 --preset instagram-reels
python -m renderer.instagram front.zip back.zip --account 123456789 --carousel
```

Feed profiles: instagram-portrait and instagram-square. Reels: instagram-reels. Carousel accepts 2–10 separate image packages in supplied order, with one common profile and identical product URL, distinct media hashes, and caption from the first package. This is a local conservative limit, not a claim about current Instagram API limits. Package integrity and product identity within each package are checked by Meta Core; media is not decoded. Product links in captions are not guaranteed clickable. Stories are excluded.

Before live implementation, verify current Instagram professional account eligibility, authentication model, permissions, app review, media format requirements, upload/container creation and status polling, carousel rules and publishing limits at https://developers.facebook.com/docs/instagram-platform/ . Bind approved plans to immutable staged media and verified destinations, secure credentials externally, and reconcile uncertain remote outcomes. No live publishing or Publishing Core plan binding yet.
