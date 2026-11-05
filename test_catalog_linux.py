#!/usr/bin/env python3
"""Self-check for the Linux markers (catalog.linux_support, catalog.load): which items the Linux client's index
(index-4.json) lists for Linux, with offline documents:

    python3 test_catalog_linux.py
"""
import json
import sys

import catalog

SHA = "0" * 64
FILE = {"sha256": SHA, "bytes": 1000}
WINDOW = {"format": 2, "sequence": 5, "issued": 100, "expires": 200}


class Source:
    live = False


def index(*items, **extra):
    return json.dumps(dict(WINDOW, items=list(items), **extra)).encode()


def support(*items, **extra):
    return catalog.linux_support(index(*items, **extra), Source, 150)


def plugin(slug, *versions):
    return {"kind": "plugin", "slug": slug, "versions": [{"version": v, "file": FILE} for v in versions]}


def other(kind, slug, version="1.0.0", **extra):
    return dict({"kind": kind, "slug": slug, "version": version, "file": FILE}, **extra)


def refuses(message, document):
    try:
        catalog.linux_support(document, Source, 150)
    except catalog.CatalogError as error:
        assert message in str(error), f"{error!r} does not mention {message!r}"
        return
    raise AssertionError(f"accepted, expected a refusal mentioning {message!r}")


def main():
    # The version the Linux client installs: a plugin's newest listed version, a theme, an effect with interface 4.
    found = support(plugin("a", "1.2.0", "1.1.0"), other("theme", "t"), other("effect", "e", interface=4),
                    other("effect", "old", interface=3), other("effect", "plain"))
    assert found == {("plugin", "a"): "1.2.0", ("theme", "t"): "1.0.0", ("effect", "e"): "1.0.0"}, found
    # A file the document revokes or blocks is not offered.
    gone = {"sha256": SHA, "reason": "x", "since": 1}
    assert support(plugin("a", "1.0.0"), revoked=[dict(gone, severity="broken")]) == {}
    assert support(plugin("a", "1.0.0"), blocklist=[gone]) == {}
    # The validity window and the format are checked as for the main index; a live index must not be expired.
    refuses("format 2 expected", json.dumps(dict(WINDOW, format=3, items=[])).encode())
    refuses("validity window", json.dumps(dict(WINDOW, expires=100, items=[])).encode())
    refuses("not JSON", b"{")
    refuses("duplicate", index(plugin("a", "1.0.0"), plugin("a", "1.0.0")))
    refuses("version", index(plugin("a", "1.0")))
    live = type("Live", (), {"live": True})
    try:
        catalog.linux_support(index(), live, 250)
    except catalog.CatalogError as error:
        assert "expired" in str(error)
    else:
        raise AssertionError("an expired live index is accepted")

    # The fixture: signed by its throwaway key, five plugins and two effects are Windows only.
    data = catalog.load(False)
    marks = {(i["kind"], i["slug"]): i["linux"] for i in data["items"]}
    assert marks["plugin", "message-logger"] is False and marks["plugin", "translate"] == "1.0.0"
    assert marks["effect", "ascii-rain"] is False and marks["effect", "aurora"] == "1.0.0"
    assert all(v == "1.0.0" for (k, _), v in marks.items() if k == "theme")
    assert sum(v is False for v in marks.values()) == 7, marks

    # Until the catalog publishes index-4.json, nothing is said about Linux.
    class Unpublished(catalog.Source):
        def read(self, name, limit):
            if name.startswith(catalog.INDEX_LINUX):
                raise catalog.NotFound(f"{name}: not found")
            return super().read(name, limit)
    real, catalog.Source = catalog.Source, Unpublished
    try:
        assert all(i["linux"] is None for i in catalog.load(False)["items"])
    finally:
        catalog.Source = real
    print("Catalog Linux markers: ok")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        sys.exit(f"Catalog Linux markers: FAILED: {error}")
