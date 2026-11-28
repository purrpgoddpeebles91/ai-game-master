# AI Game Master PWA

The `gh-pages` branch contains the public, installable web-app build. It includes only the browser PWA files—not the native iOS project, full source archive, or catalog database.

The site is public. The app is local-first: saved backlog items and catalog imports are kept in this browser on this device, not synced to an account. Searches may contact the source services named in the app. No third-party game files or ROMs are hosted here.

On iPhone, open the site in Safari, tap Share, choose Add to Home Screen, then tap Add. The web app is separate from a native App Store or TestFlight app.

## Magazine release (v46)

Swipe through the feed or use Previous/Next, filter by title and platform, and set each game’s status. The bundled classic index and initial release-feed snapshot work offline. When online the app loads the accumulated metadata index published alongside the website. The catalog covers selected indexes, not every platform or game. See [catalog credits](CATALOG-NOTICE.md).

Arcade sound is off until enabled in the Sound & touch settings. Each machine has a synthesized score and effects. Web vibration requires browser support and does not work in iPhone Safari; the bundled iOS source uses native rigid impacts. Browser and native shelves are separate local stores; import/export is manual.

## Catalog refresh

`catalog/index.json` and the JSON shards under `catalog/` are the accumulated index. Refresh reads only selected public feeds/galleries and release endpoints. It merges on source record ID, including URL-based de-duplication for overlapping itch.io tags, without evicting older rows. This does not establish cross-provider game identity. The classic index is a pinned import, not rebuilt hourly. No user records, files, game binaries, screenshots or feed descriptions enter this workflow.

The Actions workflow is configured for minute 17 of each hour and manual dispatch. GitHub can delay or drop scheduled runs and disables inactive public schedules after 60 days. Sources may rate-limit or change their feeds. GitHub Pages has a 1 GB published-site limit and a soft bandwidth limit of 100 GB/month. The browser loads the refresh shards for filtering; much larger indexes will need server-side or separately sharded search and independently licensed datasets.
