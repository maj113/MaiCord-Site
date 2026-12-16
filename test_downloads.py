#!/usr/bin/env python3
"""Self-check for downloads.py: the asset lookup, the hero buttons, the Download section and the structured data for a
release with and without Linux and Android files, and the line in the head of site/index.html that picks the visitor's
system from the user agent. Offline:

    python3 test_downloads.py
"""
import json
import os
import re
import sys

import downloads

BASE = "https://github.com/maj113/MaiCord/releases/download/v9.9.9/"
RELEASE = "https://github.com/maj113/MaiCord/releases/tag/v9.9.9"
LINUX = ("MaiCord-9.9.9-x86_64.AppImage", "MaiCord-9.9.9-x86_64-musl.AppImage", "maicord-9.9.9-linux-x86_64.tar.gz",
         "maicord-9.9.9-linux-x86_64-musl.tar.gz", "install.sh")
ANDROID = "MaiCord-9.9.9-android-arm64.apk"
# (navigator.userAgentData.platform, navigator.userAgent) -> the data-os the head of index.html sets.
VISITORS = [
    (("Android", "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile "
                 "Safari/537.36"), "android"),
    (("", "Mozilla/5.0 (Android 14; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0"), "android"),
    (("Android", "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
                 "Safari/537.36"), "android"),
    (("Windows", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
                 "Safari/537.36"), "windows"),
    (("", "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"), "linux"),
    (("", "Mozilla/5.0 (X11; Linux aarch64; rv:133.0) Gecko/20100101 Firefox/133.0"), "other"),
    (("Chrome OS", "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
                   "Safari/537.36"), "other"),
    (("", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
          "Version/18.1 Mobile/15E148 Safari/604.1"), "other"),
]


def detector():
    """The data-os choice of site/index.html's head as a function of (platform, user agent): its regex tests in order,
    each with its result, then the fallback. The patterns are plain enough that Python's re reads them as JavaScript does."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "index.html"), encoding="utf-8") as f:
        line = next(text for text in f if "dataset.os=" in text)
    chain = line.split("dataset.os=", 1)[1].split("}catch", 1)[0]
    tests = [(re.compile(pattern, re.I if flags else 0), result)
             for pattern, flags, result in re.findall(r'/((?:\\.|[^/])+)/(i?)\.test\(p\)\?"(\w+)":', chain)]
    fallback = re.search(r':"(\w+)"$', chain)[1]
    return lambda platform, agent: next((result for pattern, result in tests
                                         if pattern.search(f"{platform} {agent}")), fallback)


def release(*names):
    return {"tag_name": "v9.9.9", "assets": [{"name": n, "size": 1048576 * 5 + 524288, "browser_download_url": BASE + n}
                                              for n in ("MaiCord-9.9.9-windows-x64.zip", "SHA256SUMS.txt", *names)]}


def main():
    # A release with only the Windows zip: the Linux and Android buttons lead to the release page, with no size and no
    # file name for live.js to swap, and only the ways that need no file of the release are offered.
    old = downloads.find(release())
    assert old["windows"] and not any(old[k] for k in old if k != "windows"), "only the Windows asset is found"
    hero = downloads.hero(old, RELEASE)
    assert f'class="button primary dl dl-linux" href="{RELEASE}">' in hero and "AppImage" not in hero, hero
    assert f'class="button primary dl dl-android" href="{RELEASE}">' in hero and "APK" not in hero, hero
    assert (f'href="{BASE}MaiCord-9.9.9-windows-x64.zip" data-file="MaiCord-9.9.9-windows-x64.zip"' in hero and
            '<span class="size">5.5 MB</span>' in hero), hero
    page = downloads.section(old, RELEASE, "maj113/MaiCord")
    assert "MaiCord.exe" in page and "Wayland" in page and "Android 13" in page
    assert "install.sh | sh" in page and "maicord.sources" in page and "Tarball" not in page and "musl)" not in page

    # A release with the Linux files and the APK: every button links its file with the size, and every way is listed.
    new = downloads.find(release(*LINUX, ANDROID))
    assert all(new.values()), new
    hero = downloads.hero(new, RELEASE)
    assert f'href="{BASE}MaiCord-9.9.9-x86_64.AppImage"' in hero and "AppImage · <span" in hero and RELEASE not in hero
    assert f'class="button primary dl dl-android" href="{BASE}{ANDROID}" data-file="{ANDROID}"' in hero, hero
    page = downloads.section(new, RELEASE, "maj113/MaiCord")
    assert 'id="android"' in page and BASE + ANDROID in page and "Experimental" in page and "install unknown apps" in page
    assert "curl -fsSL https://github.com/maj113/MaiCord/releases/latest/download/install.sh | sh" in page
    assert BASE + "maicord-9.9.9-linux-x86_64.tar.gz" in page and BASE + "MaiCord-9.9.9-x86_64-musl.AppImage" in page
    for text in ("maicord.sources", "maicord.repo", "pacman-key --lsign-key " + downloads.PACMAN_KEY, "sudo pacman -Syu maicord"):
        assert text in page, text
    assert "SigLevel = Required" in page and "arch/$arch" in page

    # The structured data names each system's file and size, and the release page for a file the release lacks.
    apps = json.loads(downloads.structured_data(new, "9.9.9", "2026-12-16", RELEASE))["@graph"]
    assert [a["downloadUrl"] for a in apps] == [BASE + "MaiCord-9.9.9-windows-x64.zip", BASE + LINUX[0], BASE + ANDROID]
    assert all(a["fileSize"] == "5.5 MB" and a["softwareVersion"] == "9.9.9" for a in apps), apps
    apps = json.loads(downloads.structured_data(old, "9.9.9", "2026-12-16", RELEASE))["@graph"]
    assert apps[2]["downloadUrl"] == RELEASE and "fileSize" not in apps[2], apps[2]

    # The musl names are not mistaken for the glibc ones.
    only_musl = downloads.find(release("MaiCord-9.9.9-x86_64-musl.AppImage"))
    assert not only_musl["appimage"] and only_musl["appimage_musl"]

    # The visitor's system: Android first (an Android tablet in desktop mode still reports its platform), then the
    # systems without a build, then Windows and Linux.
    pick = detector()
    for (platform, agent), expected in VISITORS:
        assert pick(platform, agent) == expected, (platform, agent, pick(platform, agent), expected)
    print("Downloads: ok")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        sys.exit(f"Downloads: FAILED: {error}")
