"""The home page's downloads: which of the latest release's files exist, and the
hero buttons and the Install section built from them.

release.yml and packaging/ fix the asset names (names()), so the page links the
files by name, with the size the GitHub API gives, and leaves out what the
release does not have: a release without a Linux or an Android build gets a
button for that system that leads to the releases page, and a way to install
that needs a file or a repository the build cannot find is not listed. The
package repositories (REPOSITORIES, on PAGES) go live with a release's
repository job, not with the release, so each is probed with one HEAD request.
The hourly build picks all of this up when it appears.

The page itself picks nothing: every download is in the HTML. A line in the head
of index.html sets data-os on <html> from the platform and the CSS then shows
one hero button (on Android the APK, with a link to the desktop downloads below);
without scripts all stay.
"""
import html
import urllib.error
import urllib.request

PAGES = "https://maj113.github.io/MaiCord/repo/"
# The files that show a repository is published (packaging/repo/build_repo.py), by the way to install from it.
REPOSITORIES = {"apt": "maicord.sources", "dnf": "maicord.repo", "pacman-key": "maicord.asc", "pacman": "arch/x86_64/maicord.db"}
# Fingerprint of the repository signing key (packaging/README.md): the pacman steps trust only this key.
PACMAN_KEY = "27EFAD9C252F3E39887CA28EACB877AA84964FC8"
REQUIREMENTS = {
    "windows": "Requires Windows 10 or 11 (64-bit), an Intel Haswell (2013), AMD Excavator (2015) or Zen (2017) processor "
               "or newer, and a GPU with Direct3D 11 support.",
    "linux": "Requires x86-64 Linux (an Intel Haswell, AMD Excavator or Zen processor or newer) with kernel 6.1 or "
             "newer, a Wayland session (no X11 yet), "
             "OpenGL ES 3.1 (any current Mesa or NVIDIA driver) and glibc 2.34 or newer, or musl.",
    "android": "Requires Android 13 or newer on a 64-bit ARM (arm64) phone or tablet.",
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
        "installer": "install.sh",
        "android": f"MaiCord-{version}-android-arm64.apk",
    }


def size_text(size):
    # Binary megabytes, labelled MB as Windows Explorer shows them.
    return f"{size / 1048576:.1f} MB"


def find(release):
    """{key: asset} for the files of names() that the release has; a missing one is None."""
    by_name = {a["name"]: a for a in release["assets"]}
    return {key: by_name.get(name) for key, name in names(release["tag_name"].lstrip("v")).items()}


def probe(files=None):
    """{key: bool}: whether each repository file answers. A missing file (404) is False; any other failure
    raises, so a network error keeps the last deployed page instead of dropping the rows from it."""
    found = {}
    for key, path in (REPOSITORIES if files is None else files).items():
        request = urllib.request.Request(PAGES + path, method="HEAD", headers={"User-Agent": "maicord-site-build"})
        try:
            with urllib.request.urlopen(request, timeout=30):
                found[key] = True
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            found[key] = False
    return found


def _url(asset):
    return html.escape(asset["browser_download_url"])


def _file(asset):
    size = size_text(asset["size"]).replace(" ", "&nbsp;")
    return f'<a href="{_url(asset)}"><code>{html.escape(asset["name"])}</code></a> ({size})'


def hero(assets, releases_url):
    """The download buttons of the hero: Windows, Linux (the AppImage) and Android (the APK); Linux or Android leads
    to the releases page while the release has no build for it."""
    def button(kind, asset, small):
        if not asset:
            return (f'<a class="button primary dl-{kind}" href="{html.escape(releases_url)}">'
                    f'<span>{kind.capitalize()}</span> <small>all releases</small></a>')
        return (f'<a class="button primary dl-{kind}" href="{_url(asset)}"><span>Download <span class="wide">for </span>'
                f'{kind.capitalize()}</span> <small>{small}{size_text(asset["size"])}</small></a>')
    return "\n    ".join((button("windows", assets["windows"], ""), button("linux", assets["appimage"], "AppImage · "),
                          button("android", assets["android"], "APK · ")))


def stat(assets):
    """The first of the home page's figures: the download sizes."""
    windows, linux = assets["windows"], assets["appimage"]
    if not linux:
        return f'<div><b>{size_text(windows["size"])}</b><span>portable download</span></div>'
    return (f'<div><b>{size_text(windows["size"])} · {size_text(linux["size"])}</b>'
            '<span>portable download, Windows zip · Linux AppImage</span></div>')


def _way(title, body):
    return f"<details><summary>{title}</summary>{body}</details>"


def _commands(*lines):
    return f"<pre><code>{html.escape(chr(10).join(lines))}</code></pre>"


