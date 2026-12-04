# Released-app portfolio assets

The Apps page and homepage use `_data/apps.json`; descriptions are short editorial
summaries of released features. App icons and the featured apps' first iPhone
screenshots come from their public Apple listings. Keep unreleased/TestFlight-only
apps out of this catalogue.

Last checked: **December 3, 2026**, US App Store, developer **Tianle Chen**
(`1749428896`). Seven published apps were verified against Apple’s listings. ComicsBeam was
confirmed by its direct app ID in both the US and Canadian storefronts.

| App | App Store ID | Verified version | Version released |
| --- | --- | --- | --- |
| Dedup2 | 6777753354 | 9.8 | December 1, 2026 |
| OfflineClipper | 6783943164 | 9.11 | December 2, 2026 |
| WatchMyScore | 6781288253 | 8.15 | November 23, 2026 |
| RouteOverlay | 6809984947 | 3.15 | November 23, 2026 |
| ComicsBeam | 6823751143 | 6.18 | December 3, 2026 |
| Dedup Lite | 6738871467 | 7.5.1 | July 15, 2026 |
| Dedup | 6503489725 | 7.5.1 | July 15, 2026 |

To check releases again, retrieve the public developer catalogue:

```sh
curl --fail --location 'https://itunes.apple.com/lookup?id=1749428896&entity=software&country=us&limit=200'
```

For a newly released app omitted from the developer catalogue response, look up
its ID directly, for example
[ComicsBeam](https://itunes.apple.com/lookup?id=6823751143&country=us).

Use software records whose `artistId` matches the developer. Check `description`,
`releaseNotes`, and `supportedDevices` before changing the curated copy or platform
labels. Download `artworkUrl512` to `<slug>.jpg` and the first `screenshotUrls` entry
to `<slug>-screenshot.jpg` for featured apps. Inspect images and the desktop/mobile
layout before committing. Existing URLs and anchors use the stable slugs and
`store_id`, even when the App Store display title changes.

The two older Dedup apps remain available; their descriptions direct visitors to
Dedup2 as the newer native app. WatchMyScore's badminton court tracking is labelled
experimental, matching its released description.
