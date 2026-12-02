# MaiCord website

The website for [MaiCord](https://github.com/maj113/MaiCord), a lightweight,
native Discord client for Windows and Linux: https://maicord.com/

Static HTML and inline CSS, no web fonts, and one inline script per page for
the theme picker and the backdrop (plus the filters, the copy button and the
install hint on the catalog pages, and, in the head of the home page, one line
that reads the platform for the download buttons). Every page is readable
without scripts.
The picker keeps the chosen theme in `localStorage` under `theme` and nothing
else. The backdrop's stars and comets are MaiCord's own effect shader ported to
WebGL 2; without scripts the page shows the default theme with static stars.
The theme colours come from `theme_tokens.py`, a port of the client's theme
maths: run it to print the CSS and a contrast table. The site's own brand
(the flat themes' violet `#7C3AED` buttons, their hover and active shades and
the link colours) is kept apart from the ported client palettes there.

The pages:

- `/`: `site/index.html`, a template. `build.py` fills its `{{placeholders}}`
  with the latest release, its downloads, CI status and recent changelogs from
  the GitHub API, and with the catalog section and navigation below. The size
  on disk is summed from the release zip's directory, read with HTTP range
  requests.

  `downloads.py` makes the download buttons and the Install section from the
  release's assets, which `release.yml` names (`MaiCord-<v>-windows-x64.zip`,
  `MaiCord-<v>-x86_64.AppImage` and `-musl`, `maicord-<v>-linux-x86_64[-musl].tar.gz`,
  `install.sh`, `MaiCord-<v>-android-arm64.apk`): the page links each by name with its size from the API, and
  leaves out what the release lacks. Until a release has Linux files (or an
  APK) the Linux (or Android) button leads to the releases page and the Install
  section says so. The apt,
  dnf and pacman repositories (`maj113.github.io/MaiCord/repo/`) are probed
  with one HEAD request each, so their commands appear once they are
  published. All downloads are in the HTML; a line in the head sets
  `data-os` on `<html>` from `navigator.userAgentData.platform` and the user
  agent (nothing is sent anywhere) and the CSS shows one hero button, or all
  with a note for other systems. On Android it shows the APK, with a link to
  the Windows and Linux downloads in the Install section, where the Android
  card comes first. Without scripts all stay. `test_downloads.py` checks that
  line against a list of user agents. Names and sizes
  come from the release, so the hourly run is all it takes after a release:
  nothing in `release.yml` is needed. To see the page of a release with Linux
  or Android files before it exists: `build.py --releases FILE --repositories all`, where
  FILE is the API's release list with those assets added.
- `/plugins`, `/themes`, `/effects` and a detail page per item, `/plugins/develop`
  and `/effects/develop` (the developer guides) and `404.html`: generated from
  MaiCord's signed catalog and the guides. `CATALOG.md` describes them.
- The backdrop and theme-picker script (`catalog-assets/site.js`) and the
  frame CSS (`catalog-assets/chrome.css`: focus rings, skip link, navigation,
  picker, backdrop) are shared by the home page and the catalog pages;
  `build.py` places them into both, so there is one copy of each.

`card.py` draws the link preview cards with the bundled Inter fonts (SIL Open
Font License, `fonts/OFL.txt`): `og.png` with the latest release details
(~14 KB), the `apple-touch-icon.png`, and one card per catalog page with its
name, kind, summary and preview. `images.py` makes AVIF variants of the
catalog's PNG previews and loops. The finished site goes to `_site/`. Preview
it locally:

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python build.py   # then open _site/index.html

A full build takes about 45 seconds, nearly all of it AVIF encoding. The build
fails when a link, image, `srcset` candidate, `#fragment` or sitemap entry of
the result leads nowhere (`check_site.py`, which also runs on its own:
`python3 check_site.py _site`). The offline tests (`test_catalog_keys.py`,
`test_catalog_linux.py`, `test_downloads.py`, `test_theme_tokens.py`) run in
the workflow before every build.

`site/screenshots/` holds renderer captures from MaiCord's opt-in showcase
probe (`tests/integration/showcase_probe.cpp`) with invented data, as AVIF at
1x and 2x. The hero is an animated AVIF loop (`hero-live`) whose first frame is
the still shown for reduced motion. Shots are 1440x900 DIPs of a window with
8 DIP corners, so the page scales the corner radius with the picture.

`guides/` holds copies of MaiCord's SDK guide
(`include/maicord/sdk/README.md`) and effect guide
(`samples/effects/README.md`), and `guides/source.json` the MaiCord commit they
were copied at; `guide.py` renders them at build time. The pages name that
commit, so a change to the guides in the MaiCord repository reaches the site
only when you refresh them:

    python3 sync_guides.py ../MaiCord [commit]     # then commit guides/

The renderer reads the guides' Markdown subset (headings, lists, tables, fenced
code, `code`, bold, italic, https links) and nothing else. `GUIDES` in
`catalog_pages.py` names the section ids the "jump to" chips link to; the build
fails if a guide drops one of them.

`.github/workflows/pages.yml` builds and deploys on every push to `master` and
checks hourly for new releases or CI results, deploying only when the page
changed (Settings > Pages > Source: GitHub Actions). The custom domain is set
in Settings > Pages.

