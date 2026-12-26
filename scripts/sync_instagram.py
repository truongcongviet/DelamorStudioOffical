"""Pull new Reels and their view counts from Instagram into the website.

Runs in GitHub Actions (see .github/workflows/instagram-sync.yml) with two repository secrets:
  IG_TOKEN    a long-lived Instagram API token (Instagram API with Instagram Login, or a Graph API token)
  IG_USER_ID  optional; the Instagram account id. Leave empty with an Instagram Login token ("me" is used).
Optional variable IG_API_BASE: https://graph.instagram.com (default) or https://graph.facebook.com.

For every video post it keeps films/ig-<id>/ (poster.jpg, preview.mp4, full.mp4) and writes ig-data.js:
  window.IG_FILMS  new films that are not already on the site
  window.IG_VIEWS  views per film id (Instagram posts linked in ig-links.json count for the existing films)
Only the standard library and ffmpeg are used.
"""
import json, os, pathlib, re, subprocess, sys, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOKEN = os.environ.get("IG_TOKEN", "").strip()
USER = os.environ.get("IG_USER_ID", "").strip() or "me"
BASE = (os.environ.get("IG_API_BASE") or "https://graph.instagram.com").rstrip("/") + "/v21.0"

def get(path, **params):
    params["access_token"] = TOKEN
    url = path if path.startswith("http") else f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)

def views_of(media_id):
    for metric in ("views", "plays", "video_views"):
        try:
            data = get(f"{media_id}/insights", metric=metric)["data"]
            if data:
                return int(data[0]["values"][0]["value"] if "values" in data[0] else data[0]["total_value"]["value"])
        except Exception:
            continue
    return None

def clean(text):
    text = re.sub(r"[#@]\w+", "", text or "")
    return re.sub(r"\s+", " ", text).strip(" .·-–—")

def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return float(out or 0)

def main():
    if not TOKEN:
        print("IG_TOKEN is not set: nothing to do.")
        return
    links = json.loads((ROOT / "ig-links.json").read_text()) if (ROOT / "ig-links.json").exists() else {}
    linked = {str(v): k for k, v in links.items() if v}            # instagram id or shortcode -> existing film id
    media, url = [], f"{USER}/media"
    page = get(url, fields="id,caption,media_type,media_product_type,media_url,thumbnail_url,permalink,timestamp", limit=50)
    while True:
        media += page.get("data", [])
        nxt = page.get("paging", {}).get("next")
        if not nxt or len(media) >= 200:
            break
        with urllib.request.urlopen(nxt, timeout=60) as r:
            page = json.load(r)
    films, views = [], {}
    for m in media:
        if m.get("media_type") != "VIDEO":
            continue
        code = (m.get("permalink") or "").rstrip("/").split("/")[-1]
        count = views_of(m["id"])
        target = linked.get(m["id"]) or linked.get(code)
        if target:                                                   # an Instagram copy of a film already on the site
            if count is not None:
                views[target] = views.get(target, 0) + count
            continue
        fid = f"ig-{m['id']}"
        d = ROOT / "films" / fid
        if not (d / "full.mp4").exists() and m.get("media_url"):
            d.mkdir(parents=True, exist_ok=True)
            raw = d / "raw.mp4"
            urllib.request.urlretrieve(m["media_url"], raw)
            ffmpeg("-i", raw, "-vf", "scale=540:-2", "-c:v", "libx264", "-crf", "30", "-preset", "medium", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-c:a", "aac", "-b:a", "80k", d / "full.mp4")
            raw.unlink()
            length = duration(d / "full.mp4")
            ffmpeg("-ss", f"{length * 0.42:.2f}", "-t", "3.5", "-i", d / "full.mp4", "-an", "-vf", "scale=360:-2",
                   "-c:v", "libx264", "-crf", "31", "-pix_fmt", "yuv420p", "-movflags", "+faststart", d / "preview.mp4")
            if m.get("thumbnail_url"):
                urllib.request.urlretrieve(m["thumbnail_url"], d / "poster.jpg")
            else:
                ffmpeg("-ss", "1", "-i", d / "full.mp4", "-frames:v", "1", "-vf", "scale=540:-2", d / "poster.jpg")
        if not (d / "full.mp4").exists():
            continue
        lines = [clean(x) for x in (m.get("caption") or "").splitlines() if clean(x)]
        title = (lines[0] if lines else "New film")[:70]
        logline = " ".join(lines[1:])[:180] if len(lines) > 1 else ""
        when = m["timestamp"][:10]
        y, mo, da = when.split("-")
        months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        films.append({"id": fid, "title": title, "logline": logline, "look": "Instagram", "seconds": round(duration(d / "full.mp4")),
                      "date": f"{int(da)} {months[int(mo) - 1]} {y}", "lines": [], "keys": [], "cast": [],
                      "permalink": m.get("permalink", ""), "posted": m["timestamp"]})
        if count is not None:
            views[fid] = count
    films.sort(key=lambda f: f["posted"], reverse=True)
    (ROOT / "ig-data.js").write_text("// Written by scripts/sync_instagram.py. Do not edit by hand.\n"
                                     f"window.IG_FILMS = {json.dumps(films, ensure_ascii=False, indent=1)};\n"
                                     f"window.IG_VIEWS = {json.dumps(views, indent=1)};\n")
    print(f"{len(films)} Instagram films, views for {len(views)} films")

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram API error {e.code}: {e.read().decode()[:300]}. If the token expired, make a new one and update IG_TOKEN.")
