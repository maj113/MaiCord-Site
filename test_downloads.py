#!/usr/bin/env python3
"""Self-check for downloads.py: the asset lookup, the hero buttons and the Install section for a release with and
without Linux and Android files, the repository probe (a 404 is "not published", any other failure raises), and the
line in the head of site/index.html that picks the visitor's system from the user agent. Offline:

    python3 test_downloads.py
"""
import io
import os
import re
import sys
import urllib.error

import downloads

BASE = "https://github.com/maj113/MaiCord/releases/download/v9.9.9/"
RELEASES = "https://github.com/maj113/MaiCord/releases"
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


def install(assets, repositories):
    return downloads.install(assets, repositories, "9.9.9", "https://github.com/maj113/MaiCord/releases/tag/v9.9.9", RELEASES,
                             "maj113/MaiCord")


def main():
    none = {key: False for key in downloads.REPOSITORIES}
    every = {key: True for key in downloads.REPOSITORIES}

    # A release with only the Windows zip: the Linux and Android buttons lead to the releases page and nothing else is
    # offered.
    old = downloads.find(release())
    assert old["windows"] and not any(old[k] for k in old if k != "windows"), "only the Windows asset is found"
    hero = downloads.hero(old, RELEASES)
    assert f'class="button primary dl-linux" href="{RELEASES}"' in hero and "AppImage" not in hero, hero
    assert f'class="button primary dl-android" href="{RELEASES}"' in hero and "APK" not in hero, hero
    assert BASE + "MaiCord-9.9.9-windows-x64.zip" in hero and "5.5 MB" in hero
    page = install(old, none)
    assert "has no Linux build" in page and "Other ways" not in page and "AppImage" not in page
    assert "has no Android build" in page and ".apk" not in page
    assert "MaiCord.exe" in page and "Wayland" in page

    # A release with the Linux files and the APK: the AppImage and APK buttons and every file-based way; repository
    # ways only when probed.
    new = downloads.find(release(*LINUX, ANDROID))
    assert all(new.values()), new
    hero = downloads.hero(new, RELEASES)
    assert BASE + "MaiCord-9.9.9-x86_64.AppImage" in hero and "AppImage · 5.5 MB" in hero and f'href="{RELEASES}"' not in hero
    assert f'class="button primary dl-android" href="{BASE}{ANDROID}"' in hero and "APK · 5.5 MB" in hero, hero
    page = install(new, none)
    assert f'class="card os os-android"' in page and BASE + ANDROID in page and "Android 13" in page
    assert "curl -fsSL https://github.com/maj113/MaiCord/releases/latest/download/install.sh | sh" in page
    assert BASE + "maicord-9.9.9-linux-x86_64.tar.gz" in page and BASE + "MaiCord-9.9.9-x86_64-musl.AppImage" in page
    assert "apt" not in page and "dnf" not in page and "pacman" not in page, "repositories that do not answer are left out"
    page = install(new, every)
    for text in ("maicord.sources", "maicord.repo", "pacman-key --lsign-key " + downloads.PACMAN_KEY, "sudo pacman -Syu maicord"):
        assert text in page, text
    assert "SigLevel = Required" in page and "arch/$arch" in page
    page = install(new, dict(every, pacman=False))
    assert "pacman" not in page, "the pacman steps need the key and the database"

    # The musl names are not mistaken for the glibc ones.
    only_musl = downloads.find(release("MaiCord-9.9.9-x86_64-musl.AppImage"))
    assert not only_musl["appimage"] and only_musl["appimage_musl"]

    # The visitor's system: Android first (an Android tablet in desktop mode still reports its platform), then the
    # systems without a build, then Windows and Linux.
    pick = detector()
    for (platform, agent), expected in VISITORS:
        assert pick(platform, agent) == expected, (platform, agent, pick(platform, agent), expected)

    # probe(): 200 is published, 404 is not, anything else raises.
    responses = {}

    def fake(request, timeout):
        answer = responses[request.full_url]
        if answer == 200:
            return io.BytesIO(b"")
        raise urllib.error.HTTPError(request.full_url, answer, "x", {}, None)
    real, downloads.urllib.request.urlopen = downloads.urllib.request.urlopen, fake
    try:
        files = {"apt": "maicord.sources", "dnf": "maicord.repo"}
        responses.update({downloads.PAGES + "maicord.sources": 200, downloads.PAGES + "maicord.repo": 404})
        assert downloads.probe(files) == {"apt": True, "dnf": False}
        responses[downloads.PAGES + "maicord.repo"] = 503
        try:
            downloads.probe(files)
        except urllib.error.HTTPError:
            pass
        else:
            raise AssertionError("a server error must not read as 'not published'")
    finally:
        downloads.urllib.request.urlopen = real
    print("Downloads: ok")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        sys.exit(f"Downloads: FAILED: {error}")
