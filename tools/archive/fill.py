"""Makes the folder «Архив» that lies beside the game out of the owner's packs: photographs, films and drawings of one tank.
    python fill.py <common folder> <work folder> <ffmpeg> <list.txt with the fetched photographs> <tiger.txt> [fetch|photos|films|list|look ...]
Every step may be run again: what is there already is left alone. The material itself never goes into the repository."""
import concurrent.futures as cf, hashlib, html, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageOps

HOME, WORK, FFMPEG, LIST, TEXT = sys.argv[1:6]
STEPS = sys.argv[6:] or ["fetch", "photos", "films", "list", "look"]
TANK = os.path.splitext(os.path.basename(TEXT))[0]
PACKS = os.path.join(HOME, "Материалы", *{"tiger": ("Германия", "Тигр"), "t34": ("СССР", "Т-34-85")}[TANK])
GOT = os.path.join(HOME, "Архив игры (черновик)", "files")
FULL, OUT = os.path.join(WORK, "full"), os.path.join(WORK, "Архив")
LARGE, SMALL, WIDE = 5000, 960, 3840
UA = {"User-Agent": "asset-fetch/1.0"}
Image.MAX_IMAGE_PIXELS = None
for d in (FULL, OUT): os.makedirs(d, exist_ok=True)


def key(wiki): return hashlib.sha1(wiki.replace(" ", "_").encode()).hexdigest()[:12]


def sources():
    """key of a fetched photograph -> its name at Commons, or its address."""
    s = {}
    for l in open(LIST, encoding="utf-8-sig"):
        if " | " not in l or l.startswith("##"): continue
        u = l.strip().rsplit(" | ", 1)[1].strip()
        if u.startswith("wiki:"): s[key(u[5:])] = "wiki:" + u[5:].replace(" ", "_")
        else: s[hashlib.sha1(u.encode()).hexdigest()[:12]] = u
    return s


def told():
    """What the packs' own lists say of a file: where it comes from."""
    d = {}
    def walk(x):
        if isinstance(x, list):
            for y in x: walk(y)
        elif isinstance(x, dict):
            n = x.get("filename") or x.get("file")
            if n: d[os.path.basename(n)] = (x.get("source_page") or x.get("source_url") or x.get("source") or x.get("src") or "", x.get("channel") or "")
            else:
                for y in x.values(): walk(y)
    for base in (PACKS, os.path.join(HOME, "Материалы", "Чертежи, описание набора")):
        for r, _, fs in os.walk(base):
            for f in fs:
                if f.endswith(".json"): walk(json.load(open(os.path.join(r, f), encoding="utf-8")))
                if not f.endswith(".md"): continue
                for l in open(os.path.join(r, f), encoding="utf-8"):      # a table: | `file` | ... | [who](address) |
                    n, u = re.search(r"`([^`]+\.\w{3,4})`", l), re.search(r"\]\((https?://[^)\s]+)\)", l)
                    if n and u: d.setdefault(os.path.basename(n.group(1)), (u.group(1), ""))
    return d


def rows():
    src, said, parts = sources(), told(), []
    for l in open(TEXT, encoding="utf-8"):
        l = l.strip()
        if l.startswith("## "): parts.append([x.strip() for x in l[3:].split("|")] + [[]]); continue
        if not l or l.startswith("#"): continue
        where, ru, en, whose = ([x.strip() for x in l.split(" | ")] + [""])[:4]
        kind, where = where.split(":", 1)
        a = {"kind": kind, "title": ru, "title_en": en, "wiki": "", "by": "", "whose": whose}
        if "/" in where:
            d, n = where.rsplit("/", 1)
            d = os.path.join(PACKS, *d.split("/"))
            f = [x for x in sorted(os.listdir(d)) if x.startswith(n + "_") and not x.endswith(".part")]
            assert len(f) == 1, (where, f)
            a["path"], a["id"] = os.path.join(d, f[0]), re.sub(r"[^a-z0-9_]", "_", os.path.splitext(f[0])[0].lower())
            page, a["by"] = said.get(f[0], ("", ""))
        else:
            f = [x for x in os.listdir(GOT) if x.startswith(where)]
            assert f, where
            a["path"], a["id"], page = os.path.join(GOT, f[0]), where, src.get(where, "")
        if page.startswith("wiki:"): a["wiki"] = page[5:]
        elif "commons.wikimedia.org/wiki/File:" in page: a["wiki"] = urllib.parse.unquote(page.split("File:", 1)[1]).replace(" ", "_")
        a["page"] = page
        parts[-1][-1].append(a)
    return parts


def ask(url): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90)


