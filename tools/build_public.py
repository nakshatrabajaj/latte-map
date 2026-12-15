#!/usr/bin/env python3
"""Build the public copy of the latte map's data from the private artifact's data folder.

Usage: python3 -I tools/build_public.py <artifact_dir> <site_dir> [--extra-terms "a,b,c"]

<artifact_dir> holds data/*.json exactly as published in the private artifact.
<site_dir> is this repository. Only data/ in it is rewritten.

What it does:
  - copies data/index.json, data/<city>.json and data/fit-<city>.json
  - swaps any personal description for the public wording in tools/public_text.json
  - writes data/reels.json with only cafe facts (no sender, no dates, no notes)
  - stops with an error, writing nothing, if any personal wording is left
"""
import json, os, re, sys, glob, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
PRONOUNS = r"her|hers|herself|she|his|him|himself|he|couple|boyfriend|girlfriend|gmail|icloud"
REEL_KEEP = ["id", "name", "city", "area", "address", "lat", "lng", "match", "tags", "why", "order",
             "insta", "reel", "reelBy", "hours", "gmaps", "cafeId", "price", "rating"]
LEARN_TAGS = ["design", "matcha", "pastry", "espresso", "wellness", "classic"]
TEXT_KEYS = ["why", "order"]

def main():
    args = sys.argv[1:]
    extra = []
    if "--extra-terms" in args:
        i = args.index("--extra-terms")
        extra = [t.strip() for t in args[i + 1].split(",") if t.strip()]
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    src, site = args
    terms = PRONOUNS + "".join("|" + re.escape(t) for t in extra)
    bad = re.compile(r"\b(" + terms + r")\b", re.I)
    overrides = json.load(open(os.path.join(HERE, "public_text.json"), encoding="utf-8"))
    ov = {k: overrides.get(k, {}) for k in TEXT_KEYS}
    problems = []
    out = {}

    def clean_item(item, fname):
        for k in TEXT_KEYS:
            v = item.get(k)
            if isinstance(v, str) and bad.search(v):
                if item.get("id") in ov[k]:
                    item[k] = ov[k][item["id"]]
                else:
                    problems.append(f"{fname} {item.get('id')} {k}: needs public wording in tools/public_text.json")
        return item

    for path in sorted(glob.glob(os.path.join(src, "data", "*.json"))):
        name = os.path.basename(path)
        data = json.load(open(path, encoding="utf-8"))
        if name == "reels.json":
            reels = data.get("reels", [])
            count = {}
            for r in reels:
                if r.get("from") == "him":
                    continue
                for t in r.get("tags") or []:
                    if t in LEARN_TAGS:
                        count[t] = count.get(t, 0) + 1
            pub = []
            for r in reels:
                if not (r.get("id") and r.get("name") and r.get("city")):
                    continue
                pub.append(clean_item({k: r[k] for k in REEL_KEEP if k in r}, name))
            pub.sort(key=lambda r: (r["city"], r["name"]))
            data = {"tagWeight": {t: (2 if n >= 3 else 1) for t, n in sorted(count.items())}, "reels": pub}
        else:
            for item in data.get("cafes", []) + data.get("studios", []):
                clean_item(item, name)
        out[name] = data

    # final sweep: every string in every output file
    def walk(o, where):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, where + "." + k)
        elif isinstance(o, list):
            for v in o:
                walk(v, where)
        elif isinstance(o, str) and bad.search(o):
            problems.append(f"{where}: {o[:120]}")
    for name, data in out.items():
        walk(data, name)

    if problems:
        print("Not published. Personal wording left:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        sys.exit(2)

    tmp = tempfile.mkdtemp()
    for name, data in out.items():
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    dest = os.path.join(site, "data")
    os.makedirs(dest, exist_ok=True)
    for old in glob.glob(os.path.join(dest, "*.json")):
        if os.path.basename(old) not in out:
            os.remove(old)
    for name in out:
        shutil.copyfile(os.path.join(tmp, name), os.path.join(dest, name))
    shutil.rmtree(tmp)
    print(f"Wrote {len(out)} data files to {dest}")

if __name__ == "__main__":
    main()