def ways(assets, repositories, repo):
    """The Linux ways to install besides the AppImage, as <details>: only those whose file or repository exists."""
    out = []
    if assets["installer"]:
        out.append(_way(
            "One-line installer, any distribution",
            "<p>Installs under <code>~/.local</code> with no root, checks a signature and a SHA-256 before it unpacks "
            "anything, and updates itself.</p>" +
            _commands(f"curl -fsSL https://github.com/{repo}/releases/latest/download/install.sh | sh")))
    if repositories["apt"]:
        out.append(_way(
            "Debian, Ubuntu, Mint (apt)",
            "<p>Adds the signed repository; <code>apt upgrade</code> keeps MaiCord current.</p>" +
            _commands(f"sudo curl -fsSLo /etc/apt/sources.list.d/maicord.sources {PAGES}maicord.sources && "
                      "sudo apt update && sudo apt install maicord")))
    if repositories["dnf"]:
        out.append(_way(
            "Fedora, openSUSE, RHEL and relatives (dnf)",
            "<p>On openSUSE, <code>zypper addrepo</code> the same file.</p>" +
            _commands(f"sudo curl -fsSLo /etc/yum.repos.d/maicord.repo {PAGES}maicord.repo && sudo dnf install maicord")))
    if repositories["pacman-key"] and repositories["pacman"]:
        out.append(_way(
            "Arch, Manjaro, EndeavourOS (pacman)",
            "<p>Imports and locally signs the repository key, then adds the signed repository.</p>" +
            _commands(f"curl -fsSL {PAGES}maicord.asc | sudo pacman-key --add -",
                      f"sudo pacman-key --lsign-key {PACMAN_KEY}",
                      f"printf '\\n[maicord]\\nSigLevel = Required\\nServer = {PAGES}arch/$arch\\n' | "
                      "sudo tee -a /etc/pacman.conf >/dev/null",
                      "sudo pacman -Syu maicord")))
    if assets["tarball"]:
        out.append(_way(
            "Tarball",
            f"<p>{_file(assets['tarball'])}. Unpack it and run <code>./install.sh</code> to install under "
            "<code>~/.local</code> with no root. It updates itself.</p>"))
    musl = [_file(a) for a in (assets["appimage_musl"], assets["tarball_musl"]) if a]
    if musl:
        out.append(_way("Alpine, Void, Chimera (musl)",
                        f"<p>{' and '.join(musl)}. The musl tarball does not update itself.</p>"))
    if assets["appimage"]:
        out.append(_way("Nix, NixOS", "<p>Builds from source.</p>" +
                        _commands("nix run 'github:maj113/MaiCord?dir=packaging/nix'")))
    return out


def install(assets, repositories, version, release_url, releases_url, repo):
    """The Install section's body: a card per system, then the other ways to install on Linux."""
    windows, appimage, android = assets["windows"], assets["appimage"], assets["android"]
    latest = f"<a href=\"{html.escape(release_url)}\">latest release</a>"

    def missing(system):
        return (f"<li>The latest release (v{html.escape(version)}) has no {system} build yet. The next one will be on "
                f"the <a href=\"{html.escape(releases_url)}\">releases page</a>.</li>")
    cards = [
        '<div class="card os os-windows"><h3>Windows</h3><ol class="steps">'
        f"<li>Download {_file(windows)} from the {latest}.</li>"
        "<li>Extract it anywhere, for example <code>%LOCALAPPDATA%\\Programs\\MaiCord</code>.</li>"
        "<li>Run <code>MaiCord.exe</code>. No installer or admin rights are needed.</li></ol>"
        f'<p class="req">{REQUIREMENTS["windows"]}</p></div>']
    if appimage:
        steps = (f"<li>Download {_file(appimage)} from the {latest}.</li>"
                 "<li>Make it executable (<code>chmod +x MaiCord-*.AppImage</code>) and run it.</li>"
                 "<li>Optional: run it once with <code>--integrate</code> to add the menu entry and the "
                 "<code>discord://</code> handler.</li>")
        note = ("If it cannot mount itself, run it with <code>APPIMAGE_EXTRACT_AND_RUN=1</code>. "
                f"{REQUIREMENTS['linux']}")
    else:
        steps = missing("Linux")
        note = REQUIREMENTS["linux"]
    cards.append(f'<div class="card os os-linux"><h3>Linux</h3><ol class="steps">{steps}</ol><p class="req">{note}</p></div>')
    if android:
        steps = (f"<li>On the phone or tablet, download {_file(android)} from the {latest}.</li>"
                 "<li>Open it, and let the browser install apps when Android asks.</li>"
                 "<li>Open MaiCord. It updates itself.</li>")
    else:
        steps = missing("Android")
    cards.append(f'<div class="card os os-android"><h3>Android</h3><ol class="steps">{steps}</ol>'
                 f'<p class="req">{REQUIREMENTS["android"]}</p></div>')
    other = ways(assets, repositories, repo)
    more = f'\n  <h3 class="more">Other ways to install on Linux</h3>\n  {"".join(other)}' if other else ""
    return f'<div class="installs">{"".join(cards)}</div>{more}'
