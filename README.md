# MaiCord website

The website for [MaiCord](https://github.com/maj113/MaiCord), a lightweight,
native Discord client for Windows, Linux and (experimental) Android:
https://maicord.com/

Static HTML with inline CSS, the system's own fonts, and one inline script per
page for the theme picker and the backdrop (plus, on the home page, the live
release data below and one line in the head that reads the platform for the
download button, and on the catalog pages the filters, the copy button and the
install hint). Every page is readable and every download works without scripts.
The picker keeps the chosen theme in `localStorage` under `theme` and nothing
else. The backdrop's stars and comets are MaiCord's own effect shader ported to
WebGL 2; without scripts the page shows the default theme with static stars.
The theme colours come from `theme_tokens.py`, a port of the client's theme
maths: run it to print the CSS and a contrast table. The site's own brand
(the flat themes' violet `#7C3AED` buttons, their hover and active shades and
the link colours) is kept apart from the ported client palettes there.

The layout is phone first: one column, then wider grids from 700 and 1000
pixels. The shared frame (base type, buttons, code, navigation, picker,
backdrop and footer) is `catalog-assets/chrome.css` and `footer_html()` in
`catalog_pages.py`; `build.py` places them into the home page and the catalog
pages, so there is one copy of each.

The pages:

- `/`: `site/index.html`, a template. `build.py` fills its `{{placeholders}}`
  with the latest release (its downloads, its release notes and links to the
  two before it) from the GitHub API, and with the catalog section and
  navigation below. The size of the program is summed from the release zip's
  directory, read with HTTP range requests.

  `downloads.py` makes the download buttons and the Download section from the
  release's assets, which `release.yml` names (`MaiCord-<v>-windows-x64.zip`,
  `MaiCord-<v>-x86_64.AppImage` and `-musl`, `maicord-<v>-linux-x86_64[-musl].tar.gz`,
  `MaiCord-<v>-android-arm64.apk`): the page links each by name with its size
  from the API, and a file the release lacks links to the release page. The
  asset names are fixed in `downloads.names()`; a name that `release.yml` or
  `packaging/` changes must change there too. The pacman key fingerprint is
  `downloads.PACMAN_KEY`: change it with the key. The requirements are
  `downloads.SYSTEMS`, from MaiCord's README and the Android release notes.
  `downloads.structured_data()` writes the page's schema.org data from the same
  assets: one `SoftwareApplication` per system with its download, size,
  version and date.

  All downloads are in the HTML. A line in the head sets `data-os` on `<html>`
  from `navigator.userAgentData.platform` and the user agent (nothing is sent
  anywhere), and the CSS shows the hero button for that system, or all three
  with a note on other systems. Without scripts all three stay.

  `catalog-assets/live.js` keeps the page current between builds. It reads
  MaiCord's signed update manifests (`maj113.github.io/MaiCord/updates/p2/`,
  static files with open CORS): when the stable manifest names a newer release
  than the page was built with (`data-build` on `<html>`, the manifests'
  version number), it asks the GitHub API for that release and swaps the
  version in every `data-file` name, the links, the sizes and the date, and
  shows a note in What's new. It also names the preview channel's latest build.
  When a request fails, the page keeps what it was built with.

  To see the page of a release before it exists: `build.py --releases FILE`,
  where FILE is the API's release list with the release added.
- `/plugins`, `/themes`, `/effects` and a detail page per item, `/plugins/develop`
  and `/effects/develop` (the developer guides) and `404.html`: generated from
  MaiCord's signed catalog and the guides. `CATALOG.md` describes them.

`card.py` draws the link preview cards with the bundled Inter fonts (SIL Open
Font License, `fonts/OFL.txt`): `og.png` (~14 KB, with no version on it, so a
preview that a chat app keeps stays true), the `apple-touch-icon.png`, and one
card per catalog page with its name, kind, summary and preview. `images.py`
makes AVIF variants of the catalog's PNG previews and loops. The finished site
goes to `_site/`. Preview it locally:

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python build.py   # then serve _site/, e.g. python3 -m http.server -d _site

A full build takes about a minute, nearly all of it AVIF encoding. The build
fails when a link, image, `srcset` candidate, `#fragment` or sitemap entry of
the result leads nowhere (`check_site.py`, which also runs on its own:
`python3 check_site.py _site`). The offline tests (`test_catalog_keys.py`,
`test_catalog_linux.py`, `test_downloads.py`, `test_theme_tokens.py`) run in
the workflow before every build.

`site/screenshots/` holds renderer captures from MaiCord's opt-in showcase
probe (`tests/integration/showcase_probe.cpp`) with invented data, as AVIF at
1x and 2x. The hero is an animated AVIF loop (`hero-live`) whose first frame is
the still shown for reduced motion. Shots are 1440x900 DIPs of a window with
8 DIP corners, so the page scales the corner radius with the picture. The
figures under the hero and their footnote come from the measured numbers in
MaiCord's README; change them when those change.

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

## Deploys

`.github/workflows/pages.yml` builds and deploys on every push to `master`,
on a manual run (Actions > Deploy > Run workflow, which can also pick the
catalog source and build without deploying), and once a day at 04:41 UTC
(Settings > Pages > Source: GitHub Actions). The daily run bakes a new release
into the page (its release notes, and the fallback without scripts) and picks
up a new catalog index; it deploys only when the home page or a catalog listing
changed. A release needs no deploy: `live.js` shows it at once. For a new
catalog item to appear before the next daily run, run the workflow by hand.
The custom domain is set in Settings > Pages.

The update channels the client polls are served separately, from the MaiCord
repository's own Pages site at `maj113.github.io/MaiCord/`, and are not part
of this repository. Keep custom domains off the MaiCord repository and off any
`maj113.github.io` user site: the client fetches updates only from that
address, and a redirect there would stop updates for every installed client.

## The catalog

The catalog pages are built from the signed index that `maj113/MaiCord-plugins`
publishes on `https://maj113.github.io/MaiCord-plugins/` (`--catalog live`, the
workflow's default). The build verifies its signature under either of the
public keys in this repository's Actions variables
`MAICORD_PLUGIN_CATALOG_PUBLIC_KEY` and `MAICORD_PLUGIN_CATALOG_NEXT_PUBLIC_KEY`
(the 130 hex digits of the catalog's current and next keys, the values MaiCord
is built with), so a key rotation never stops the deploy. The build fails
without the first and warns without the second; `python3 test_catalog_keys.py`
checks the rule offline. The repository variable `MAICORD_SITE_CATALOG` set to
`fixture` builds from the sample catalog instead (`catalog-fixture.json`,
signed with a throwaway key): those pages say so, they are `noindex`, and the
sitemap leaves them out. Local builds use the sample catalog unless you pass
`--catalog live` and the keys.

The home page shows chosen items: `HOME_PLUGINS` and `HOME_EFFECTS` in
`catalog_pages.py`. An item the catalog no longer lists is left out, with a
warning in the build log. The "Windows & Linux" and "Windows only" markers come
from `index-4.json`. The slug `develop` is reserved: `/plugins/develop` and
`/effects/develop` are the guides, so the build fails on a catalog item with
that slug. The catalog repository should refuse it too.
