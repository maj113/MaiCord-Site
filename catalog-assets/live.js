// The home page names the release it was built with. MaiCord's signed update manifests (CORS-open static files on
// GitHub Pages) carry the current versions: a newer stable release takes its file names, links, sizes and date from
// the GitHub API, and the preview channel's build is named once it is known. Nothing is sent but the requests
// themselves; without this script, or when a request fails, the page keeps what it was built with.
(() => {
  const feed = "https://maj113.github.io/MaiCord/updates/p2/", root = document.documentElement, built = +root.dataset.build;
  const json = url => fetch(url).then(r => r.ok ? r.json() : Promise.reject(r.status));
  // 9002021 is 0.9.2-dev.21; 9001999 is the release 0.9.1 (src/app/update, update_version_text).
  const name = n => { const b = Math.floor(n / 1000), s = n % 1000;
    return `${Math.floor(b / 1e6)}.${Math.floor(b / 1e3) % 1e3}.${b % 1e3}${s === 999 ? "" : "-dev." + s}`; };
  const all = selector => document.querySelectorAll(selector);
  json(feed + "preview/maicord-preview.manifest.json").then(m => {
    for (const e of all("[data-preview]")) { e.textContent = name(m.version); e.parentElement.hidden = false; }
  }).catch(() => {});
  json(feed + "maicord-stable.manifest.json").then(m => m.version > built &&
    json("https://api.github.com/repos/maj113/MaiCord/releases/latest").then(release => {
      const was = name(built), now = release.tag_name.replace(/^v/, ""), files = new Map(release.assets.map(a => [a.name, a]));
      if (now !== name(m.version)) return; // the API lags the manifest for a moment after a release
      for (const e of all("[data-file]")) {
        const file = e.dataset.file.replaceAll(was, now), asset = files.get(file);
        if (e.href) e.href = asset ? asset.browser_download_url : release.html_url;
        for (const size of e.querySelectorAll(".size")) size.textContent = asset ? `${(asset.size / 1048576).toFixed(1)} MB` : "";
        for (const code of e.querySelectorAll("code")) code.textContent = file;
        e.dataset.file = file;
      }
      const day = new Date(release.published_at);
      for (const e of all("[data-v]")) e.textContent = now;
      for (const e of all("[data-release]")) e.href = release.html_url;
      for (const e of all("time[data-date]")) {
        e.dateTime = release.published_at.slice(0, 10);
        e.textContent = day.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
      }
      for (const e of all("[data-newer]")) e.hidden = false;
    })).catch(() => {});
})();
