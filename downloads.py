"""The home page's downloads: the latest release's files, and the hero buttons and the Download section built from them.

release.yml and packaging/ fix the asset names (names()), so the page links the files by name, with the size the GitHub
API gives. A file the release lacks links to the release page instead, and a Linux way that needs a missing file is
left out.

Every link carries its file name in data-file: when a newer release is out than the page was built with, live.js
(on the home page) swaps the version in those names and takes the new links and sizes from the GitHub API. The line in
the head of index.html sets data-os on <html> from the platform, and the CSS then shows one hero button; without
scripts all three stay.
"""
import html
import json

PAGES = "https://maj113.github.io/MaiCord/repo/"
# Fingerprint of the repository signing key (packaging/README.md): the pacman steps trust only this key.
PACMAN_KEY = "27EFAD9C252F3E39887CA28EACB877AA84964FC8"
# MaiCord's README (Requirements) and the 0.9.0 release notes (Android, experimental); the APK's minimum is API 33
# (rules/android.txt).
SYSTEMS = {
    "windows": ("Windows", "Windows 10 (1809 or later) or 11, 64-bit", [
        "An Intel Haswell (2013), AMD Excavator (2015) or Zen (2017) processor, or newer. MaiCord says so and stops on an "
        "older one.",
        "A Direct3D 11 GPU with Tiled Resources Tier 1 and a WDDM 2.0 driver: NVIDIA Fermi, AMD GCN, Intel Broadwell or "
        "newer, with the maker's current driver."]),
    "linux": ("Linux", "x86-64, Linux 6.1 or later, Wayland", [
        "An x86-64 processor as on Windows (Intel Haswell, AMD Excavator or Zen, or newer).",
        "Linux 6.1 or later with io_uring enabled, and glibc 2.34 or later, or musl.",
        "A Wayland session: there is no X11 backend yet.",
        "OpenGL ES 3.1 over EGL: any current Mesa or NVIDIA driver."]),
    "android": ("Android", "Android 13 or later, 64-bit ARM (arm64)", [
        "A new build, less tested than the desktop clients: expect faults, and keep Discord's own app if you depend on it.",
        "Some phones' GPU drivers draw parts of MaiCord wrongly or crash. MaiCord fixes the Adreno, Mali and PowerVR "
        "faults it could test.",
        "To notify you while it is closed, MaiCord keeps its connection in a background service, \"Stay connected\". "
        "It uses some battery; turn it off in Settings &gt; Notifications.",
        "Not on Android yet: plugins, security keys (sign in with the QR code), Push to Talk and custom keybinds, title "
        "bar tabs, Registered Games, Streamer Mode and spoken notifications.",
        'Report a fault with the <a href="https://github.com/maj113/MaiCord/issues/new?template=3-bug-android.yml">'
        "Android bug form</a>. It shows how to capture the logcat that a driver fault needs."]),
}


def names(version):
    """The release's asset names, from release.yml and packaging/ (build_appimage.py, build_tarball.py, and
    tools/release/sign_android.ps1 for the APK)."""
    return {
        "windows": f"MaiCord-{version}-windows-x64.zip",
        "appimage": f"MaiCord-{version}-x86_64.AppImage",
        "appimage_musl": f"MaiCord-{version}-x86_64-musl.AppImage",
        "tarball": f"maicord-{version}-linux-x86_64.tar.gz",
        "tarball_musl": f"maicord-{version}-linux-x86_64-musl.tar.gz",
        "android": f"MaiCord-{version}-android-arm64.apk",
    }


def size_text(size):
    # Binary megabytes, labelled MB as Windows Explorer shows them; live.js writes them the same way.
    return f"{size / 1048576:.1f} MB"


def find(release):
    """{key: asset} for the files of names() that the release has; a missing one is None."""
    by_name = {a["name"]: a for a in release["assets"]}
    return {key: by_name.get(name) for key, name in names(release["tag_name"].lstrip("v")).items()}


def _link(asset, fallback, label, cls="", small=""):
    """A link to a release file with its size, or to `fallback` (the release page) when the release lacks it."""
    cls = f' class="{cls}"' if cls else ""
    if not asset:
        return f'<a{cls} href="{html.escape(fallback)}">{label}</a>'
    size = f' <small>{small}<span class="size">{size_text(asset["size"])}</span></small>'
    return (f'<a{cls} href="{html.escape(asset["browser_download_url"])}" data-file="{html.escape(asset["name"])}">'
            f"{label}{size}</a>")


def _file(asset):
    """The file's name as a link with its size, for running text."""
    return (f'<a href="{html.escape(asset["browser_download_url"])}" data-file="{html.escape(asset["name"])}">'
            f'<code>{html.escape(asset["name"])}</code></a> (<span class="size">{size_text(asset["size"])}</span>)')


def hero(assets, release_url):
    """The hero's download buttons, one per system; the CSS shows the visitor's."""
    out = []
    for key, system, small in (("windows", "windows", "zip · "), ("appimage", "linux", "AppImage · "),
                               ("android", "android", "Experimental · APK · ")):
        out.append(_link(assets[key], release_url, f"<span>Download for {SYSTEMS[system][0]}</span>",
                         f"button primary dl dl-{system}", small if assets[key] else ""))
    return "\n    ".join(out)