def fetch(parts):
    """The largest picture Commons has of each, who took it and on what terms."""
    names = sorted({a["wiki"] for p in parts for a in p[-1] if a["wiki"] and a["kind"] == "photo"})
    f = os.path.join(WORK, "commons_w.json")
    info = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    todo = [n for n in names if n not in info]
    for i in range(0, len(todo), 40):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": WIDE, "iiextmetadatafilter": "Artist|LicenseShortName", "titles": "|".join("File:" + n for n in todo[i:i + 40])})
        r = json.load(ask("https://commons.wikimedia.org/w/api.php?" + q))["query"]
        back = {b["to"]: b["from"] for b in r.get("normalized", [])}
        for p in r["pages"].values():
            if "imageinfo" not in p: print("not at Commons:", p["title"]); continue
            e, m = p["imageinfo"][0], p["imageinfo"][0].get("extmetadata", {})
            said = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")))).strip()
            info[back.get(p["title"], p["title"])[5:].replace(" ", "_")] = {"url": e["url"] if e["width"] <= WIDE else e["thumburl"], "w": min(WIDE, e["width"]), "by": said, "terms": m.get("LicenseShortName", {}).get("value", "")}
        time.sleep(1)
    json.dump(info, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    end, got = time.time() + 540, 0
    for p in parts:
        for a in p[-1]:
            e = info.get(a["wiki"])
            to = os.path.join(FULL, key(a["wiki"])) if a["wiki"] else ""
            if a["kind"] != "photo" or not e or os.path.exists(to) or Image.open(a["path"]).width >= e["w"]: continue
            if time.time() > end: print("more to fetch: run again"); return
            for n in range(4):
                try:
                    with ask(e["url"]) as r, open(to + ".part", "wb") as o: shutil.copyfileobj(r, o)
                    os.replace(to + ".part", to); got += 1; break
                except urllib.error.HTTPError as x:
                    print(x.code, a["wiki"][:60])
                    if x.code != 429: break
                    wait = max(30, int(x.headers.get("Retry-After") or 0))
                    if time.time() + wait > end: print("asked to wait", wait, "s: run again after that; fetched", got); return
                    time.sleep(wait)
            time.sleep(4)
    print("fetched", got, "of", len(names))


def place(part, a, end, small=False): return os.path.join(OUT, TANK, part, "small" if small else "", a["id"] + end)


def photo(job):
    part, a = job
    to = place(part, a, ".jpg")
    src = os.path.join(FULL, key(a["wiki"])) if a["wiki"] else ""
    if os.path.exists(to) and not (src and os.path.exists(src) and os.path.getmtime(src) > os.path.getmtime(to)): return
    im = ImageOps.exif_transpose(Image.open(src if src and os.path.exists(src) else a["path"])).convert("RGBA")
    flat = Image.new("RGBA", im.size, "white"); flat.alpha_composite(im); im = flat.convert("RGB")
    im.thumbnail((LARGE, LARGE), Image.LANCZOS); im.save(to, quality=91)
    im.thumbnail((SMALL, SMALL), Image.LANCZOS); im.save(place(part, a, ".jpg", True), quality=86)


def film(job):
    """Ogg Theora is the only film the game's engine can show."""
    part, a = job
    to, still = place(part, a, ".ogv"), place(part, a, ".jpg", True)
    run = lambda *q: subprocess.run([FFMPEG, "-v", "error", "-y", *q], check=True, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
    if not os.path.exists(to):
        tmp = to + ".part.ogv"
        sees = ["-pix_fmt", "yuv420p", "-c:v", "libtheora", "-q:v", "7", "-g", "30"]
        hears = ["-c:a", "libvorbis", "-q:a", "5", "-ar", "48000", "-ac", "2"]
        flat = "scale='trunc(iw*sar/2)*2':'trunc(ih/2)*2',setsar=1"
        about = subprocess.run([FFMPEG, "-hide_banner", "-i", a["path"]], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", about).groups()
        long = int(h) * 3600 + int(m) * 60 + float(s)
        if long < 240: run("-i", a["path"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", "fps='min(30,source_fps)'," + flat, *sees, *hears, tmp)
        else:                                  # one film takes one core: a long one is cut by the minute, and put together again
            fps = min(30.0, float(re.search(r"([\d.]+) fps", about).group(1)))
            n = round(fps * 60)
            cut = os.path.join(WORK, "cut", a["id"]); os.makedirs(cut, exist_ok=True)
            def bit(i):
                f = os.path.join(cut, "%03d.ogv" % i)
                if os.path.exists(f): return
                run("-ss", "%.4f" % (i * n / fps), "-i", a["path"], "-map", "0:v:0", "-vf", "fps=%g,%s" % (fps, flat), *sees, "-frames:v", str(n), f + ".part.ogv")
                os.replace(f + ".part.ogv", f)
            many = int((long - 0.5) * fps // n) + 1
            with cf.ThreadPoolExecutor(16) as ex: list(ex.map(bit, range(many)))
            with open(os.path.join(cut, "all.txt"), "w") as f: f.writelines("file '%03d.ogv'\n" % i for i in range(many))
            run("-f", "concat", "-safe", "0", "-i", os.path.join(cut, "all.txt"), "-i", a["path"], "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy", *hears, tmp)
        os.replace(tmp, to)
    o = subprocess.run([FFMPEG, "-hide_banner", "-i", to], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o).groups()
    a["long"] = round(int(h) * 3600 + int(m) * 60 + float(s), 1)
    a["mute"] = "Audio:" not in o
    if not os.path.exists(still): run("-ss", str(a["long"] * 0.3), "-i", to, "-vf", "thumbnail=60,scale='min(%d,iw)':-2" % SMALL, "-frames:v", "1", "-q:v", "2", still)


UNKNOWN = ("в наборе не указано", "the pack does not say")


def origin(a, info):
    if a["whose"]: return a["whose"], a["whose"]
    e = info.get(a["wiki"])
    if e:
        who = e["by"] if 0 < len(e["by"]) < 60 else ""
        t = ", ".join(x for x in (who, "Wikimedia Commons", e["terms"]) if x)
        return t, t
    if a["kind"] == "film": return ("YouTube, канал " + a["by"], "YouTube, channel " + a["by"]) if a["by"] else UNKNOWN
    if "tankmuseum" in a["page"]: return "© Танковый музей, Бовингтон", "© The Tank Museum, Bovington"
    host = urllib.parse.urlparse(a["page"]).netloc.replace("www.", "")
    return (host, host) if host else UNKNOWN


def main():
    parts = rows()
    print({p[0]: len(p[-1]) for p in parts})
    for p in parts: os.makedirs(os.path.join(OUT, TANK, p[0], "small"), exist_ok=True)
    if "fetch" in STEPS: fetch(parts)
    if "photos" in STEPS:
        with cf.ThreadPoolExecutor(12) as ex: list(ex.map(photo, [(p[0], a) for p in parts for a in p[-1] if a["kind"] != "film"]))
    jobs = [(p[0], a) for p in parts for a in p[-1] if a["kind"] == "film"]
    if "films" in STEPS or "list" in STEPS:
        jobs.sort(key=lambda j: -os.path.getsize(j[1]["path"]))
        with cf.ThreadPoolExecutor(1 if "one" in STEPS else 16) as ex: list(ex.map(film, jobs))
        print("films, min:", round(sum(a["long"] for _, a in jobs) / 60))
    if "list" in STEPS:
        info = json.load(open(os.path.join(WORK, "commons_w.json"), encoding="utf-8"))
        mine, used = [], set()
        for k, ru, en, why, why_en, all_ in parts:
            items = []
            for a in all_:
                f = "%s/%s/%s" % (TANK, k, a["id"]); frm = origin(a, info)
                b = {"kind": a["kind"], "file": f + (".ogv" if a["kind"] == "film" else ".jpg"), "small": "%s/%s/small/%s.jpg" % (TANK, k, a["id"]), "title": a["title"], "title_en": a["title_en"], "from": frm[0], "from_en": frm[1]}
                if a["kind"] == "film": b["long"] = a["long"]
                for x in (b["file"], b["small"]):
                    assert os.path.exists(os.path.join(OUT, x)), x
                    used.add(os.path.normpath(x))
                items.append(b)
            mine.append({"key": k, "name": ru, "name_en": en, "made": why, "made_en": why_en, "items": items})
        f = os.path.join(OUT, "list.json")
        every = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}      # the other tanks stay as they are
        every[TANK] = mine
        json.dump(every, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for r, _, fs in os.walk(os.path.join(OUT, TANK)):
            for x in fs:
                if os.path.normpath(os.path.relpath(os.path.join(r, x), OUT)) not in used: print("not in the list, taken away:", x); os.remove(os.path.join(r, x))
        print("MB:", sum(os.path.getsize(os.path.join(r, x)) for r, _, fs in os.walk(OUT) for x in fs) >> 20, "without a source:", [b["title"] for p in mine for b in p["items"] if b["from"] == UNKNOWN[0]])
    if "look" in STEPS:
        for p in parts:
            n = len(p[-1]); im = Image.new("RGB", (9 * 210, (n + 8) // 9 * 176)); d = ImageDraw.Draw(im)
            for i, a in enumerate(p[-1]):
                f = place(p[0], a, ".jpg", True)
                if not os.path.exists(f): continue
                q = Image.open(f); q.thumbnail((206, 156)); im.paste(q, (i % 9 * 210, i // 9 * 176))
                d.text((i % 9 * 210 + 2, i // 9 * 176 + 158), "%d %s" % (i + 1, a["title_en"]), fill="white")
            im.save(os.path.join(WORK, "look_%s_%s.jpg" % (TANK, p[0])), quality=82)


main()