The update channels the client polls are served separately, from the MaiCord
repository's own Pages site at `maj113.github.io/MaiCord/`, and are not part
of this repository. Keep custom domains off the MaiCord repository and off any
`maj113.github.io` user site: the client fetches updates only from that
address, and a redirect there would stop updates for every installed client.

## Release checklist (0.6.0)

Until the release the catalog pages are built from the sample catalog
(`catalog-fixture.json`, signed with a throwaway key): they say so, they are
`noindex`, and the sitemap leaves them out. To publish the real catalog:

1. The catalog repository (`maj113/MaiCord-plugins`) has published its signed
   index to `https://maj113.github.io/MaiCord-plugins/` (`index-3.json`,
   `index-3.json.sig`, `details/`, `previews/`).
2. In this repository's Settings > Secrets and variables > Actions > Variables,
   add both `MAICORD_PLUGIN_CATALOG_PUBLIC_KEY` and
   `MAICORD_PLUGIN_CATALOG_NEXT_PUBLIC_KEY`: the 130 hex digits of the catalog's
   current and next public keys, the same values MaiCord is built with. The build
   accepts a signature under either, as the client does, so a key rotation never
   stops the deploy. Variables are per repository: set them here as well as in
   the catalog repository. The build fails without the first and warns without
   the second. `python3 test_catalog_keys.py` checks the rule offline and runs in
   the workflow before every build.
3. Rehearse: Actions > Deploy > Run workflow with catalog `live` and Deploy off.
   The run builds against the live catalog, verifies its signature and checks
   every link, and publishes nothing. A bad signature, an expired index, a
   missing key or a broken link fails it.
4. Flip the switch: change `'fixture'` to `'live'` in the `CATALOG:` line of
   `.github/workflows/pages.yml` (or set the repository variable
   `MAICORD_SITE_CATALOG` to `live`, which needs no commit).
5. Merge to `master`. The push deploys, and the hourly runs keep the pages
   current from then on. Check `https://maicord.com/plugins/`: no sample-data
   note, and `https://maicord.com/sitemap.xml` lists the listings and every
   item.
6. Later, delete `catalog-fixture.json`, `catalog-fixture/` and the fixture
   notes in `catalog_pages.py` and `CATALOG.md`, once nothing needs them.
7. Refresh the developer guides if MaiCord's changed since
   `guides/source.json` (`sync_guides.py`, above), and check that the home page
   still shows its chosen items: `HOME_PLUGINS` and `HOME_EFFECTS` in
   `catalog_pages.py`. An item the catalog no longer lists is left out, with a
   warning in the build log.
8. Publish MaiCord 0.6.0 before the flip, or with it: the home page's download
   is the latest stable release, and an older client cannot install from the
   catalog pages.

The slug `develop` is reserved: `/plugins/develop` and `/effects/develop` are
the guides, so the build fails on a catalog item with that slug. The catalog
repository should refuse it too.

## Release checklist (0.6.7, the first with Linux)

The home page, the Install section and the catalog markers are built for both
systems, and fall back until the Linux files exist. After MaiCord 0.6.7 is
published (the hourly run, or Actions > Deploy > Run workflow, picks it up):

1. Open `https://maicord.com/` on Linux (or with the user agent changed): the
   hero shows "Download for Linux" with the AppImage's size, the Install
   section lists the AppImage steps and the other ways, and each link
   downloads. The build log of the run says `has no Linux AppImage` while the
   release lacks one.
2. The asset names are fixed in `downloads.names()`; a name that `release.yml`
   or `packaging/` changes must change there too, or the page treats the file
   as missing (the Linux button then leads to the releases page).
3. The package repository ways (apt, dnf, pacman) appear when
   `maj113.github.io/MaiCord/repo/` serves `maicord.sources`, `maicord.repo`,
   `maicord.asc` and `arch/x86_64/maicord.db` (the release's `repository`
   job). The pacman key fingerprint is `downloads.PACMAN_KEY`: change it with
   the key.
4. The "Windows & Linux" and "Windows only" markers on the catalog pages need
   `index-4.json` and its signature on the catalog's Pages site; until it is
   published the build says so and the pages show no marker. The Nix line
   (`nix run 'github:maj113/MaiCord?dir=packaging/nix'`) is on the page once
   the release has the AppImage; when nixpkgs has MaiCord, change it to
   `nix run nixpkgs#maicord`.
5. The figures (first frame, memory, idle CPU) and their footnote in
   `site/index.html` are measurements of one machine; repeat them
   (`tools\perf\run_perf.ps1 -ProductionStartup` on Windows, a Linux client
   run with `tools/linux_memory_report.py`) when they change.

## Release checklist (0.9.0, the first with Android)

The hero and the Install section have an Android button and card, which lead
to the releases page until a release has `MaiCord-<v>-android-arm64.apk`
(`release.yml`'s `android` job, on while MaiCord's repository variable
`MAICORD_ANDROID_RELEASES` is `true`). After MaiCord 0.9.0 is published:

1. Open `https://maicord.com/` on an Android phone: the hero shows only
   "Download for Android" with the APK's size and the "On a computer?" link,
   the Install section starts with the Android card, and the APK downloads.
   The build log says `has no Android APK` while the release lacks one.
2. On Windows and Linux the hero still shows only that system's button.
3. Then add Android to the copy that names the systems: the title and the
   lead of the hero, the line below it, the description and the link card.