def structured_data(assets, version, date_iso, release_url):
    """The home page's schema.org data: one SoftwareApplication per system, with that system's download and its size."""
    systems = (("windows", "Windows 10, Windows 11 (64-bit)", "Windows"),
               ("appimage", "Linux (x86-64, Wayland)", "Linux"),
               ("android", "Android 13 or later (arm64), experimental", "Android"))
    graph = []
    for key, system, name in systems:
        asset = assets[key]
        app = {"@type": "SoftwareApplication", "name": f"MaiCord for {name}",
               "description": f"A lightweight, native Discord client for {name}, written in C++ and drawn on the GPU.",
               "applicationCategory": "CommunicationApplication", "operatingSystem": system,
               "softwareVersion": version, "datePublished": date_iso,
               "downloadUrl": asset["browser_download_url"] if asset else release_url,
               "url": "https://maicord.com/#" + ("linux" if key == "appimage" else key),
               "image": "https://maicord.com/og.png", "screenshot": "https://maicord.com/screenshots/hero.avif",
               "license": "https://www.mozilla.org/en-US/MPL/2.0/", "codeRepository": "https://github.com/maj113/MaiCord",
               "isAccessibleForFree": True,
               "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
        if asset:
            app["fileSize"] = size_text(asset["size"])
        graph.append(app)
    data = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")


def _commands(*lines):
    return f"<pre><code>{html.escape(chr(10).join(lines))}</code></pre>"


def _way(title, body):
    return f"<details><summary>{title}</summary>{body}</details>"


def ways(assets, repo):
    """The Linux ways to install besides the AppImage, as <details>."""
    out = [
        _way("One command, any distribution",
             "<p>Installs under <code>~/.local</code> without root, checks a signature and a SHA-256 before it unpacks "
             "anything, and updates itself.</p>" +
             _commands(f"curl -fsSL https://github.com/{repo}/releases/latest/download/install.sh | sh")),
        _way("Debian, Ubuntu, Mint (apt)",
             "<p>Adds the signed repository; <code>apt upgrade</code> keeps MaiCord current.</p>" +
             _commands(f"sudo curl -fsSLo /etc/apt/sources.list.d/maicord.sources {PAGES}maicord.sources && "
                       "sudo apt update && sudo apt install maicord")),
        _way("Fedora, openSUSE, RHEL and relatives (dnf)",
             "<p>On openSUSE, <code>zypper addrepo</code> the same file.</p>" +
             _commands(f"sudo curl -fsSLo /etc/yum.repos.d/maicord.repo {PAGES}maicord.repo && sudo dnf install maicord")),
        _way("Arch, Manjaro, EndeavourOS (pacman)",
             "<p>Imports and locally signs the repository key, then adds the signed repository.</p>" +
             _commands(f"curl -fsSL {PAGES}maicord.asc | sudo pacman-key --add -",
                       f"sudo pacman-key --lsign-key {PACMAN_KEY}",
                       f"printf '\\n[maicord]\\nSigLevel = Required\\nServer = {PAGES}arch/$arch\\n' | "
                       "sudo tee -a /etc/pacman.conf >/dev/null",
                       "sudo pacman -Syu maicord")),
    ]
    if assets["tarball"]:
        out.append(_way("Tarball", f"<p>{_file(assets['tarball'])}. Unpack it and run <code>./install.sh</code> to "
                                   "install under <code>~/.local</code> without root. It updates itself.</p>"))
    musl = [_file(a) for a in (assets["appimage_musl"], assets["tarball_musl"]) if a]
    if musl:
        out.append(_way("Alpine, Void, Chimera (musl)",
                        f"<p>{' and '.join(musl)}. The musl AppImage updates through AppImageUpdate; the musl tarball "
                        "does not update itself.</p>"))
    out.append(_way("Nix, NixOS", "<p>Builds from source.</p>" + _commands("nix run 'github:maj113/MaiCord?dir=packaging/nix'")))
    return "".join(out)


def _platform(system, button, steps, more_title, badge=""):
    name, short, more = SYSTEMS[system]
    items = "".join(f"<li>{i}</li>" for i in more)
    return (f'<article class="platform os-{system}" id="{system}"><h3>{name}{badge}</h3><p class="req">{short}</p>{button}'
            f'<ol class="steps">{"".join(f"<li>{s}</li>" for s in steps)}</ol>'
            f"<details><summary>{more_title}</summary><ul>{items}</ul></details></article>")


def section(assets, release_url, repo):
    """The Download section's body: a card per system, then the other ways to install on Linux."""
    cards = [
        _platform("windows", _link(assets["windows"], release_url, "<span>Download the zip</span>", "button primary"), [
            "Extract it anywhere you can write to, for example <code>%LOCALAPPDATA%\\Programs\\MaiCord</code>.",
            "Run <code>MaiCord.exe</code>. No installer or admin rights are needed."], "Requirements"),
        _platform("linux", _link(assets["appimage"], release_url, "<span>Download the AppImage</span>", "button primary"), [
            "Make it executable (<code>chmod +x MaiCord-*.AppImage</code>) and run it.",
            "Optional: run it once with <code>--integrate</code> to add the menu entry and the <code>discord://</code> "
            "handler.",
            'Or install it with one command or your package manager: <a href="#linux-ways">more ways</a>.'], "Requirements"),
        _platform("android", _link(assets["android"], release_url, "<span>Download the APK</span>", "button primary"), [
            "Open the APK on your phone or tablet. When Android asks, let your browser or file manager install unknown "
            "apps, then tap Install.",
            "MaiCord updates itself: Android asks you once to let MaiCord install apps, then to confirm each update. "
            "An APK that you build yourself can't use the updater."], "Before you install",
            ' <span class="badge">Experimental</span>'),
    ]
    return (f'<div class="platforms">{"".join(cards)}</div>\n'
            f'  <div class="ways" id="linux-ways"><h3>More ways to install on Linux</h3>{ways(assets, repo)}</div>')
