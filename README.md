# ProbyGames — Game Database & Tracker

**[Open the public ProbyGames website](https://purrpgoddpeebles91.github.io/ai-game-master/)**

## v113: portable discovery results

Advanced search exports the loaded result set as structured JSON or spreadsheet-friendly UTF-8 CSV. Both retain applied filters (not unsubmitted form edits), source links, query links, retrieval time and scope; JSON also records whether more pages were available or the last page failed. CSV repeats that context per record and neutralizes formula-like values. Exports are local, fetch no extra records, omit all private library data, and do not imply a complete catalogue. The export buttons remain disabled during loading or when no records are loaded. Existing saved-search bookmarks and library backups remain separate and unchanged.

## v112: refine discovery by mode, engine and series

Advanced search now intersects direct Wikidata game-mode (P404), software-engine (P408) and series-membership (P179) claims with its existing platform, genre, company and publication filters. Mode, engine and series browse pages have a “Refine in advanced search” link that carries the selected entity into the form without running a query. These filters work with both date orders, stable pagination, filter-only links, local bookmarks and search JSON export/import; older links and bookmarks remain valid. No game-library data is migrated or sent. The filters describe community metadata, not current multiplayer service availability, edition-specific support or engine-version compatibility; missing claims may omit games. No proprietary catalogs or media are imported.

## v111: chronological discovery across advanced results

Advanced search can order the entire matching query by each game’s earliest direct Wikidata publication date, in either direction. Date ordering omits undated records; dates span platforms and regions and are not a verified original release chronology or an upcoming-release feed. A keyset cursor combines date and record ID so ties cross page boundaries. Existing record-ID order remains available and includes undated records. Search links and local search bookmarks preserve the chosen order; older bookmarks default to record ID. No library data is migrated or sent, and no external media or proprietary catalog is imported.


## v110: keep a private discovery-search library

Advanced game search now keeps up to 24 named filter combinations in this browser. Restore filters without running a query, rename or remove bookmarks, and share filter-only links. Separate JSON search exports can be imported in another browser; imports validate the whole file, merge without overwriting existing searches, and skip duplicate combinations. Invalid files, unavailable storage, or capacity limits leave existing saves unchanged. Searches do not monitor games or refresh automatically. This search library is separate from existing library backups; game saves and collection formats are unchanged. No external catalog or media is imported. The PWA shell is versioned to v110.

## v109: combine platform, genre, company and date filters

Open **Browse → Advanced game search** (`#advanced`). Select Wikidata entity records for platform, genre, developer and/or publisher; add optional inclusive publication years. Search requests a live intersection of direct Wikidata claims on records directly typed as video games. It loads 25 unique records at a time with a stable record-URI cursor, source-query link, retryable pagination, and ordinary inspect/save/compare controls. No private tracker data is sent. Entity lookup is generic Wikidata search, so check the descriptions and QIDs before selection. “Make search link” produces a portable URL containing only the chosen filters; opening it restores the form without automatically querying Wikidata.

Dates match any direct publication claim on a game, not necessarily its first release or a date paired with the chosen platform; the displayed source date is the earliest listed claim from that record. Missing, indirect and differently modeled claims may omit games. ID ordering is not a popularity ranking, the endpoint may time out, and live edits can shift later pages. No proprietary databases, artwork, videos or game files are imported. Existing library, collection and backup formats are unchanged. The PWA shell is versioned to v109.

## v108: explore direct game-sequence claims

Game details now show Wikidata “follows” (P155) and “followed by” (P156) links when present. Each linked record opens a focused page so you can continue exploring the graph. These are direct community-maintained claims, not a complete or authoritative release chronology; no MobyGames database or protected content is imported.

## v107: browse games linked to listed characters

Wikidata-backed game details now show up to twelve direct characters-in-narrative (P674) claims, with links to each character record and an in-app page of up to 100 video-game records directly linked to that character. These community-entered claims can omit appearances or vary by edition, so the page is not a complete appearance history. The feature uses Wikidata CC0 metadata only; it adds no artwork or game files and leaves local saves, collections, and backup formats unchanged. The installed app shell is versioned to v107.

## v106: browse games by listed engine

Wikidata-backed game details now show up to eight direct software-engine (P408) claims, with source links and an in-app page listing up to 100 video-game records directly linked to a selected engine. This is community-entered metadata that may omit games or differ by edition; it does not verify an engine version. The feature uses Wikidata CC0 metadata only, adds no artwork or game files, and does not change local saves, collection data, or backup formats. The installed app shell is versioned to v106.

## v105: browse games linked to listed awards

Wikidata-backed game details now show up to eight direct award-received (P166) claims, with source links and an in-app page of up to 100 video-game records directly linked to a selected award. This is community-entered metadata, not a complete award history or independent confirmation of an award outcome; missing claims do not establish that no award exists. The feature uses Wikidata CC0 metadata only, adds no artwork or game files, and does not change local saves, collection data, or backup formats. The installed app shell is versioned to v105.

## v104: browse games by listed mode

Wikidata game details now show up to eight direct game-mode claims (P404), each linking to a page of up to 100 game records directly linked to that mode. The page labels this as community metadata, not proof of online availability, compatibility, or complete coverage. Missing claims do not establish a game lacks a mode. No third-party game database or media files are copied; the app shell cache is versioned to v104.

## v102: search within loaded series games

Series pages now include a title search that narrows the currently loaded game records alongside the existing publication-period filter and title/year ordering. It does not trigger a new query or expand the 100-record Wikidata result window; the count states how many loaded records match. Wikidata coverage remains community-maintained and incomplete. The app shell cache is versioned to v102.

## v101: filter series by publication period

Series browsing now offers year-based decade filters derived from the listed Wikidata publication dates, plus a separate view for records with no listed year. Filters work on the already-loaded linked records, preserve alphabetical or earliest-year sorting, and show the matching count; they do not infer that a missing date means a game was unreleased. Wikidata metadata remains community-maintained and incomplete. No third-party databases, artwork, videos or game files are copied. The app shell cache is versioned to v101.

## v100: chronological series browsing

Series pages can now sort directly linked game records by the earliest publication-date claim returned from Wikidata, or by title. The listed year is shown on each record; dates can differ across editions and regions, and missing claims are not evidence of no release.

## v99: source-ranked shared-genre discovery

Wikidata game details now surface up to six other directly linked video-game records with overlapping genre claims, ranked by the number of shared genres and linked back to the source query. Matches are metadata-based discovery leads, not editorial recommendations; incomplete community tags can miss suitable games. No game media or files are copied. The app shell cache was versioned to v99.

## v98: source-linked creative credits

Wikidata game pages now show direct director, composer, producer, designer, and screenwriter claims alongside developer and publisher references. Those people and organizations open a linked gameography; entity pages show and combine the same roles for direct video-game claims. This is community-maintained metadata and may be incomplete. No proprietary database or third-party media is imported. The app shell cache is versioned to v98.

## v97: continue company gameographies in batches

Developer and publisher entity pages now let you load successive batches of up to 50 matching Wikidata credit rows, combining duplicate roles for each game. The page shows how many unique titles and source rows are loaded and keeps source links and non-exhaustive coverage notes. It still follows direct developer/publisher claims for records directly typed as video games; indirect credits or missing Wikidata statements can be absent. No third-party database or media is copied. The app shell cache is versioned to v97.


The public, installable web-app build serves selected catalog metadata alongside its browser files. It does not include the native iOS project or full source archive. No game ROMs or software are hosted.

The site is public. The app is local-first: saved backlog items and catalog imports are kept in this browser on this device, not synced to an account. Searches may contact the source services named in the app. No third-party game files or ROMs are hosted here.

On iPhone, open the site in Safari (not inside another app), tap Share → Add to Home Screen, turn on Open as Web App if shown, then tap Add and launch the new icon. To move your local library, download a full library backup on the old device and restore it from Backlog on the new one. Keep a backup before clearing browser data. The web app is separate from a native App Store or TestFlight app. New service-worker releases show an “Update ready · Reload” button; your saved library remains in browser storage when the page reloads.

## v95: keep unlabeled game records visible

Wikidata genre results now retain linked game records without English labels, using the record ID when a title is missing and explaining the missing metadata. The app shell cache is versioned to v95.

## v94: source-linked game-genre browser

Browse → Game genres searches Wikidata and verifies each proposed result is directly typed as a video-game genre before showing it. Open a genre to query up to 100 video-game records with a direct Wikidata genre link; the app also shows listed genre links on Wikidata game details. These are live contributor-maintained metadata queries, not a complete catalog import, and missing or different genre statements can omit titles. Search and browse keep Wikidata source links and CC0 metadata attribution; no artwork, videos, ROMs or game files are copied. Existing local tracker IDs, collection data and backup structure remain unchanged.

## v92: browse a source-linked platform index

The new Platforms page makes the existing Wikidata snapshot’s platform labels directly searchable and sortable by linked-record count, with deep links into the existing platform-filtered title browser. Counts remain snapshot metadata—not compatibility checks or complete release totals. Existing game browsing, local tracker and backup behavior are unchanged.

## v91: browse games linked to a developer or publisher

On a Wikidata game’s details, select a listed developer or publisher to open an in-app entity page. ProbyGames fetches that entity’s English label/description and queries up to 50 Wikidata claim rows for directly typed video games, then combines duplicate developer/publisher roles per title. Results keep their Wikidata links and can be opened, compared, or saved into the existing local library format. This is a bounded, live view—not a bulk import or complete gameography; missing or indirect credits can be absent. An “Open full query” link leads to Wikidata Query Service. No game media is copied.

## v90: game-company references on Wikidata records

Opening a Wikidata game record can now show its listed developer and publisher as links to their Wikidata entries. Those labels are fetched live from Wikidata’s CC0 metadata, limited to the opened record’s company references, and are not copied into a new bulk catalog. If a company is absent, the detail says it is not listed in that record; it does not imply the company is unknown. No gameplay videos or third-party artwork are added. Existing local tracking and backup formats are unchanged.

## v89: bounded third-party source directory

Open **Browse → Source channels** for the selected metadata indexes and separate link-outs to GAMEYE, IGDB, VGDB, MobyGames, Romhacking.net and Romhack Plaza. These links open each service; they do not import or mirror that service’s full database. The built-in All-source search still queries only the local catalog and its listed public metadata endpoints. MobyGames can be searched there by an external link, but its API/data are not used.

IGDB needs confidential OAuth credentials and a server-side integration; none is present in this static Pages client. Romhack Plaza documents search endpoints but requires an API key; no key is wired in. GAMEYE, VGDB and Romhacking.net remain manual links because public API/reuse rights were not established in this review. ROMSFUN is explicitly excluded: no safe public API or reuse permission was established, and the service advertises ROM/ISO downloads. The directory does not copy ROMs, patches, artwork, videos, reviews or third-party database records; each source’s own terms and media rights still apply.

## Magazine release (v46)

Swipe through the feed or use Previous/Next, filter by title and platform, and set each game’s status. The bundled classic index and initial release-feed snapshot work offline. When online the app loads the accumulated metadata index published alongside the website. The catalog covers selected indexes, not every platform or game. See [catalog credits](CATALOG-NOTICE.md).

Arcade sound is off until enabled in the Sound & touch settings. Each machine has a synthesized score and effects. Web vibration requires browser support and does not work in iPhone Safari; the bundled iOS source uses native rigid impacts. Browser and native shelves are separate local stores; import/export is manual.

## Catalog refresh

`catalog/index.json` and the JSON shards under `catalog/` are the accumulated index. Refresh reads only selected public feeds/galleries and release endpoints. It merges on source record ID, including URL-based de-duplication for overlapping itch.io tags, without evicting older rows. This does not establish cross-provider game identity. The classic index is a pinned import, not rebuilt hourly. No user records, files, game binaries, screenshots or feed descriptions enter this workflow.

The Actions workflow is configured for minute 17 every two hours (UTC) and manual dispatch. It checks selected public feeds/APIs and source snapshots only—not the entire web. Newly first-seen rows from the bounded RSS/gallery/release checks are de-duplicated by source identity and kept in `catalog/discovery-log.json` (up to the latest 2,000), with title/platform/provider/link/date/time only. No game files, images, videos, full descriptions or reviews are mirrored. Other catalog refreshers retain their own source-specific terms and snapshot cadence. GitHub can delay or drop scheduled runs and disables inactive public schedules after 60 days. Sources may rate-limit or change their feeds. GitHub Pages has a 1 GB published-site limit and a soft bandwidth limit of 100 GB/month. The browser loads the refresh shards for filtering; much larger indexes will need server-side or separately sharded search and independently licensed datasets.

## v63: two-hour scoped discovery

The scheduled GitHub Actions workflow now checks selected feeds and source snapshots every two hours at minute 17 UTC, and records first-seen entries from the bounded RSS/gallery/release-feed collector in `catalog/discovery-log.json`. Each log row carries a stable source ID, title, platform/source label, source URL, source date when provided, and first-seen timestamp. Repeated rows from overlapping feeds are deduplicated by source identity; this does not merge the same game across unrelated providers. The All shelves update panel shows the latest 20 logged listings. The log is capped at the latest 2,000 additions.

Scope is intentionally limited to configured public feeds, galleries, release endpoints and separate source-specific importers already listed in the catalog. It is not a full-web search, a mirror of each source, or a guarantee that every related item is found. New items are metadata and links only; no screenshots, videos, box art, game binaries, full descriptions or reviews are copied. Source-specific licenses and reuse limits remain applicable, and absent/changed/rate-limited feeds retain the last valid data. The scheduled run can be delayed or disabled by GitHub; the two-hour cron is configured, not a permanent uptime guarantee.

### World Catalog (v48)

Open **World catalog** and type the beginning of a game title, such as `Super Mario`. Filter by a linked platform, swipe through the results, and add picks to the existing on-device tracker. The October 30, 2026 JST Wikidata snapshot began with 174,950 named metadata records; the packaged catalog currently contains 177,658 records associated with 667 distinct platform identifiers across records that have platform data. The same scheduled job now also adds or updates World Catalog records from Wikidata edits, without dropping existing QIDs. It backfills bounded windows, starting on the original snapshot query date. The app displays the last edit window that changed the index. **New listings** still refreshes separately. Neither catalog is a complete list of games or platforms. See [catalog credits and rebuild instructions](CATALOG-NOTICE.md).

Run the browser smoke test with Playwright 1.51 and its Chromium installed: `python3 .github/catalog-tests/world_browser_smoke.py`. For a live check, pass the site URL with a trailing slash.

## Game database and tracker across the app (v49)

On phones, Discover, Database, Play and My games are on the bottom dock. Browse opens the full section index; all legacy routes remain available. The same magazine typography, accent palette and section styling carry through the desktop layout. The swipe decks remain on the Feed and World Catalog; the arcade and specialist tools retain their own controls.

New listings includes more publisher-tagged browser games, including Bitsy, GB Studio, MicroStudio, PuzzleScript, Twine, LowRes NX, Pixel Vision 8 and Pyxel. Tags do not guarantee where a game will run, and the catalog retains its existing source limits.

The refresh uses larger bounded batches to work through the historical Wikidata gap, splitting dense windows and keeping metadata from completed contiguous windows. It does not advance past a failed window. Run the downloadable website locally from its extracted directory with `python3 -m http.server 8000`, then open `http://localhost:8000/#world`.

## Interactive fiction (v50)

World Catalog now has an **Interactive fiction** shelf containing 15,747 IFDB listing titles and source links. Try `Zork` or `Arnold the Adventurer III`. It uses the same searchable swipe cards and local tracker, and recently loaded title shards can be reopened offline. This source is a dated public export. Starting in v55 the scheduled job checks the official archive for a newer dated export. The shelf changes when the publisher releases a new snapshot, not on each edit to IFDB. See [catalog credits](CATALOG-NOTICE.md).

### Steam shelf

Open `#world/steam` to search 35,222 distinct Steam app IDs in the first imported OpenGameDB snapshot (July 2026 repository revision). The shelf supports direct store links and local tracker saves. This is a metadata snapshot, not a current census or count of unique games; some Steam entries can be non-games or unavailable and may overlap other shelves. See `CATALOG-NOTICE.md` for attribution.

### Fantasy consoles

Open `#world/fantasy` for the Fantasy Console Database shelf. Search by the beginning of a title, filter by PICO-8, TIC-80, Pyxel or PyxelPico, and save picks to the local tracker. The initial versions are August–September 2026 releases. The hourly workflow checks the four upstream release digests; changed packages are validated before their metadata is published. If upstream has not published a new release, the catalog stays on the existing snapshot. This is a title-and-link index, not a collection of downloadable cartridges or a count of unique games across catalogs.

### Java mobile

Open `#world/j2me` to find and track Java mobile titles using the Libretro J2ME database. This is a metadata shelf containing both games and other apps, grouped by normalized title. Links point to the source catalog, not to downloads. The scheduled GitHub job checks the source file revision and imports on change, retaining the last good index on failure. See the catalog notice for credits and the CC BY-SA 4.0 terms.

### Search all five shelves (v54)

Pick **All shelves** in World Catalog to search Wikidata, IFDB, Steam, fantasy consoles, and Java mobile with one title prefix. Results are interleaved and keep their source labels and tracker identities. The breakdown counts source matches, not unique games, and shows sources that did not load. Dedicated shelves retain source credits and the available platform filters. Recently loaded title searches can work offline; the PWA does not copy the entire database into the browser.

In v56, open **World Catalog → All shelves → Catalog update status** to see the latest available manual or automatic refresh report. It distinguishes successful checks, partial results and retained data, and shows the last recorded automatic run separately. Offline copies may show an older report; the timestamp is when the workflow reported, not a promise about catalog freshness or the next scheduled run.

In v57, **World Catalog → Console & PC** searches title/platform groups across 32 OpenGameDB sources, including arcade, handheld, home console, and PC listings. This shelf also appears in All shelves.

In v58 the scheduled workflow checks the OpenGameDB revision for both Steam and Console & PC, retaining both previous indexes if validation fails. The check is not a scan of Steam itself. The exact source revision is recorded in each shelf’s index.json.

The [MAME software shelf](https://purrpgoddpeebles91.github.io/ai-game-master/#world/mame) searches the pinned CC0 preservation snapshot; choose a software list to narrow the results. The records include software and variants, not just games. They are also found via All shelves.

## v79: resilient paged platform browsing

If a cached Wikidata index predates its per-platform totals, platform browsing now continues by reading the selected platform’s bounded 400-record pages and stops on the final short page. This avoids treating a temporarily stale index as a failed catalog; counts become exact once the final page is reached. It still shows only selected-source metadata and never implies compatibility or mirrors game/media files.

## Browse Wikidata listings by platform (v78)

On the Wikidata shelf, choose a platform without typing a title to browse its indexed game records. Results are sorted by source-recorded date and loaded in small visible batches; browsing fetches a page of up to 400 records for the selected platform, with more pages fetched only as you continue. Release dates and platform associations are Wikidata metadata, not compatibility verification. This does not change or merge the local library.

## MAME preservation shelf (v59)

The public MAME shelf now searches 142,475 software records across 811 lists at the pinned MAME revision. Entries include games, applications, regional revisions and media variants; they are not 142,475 distinct playable games. Only title, list name, recorded year and publisher are indexed; no ROMs, disk images, ROM hashes, BIOS, or artwork are included. The source lists are explicitly CC0. Every-hour workflow checks the upstream Git tree and fetches only changed XML lists; a failed or malformed update leaves the prior shelf in place. The snapshot is included in the all-shelves prefix search and its cached results work offline. See [MAME data and refresh details](CATALOG-NOTICE.md#mame-software-lists-cc0).


## Personal collections and related picks (v61)

Open **Sections → Collections** or use the Backlog’s Collections button to create shelves from saved catalog entries. A listing’s detail card now shows a small set of related records only when available loaded catalog metadata shares tags, category or source. These are local organization and metadata-based discovery hints—not a web crawl, compatibility check, complete game record, or media/review mirror. Collection assignments and names stay in this browser and can be managed separately from play status.


## v62 quality pass

The local-first collection room uses responsive shelves and source-aware detail pages. The updated cabinet icon and navigation styling are tuned for compact touch screens, with safe-area spacing. Collection records remain in browser storage; the catalog still contains selected source snapshots rather than every game on the web.


## v64: portable collection shelves

The Backlog now exports a single versioned backup containing saved listings, play statuses, collection names, and each shelf’s item links. Restore merges into this browser instead of replacing your existing library. Listings already present in the loaded catalog keep their source metadata; unmatched records restore as personal imports. Backups contain only your locally saved listing metadata and HTTPS source links—not game files, external media, or reviews.


## v65: gaming magazines and comics metadata

The Feed’s **Print & comics** filter adds a curated 22-record starter index of gaming magazines, comics and manga, including Nintendo Power, Famitsu, PC Gamer, Nintendo Comics System and Sonic the Hedgehog comic books. Titles and brief descriptions come from Wikidata’s CC0 structured data and link to each entity record. The two-hour workflow checks those selected entity records alongside other configured sources; the index does not contain issue scans, articles, covers, reviews or other copyrighted media, and it is not a complete catalog. Saved records can be organized in existing shelves; print listings use reading-status labels.


## v66: source coverage console

Open **Sections → Coverage map** to compare published dataset manifest counts, attribution/scope summaries and the latest refresh-status record. Dataset totals are kept separate because records overlap; an absent automatic-run timestamp is shown as unobserved, not inferred from a manual check. This dashboard describes the current selected indexes and does not imply complete web coverage or host full game/media files.


## v67: browse first-seen source finds

Open **Sections → New finds** (also linked from Coverage map) to search and filter the retained first-seen log by title, source and platform, inspect source dates, and save original listing links to the local backlog. It shows only records retained from the configured selected-source checks; missing results do not imply the whole web was searched.


## v68: local play and reading journal

From **Sections → Play & reading log** or the Backlog, record a play/reading session for a saved listing, with an optional time, duration, and note. The log shows local totals and a searchable timeline; entries stay in this browser and are explicitly user-entered, not platform-verified playtime. The full library backup now carries the session journal and merges it on restore, while older version-1 backups remain compatible. No activity is sent to a game service, and the feature copies no game files or media.


## v70: personal Next up shortlist

Open **Sections → Next up** or use **Find my next game** from the Backlog. It ranks unsaved, already-loaded listings by overlap with the tags and categories in your saved games, weighted by their local progress status and repeated user-entered sessions. Each pick shows the metadata match that contributed to it; a filter and Show more keep the shortlist usable. The scoring runs locally, preserves source links, and does not imply a review, compatibility result, complete web search, or uploaded play history. Existing library data and backup formats are unchanged.


## v71: cleaner recommendation signals

The Next up shortlist ignores tags that exactly repeat a repository license or describe an archived/unmaintained project, so legal and project-status metadata do not masquerade as personal taste.


## v72: turn Next up picks into a shelf

On **Next up**, name a personal shelf and save the ranked picks currently shown to it in one step. This also adds those listings to the local backlog; use **Show more** first to include additional picks. If the shelf name already exists, the picks are added without removing anything. Listings keep their source links and metadata, and all changes remain in this browser. The suggestions still come only from already-loaded listings and local backlog signals.


## v73: personal ratings and notes

Open a listing’s detail card to add your own 1–5 rating and a short note. Saving them also puts the listing in your local backlog; its rating and note appear there, stay on this device, and travel with the existing library backup/export formats. **Next up** now gives higher-rated games more influence and lower-rated ones less, while unrated entries retain the previous neutral weighting. These are your own private tracking fields, not source reviews, and no play history or notes are uploaded.

## v74: your own discovery tags

On a listing’s detail card, add up to 12 short, comma-separated personal tags such as “cozy” or “puzzle.” They stay separate from indexed source tags and are stored only in this browser; they travel with the existing full-library backup. **Next up** uses them as explicit preference signals alongside source metadata, ratings and local progress. They do not alter the published catalog or get uploaded.


## v75: avoid tags in your shortlist

On any saved listing, add up to 12 personal tags to avoid in future **Next up** suggestions. These private tags stay separate from source metadata, travel with the existing full-library backup, and exclude only loaded listings with an exact matching metadata tag. This is a narrow preference filter—not a content or safety filter—and does not change the published catalog.


## v76: triage first-seen listings

In **New finds**, mark a first-seen listing reviewed and switch between all, unreviewed and reviewed items. Review marks are private, stored on this device, separate from source records, and included in the full library backup so they merge onto another device. The retained source log is unchanged; it still contains metadata and original links from configured sources only.


## v77: cross-source title lookup

Game details now surface exact normalized-title matches from other source records already loaded on the device. Each candidate stays attached to its own provider, category and original link, with inspect and compare actions; nothing is auto-merged. Matching ignores case and punctuation, so a shared title is only a lead—not proof of the same game, edition, platform compatibility or rights. The lookup uses locally loaded records (including saved and first-seen items), not a new web crawl.


## v80: collection progress at a glance

Open a collection to see its local status breakdown—To explore, In progress, Completed/read, and On hold—and filter that shelf by status. The all-collections view also shows in-progress and completed counts. Filtering only changes what is shown; it does not edit shelf membership or tracking status. The summaries are based on statuses saved in this browser, keep play and reading data local, and do not import or claim verified activity.

## v81: focused shelf exports

Open any collection and choose **Export shelf list** to download a shareable JSON of that shelf’s source-linked listing metadata. The export leaves out your private ratings, notes, taste tags, progress and session journal; it does not copy game files or media, and source license labels remain metadata rather than a rights determination. Existing full-library backup and restore are unchanged.

## v82: import a shared shelf

In **Collections**, choose **Import shared shelf JSON** to bring in a shelf exported by this app. It creates a new shelf and adds its source-linked listing metadata to your local library, matching already-loaded records by exact URL and keeping unmatched links as local imports with their source attribution. The importer ignores private ratings, notes, taste and avoid tags, progress, and session history; it does not download game files or media or change existing shelves. It accepts only this app’s versioned shelf export, up to 5 MB, and does not merge a share into an existing shelf. Source license labels remain metadata, not a rights determination.

## v83: release-year range for Wikidata

World Catalog adds optional “Year from” and “Year to” filters based only on release years recorded in its Wikidata metadata. Activating a range omits undated entries; on platform browsing, the count and filter apply to records loaded so far as additional pages are browsed, not the entire platform catalog. Platform links remain source statements, not compatibility verification, and no game files or media are copied.


## v84: shareable catalog searches

Copy a search link from the catalog to reopen the same source shelf, title prefix, and supported platform or Wikidata year range. The URL carries public catalog filters only; it never includes your backlog, ratings, notes, personal tags, progress or session log. Catalog source links and license context stay on each listing, and no game files or media are copied.

## v85: source-aware catalog sorting

World Catalog can reorder loaded results in source order, title A–Z, or by source-recorded year, newest or oldest first. Unknown years stay last; sorting does not change source records, and platform searches sort only records already loaded.

## v86: filter catalog results by your local games

The World Catalog’s My games control can show saved or unsaved titles, or titles at a chosen play/reading status. It reads the library already stored in this browser and filters loaded results only. Personal tracking is not added to copied catalog links or sent to a source.

## v87: ProbyGames identity and navigation

The site-wide shell, install metadata, icon, page title and navigation now use the ProbyGames identity and orient around Discover, Database, Play and My games. Existing routes, local data keys, export/restore formats and source links are retained. This is the first redesign slice, not a completed rewrite of every data view.

### MobyGames API and reuse assessment (checked 2026-11-28)

The [official API page](https://www.mobygames.com/info/api/) says API v1 is deprecated, available only to existing applications until at least March 2027, and points new apps to v2; the public page still documents v1. API requests require a private key, and the API plans page lists access and rate limits by subscription tier. Its FAQ requires credit and says clients cannot compete directly with MobyGames, repackage/resell its data, or claim the data as their own. The [Terms of Use](https://www.mobygames.com/info/terms/) prohibit scraping and other automated access without permission, and restrict reproduction/use of site content unless expressly authorized by the service or written permission from MobyGames and applicable rights holders.

Because ProbyGames is being redesigned as a game database and tracker, API use raises a material direct-competition restriction; this build therefore does not call MobyGames, scrape it, publish its data, or expose an API key. A future integration needs MobyGames’ written confirmation that this product and intended use are permitted, the applicable current v2 documentation/plan and authorized credentials, and a server-side key boundary (not a public static client). Until then, video/media modules must rely on separately licensed or user-provided material; the existing database continues to use its documented selected sources and licensing notices.


## v88: bounded cross-source search and API review

All-source search continues to query only selected public metadata endpoints (Internet Archive, Wikidata, and Title Screen in the standalone page; optional launcher integrations add GitHub and GitLab) when you submit a phrase. It is not an exhaustive database and does not fetch game files or videos. Internet Archive result totals describe a specific search query, not the number of games in that service; this project makes no claim that it is the largest game database. Other source counts are only reported where their publisher defines the counted records and snapshot date. The source directory now lists MobyGames as manual search only; query links go to its own search page, with no scraping, API calls, imported records, artwork, or video.

A review of official source terms and access docs found a small safe set for this static build: Wikidata structured metadata is CC0; use a descriptive User-Agent, observe its API etiquette and stop on 429/Retry-After. Title Screen offers a no-key, CORS-enabled JSON search API and publishes its facts under CC BY 4.0, requiring credit; use its dated archive for bulk reads rather than walking the API. Internet Archive Advanced Search is a public metadata endpoint, but its result-item licenses differ; a listing or search result does not grant rights to the underlying software or media. The app keeps these as metadata/links and does not mirror files.

Other candidates are not enabled: IGDB needs Twitch OAuth client credentials, documents no browser CORS, and limits calls to 4/second; commercial integration requires contacting IGDB, attribution is expected, and the docs do not grant a blanket image license. RAWG needs a key and per-page attribution/backlinks; its API docs describe the free plan as non-commercial while its ToS separately state limited commercial use, so use requires written clarification or a paid plan and rights review; RAWG disclaims ownership of its data/images and does not grant blanket media rights. MobyGames’ published terms bar direct competition and redistribution, so API use in this competing game database remains excluded without explicit written permission and current v2 terms. No credentials or static-client secrets were added.

Official references: [Wikidata data access](https://www.wikidata.org/wiki/Wikidata:Data_access/en), [Title Screen API](https://titlescreen.org/api) and [licence](https://titlescreen.org/about), [Internet Archive search API](https://archive.org/help/aboutsearch.htm), [IGDB docs](https://api-docs.igdb.com/), [RAWG API docs](https://rawg.io/apidocs) and [terms](https://rawg.io/tos_api), [MobyGames API](https://www.mobygames.com/info/api/) and [terms](https://www.mobygames.com/info/terms/). API limits and terms can change; this implementation relies only on its currently selected endpoints.


## v114: title fragments across faceted discovery

Advanced search can now match a case-insensitive literal title fragment across all matching direct video-game records, including when used alone. It searches English and multilingual Wikidata labels, not aliases, descriptions or other-language labels. Every chosen facet and date filter still intersects with the title, before pagination and ordering. Search links, local saved-search import/export and loaded-result exports retain the title. Existing saved filters and private libraries are preserved. No query is sent until Search games is pressed. Live coverage and availability depend on Wikidata.
