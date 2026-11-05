#!/usr/bin/env python3
"""Self-check for downloads.py: the asset lookup, the hero buttons and the Install section for a release with and
without Linux files, and the repository probe (a 404 is "not published", any other failure raises). Offline:

    python3 test_downloads.py
"""
import io
import sys
import urllib.error

import downloads

BASE = "https://github.com/maj113/MaiCord/releases/download/v9.9.9/"
RELEASES = "https://github.com/maj113/MaiCord/releases"
LINUX = ("MaiCord-9.9.9-x86_64.AppImage", "MaiCord-9.9.9-x86_64-musl.AppImage", "maicord-9.9.9-linux-x86_64.tar.gz",
         "maicord-9.9.9-linux-x86_64-musl.tar.gz", "install.sh")


def release(*names):
    return {"tag_name": "v9.9.9", "assets": [{"name": n, "size": 1048576 * 5 + 524288, "browser_download_url": BASE + n}
                                              for n in ("MaiCord-9.9.9-windows-x64.zip", "SHA256SUMS.txt", *names)]}


def install(assets, repositories):
    return downloads.install(assets, repositories, "9.9.9", "https://github.com/maj113/MaiCord/releases/tag/v9.9.9", RELEASES,
                             "maj113/MaiCord")


def main():
    none = {key: False for key in downloads.REPOSITORIES}
    every = {key: True for key in downloads.REPOSITORIES}

    # A release with only the Windows zip: the Linux button leads to the releases page and nothing else is offered.
    old = downloads.find(release())
    assert old["windows"] and not any(old[k] for k in old if k != "windows"), "only the Windows asset is found"
    hero = downloads.hero(old, RELEASES)
    assert f'class="button primary dl-linux" href="{RELEASES}"' in hero and "AppImage" not in hero, hero
    assert BASE + "MaiCord-9.9.9-windows-x64.zip" in hero and "5.5 MB" in hero
    page = install(old, none)
    assert "has no Linux build" in page and "Other ways" not in page and "AppImage" not in page
    assert "MaiCord.exe" in page and "Wayland" in page

    # A release with the Linux files: the AppImage button and every file-based way; repository ways only when probed.
    new = downloads.find(release(*LINUX))
    assert all(new.values()), new
    hero = downloads.hero(new, RELEASES)
    assert BASE + "MaiCord-9.9.9-x86_64.AppImage" in hero and "AppImage · 5.5 MB" in hero and f'href="{RELEASES}"' not in hero
    page = install(new, none)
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
