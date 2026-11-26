"""Unified Cross-Platform Asset Toolkit for PaperKit Studio (v2.9 Pro & v3.5 Hybrid).
Handles:
  1. Wikimedia Wikipedia & Commons image fetching (original-first to avoid 429 limits)
  2. Neural portrait segmentation via MediaPipe in headless Chrome -> torn silver-gelatin cutouts
  3. Halftone archival landmark plate baking
  4. Bespoke vintage newspaper broadsheet texture baking
  5. v3.5 Hybrid seamless charcoal diorama alpha-matting + 2.5D selective mustard-gold parallax extraction
"""
import argparse
import asyncio
import base64
import json
import os
import random
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import aiohttp
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from common import find_chrome, load_font

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PaperKitStudio/3.5)"}


def fetch_json(url: str) -> dict:
    time.sleep(1.0)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url: str, dest: str) -> bool:
    time.sleep(1.1)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    if len(data) < 6000:
        return False
    with open(dest, "wb") as f:
        f.write(data)
    print(f"Downloaded {os.path.basename(dest)}: {len(data)//1024} KB")
    return True


def fetch_wiki_lead(title: str, dest: str) -> bool:
    if os.path.exists(dest) and os.path.getsize(dest) > 8000:
        print(f"Cached {os.path.basename(dest)}")
        return True
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "titles": title, "redirects": 1, "prop": "pageimages", "piprop": "original|thumbnail", "pithumbsize": 800, "format": "json"}
    )
    try:
        d = fetch_json(u)
        for p in d.get("query", {}).get("pages", {}).values():
            for s in [p.get("original", {}).get("source"), p.get("thumbnail", {}).get("source")]:
                if s and not any(bad in s.lower() for bad in [".djvu", ".pdf", ".svg", ".tif", "flag_", "seal_", "logo"]):
                    try:
                        if download_file(s, dest):
                            return True
                    except Exception as e:
                        print(f"  Skip {s.split('/')[-1]}: {e}")
    except Exception as e:
        print(f"  Wiki err ({title}): {e}")
    return False


def fetch_commons(query: str, dest: str) -> bool:
    if os.path.exists(dest) and os.path.getsize(dest) > 8000:
        return True
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": 6, "prop": "imageinfo", "iiprop": "url|size|mime", "format": "json"}
    )
    try:
        d = fetch_json(u)
        pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99))
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") in ("image/jpeg", "image/png") and ii.get("width", 0) >= 600 and ii.get("url"):
                try:
                    if download_file(ii["url"], dest):
                        return True
                except Exception:
                    pass
    except Exception as e:
        print(f"  Commons err ({query}): {e}")
    return False


def fbm(h: int, w: int, seed: int = 1, octaves=(6, 18, 52, 150)) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp, tot = 1.0, 0.0
    for f in octaves:
        g = rng.random((max(2, f), max(2, int(f * w / h)))).astype(np.float32)
        acc += (np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0) * amp
        tot += amp
        amp *= 0.53
    return acc / tot


def dilate(mf: np.ndarray, rad: float) -> np.ndarray:
    b = Image.fromarray((np.clip(mf, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(rad * 0.85))
    return np.clip((np.asarray(b, dtype=np.float32) / 255.0 - 0.08) * 3.8, 0, 1)


async def segment_portraits(project_dir: str, portrait_keys: list[str], debug_port: int = 9891) -> None:
    if not portrait_keys:
        return
    chrome = find_chrome()
    mask_dir = os.path.join(project_dir, "assets", "masks")
    os.makedirs(mask_dir, exist_ok=True)
    os.makedirs(os.path.join(project_dir, "web"), exist_ok=True)

    class QuietH(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=project_dir, **kw)
        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), QuietH)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    seg_html = """<!DOCTYPE html><html><body><canvas id="c"></canvas><script type="module">
import { ImageSegmenter, FilesetResolver } from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";
window.__READY = false; window.__ERR = null;
(async () => {
  try {
    const vision = await FilesetResolver.forVisionTasks("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm");
    window.__seg = await ImageSegmenter.createFromOptions(vision, {
      baseOptions: { modelAssetPath: "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite", delegate: "CPU" },
      runningMode: "IMAGE", outputCategoryMask: false, outputConfidenceMasks: true
    });
    window.__READY = true;
  } catch (e) { window.__ERR = String(e && e.stack || e); }
})();
window.segmentImage = async function(url) {
  const img = new Image(); img.crossOrigin = "anonymous";
  await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = url; });
  const r = window.__seg.segment(img), conf = r.confidenceMasks[0];
  const w = conf.width, h = conf.height, data = conf.getAsFloat32Array();
  const c = document.getElementById("c"); c.width = w; c.height = h;
  const ctx = c.getContext("2d"), im = ctx.createImageData(w, h);
  for (let i = 0; i < w * h; i++) {
    const v = Math.max(0, Math.min(255, Math.round(data[i] * 255)));
    im.data[i*4] = v; im.data[i*4+1] = v; im.data[i*4+2] = v; im.data[i*4+3] = 255;
  }
  ctx.putImageData(im, 0, 0); conf.close(); r.close();
  return c.toDataURL("image/png");
};
</script></body></html>"""
    open(os.path.join(project_dir, "web", "_seg.html"), "w", encoding="utf-8").write(seg_html)
    prof = os.path.join(project_dir, "_segs", "prof_seg")
    os.makedirs(prof, exist_ok=True)
    proc = subprocess.Popen(
        [chrome, "--headless=new", f"--remote-debugging-port={debug_port}", "--no-first-run", "--disable-gpu-sandbox", f"--user-data-dir={prof}", f"http://127.0.0.1:{port}/web/_seg.html"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(60):
            try:
                async with aiohttp.ClientSession() as s:
                    async with s.get(f"http://127.0.0.1:{debug_port}/json") as r:
                        pages = [t["webSocketDebuggerUrl"] for t in await r.json() if t.get("type") == "page"]
                        if pages:
                            ws_url = pages[0]
                            break
            except Exception:
                await asyncio.sleep(0.25)
        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(ws_url, max_msg_size=64 * 1024 * 1024) as ws:
                mid = 1
                async def ev(expr, ap=False):
                    nonlocal mid
                    cid = mid
                    mid += 1
                    await ws.send_json({"id": cid, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True, "awaitPromise": ap}})
                    while True:
                        m = await ws.receive_json()
                        if m.get("id") == cid:
                            return m
                for _ in range(120):
                    r = await ev("JSON.stringify({ready: !!window.__READY, err: window.__ERR || null})")
                    v = r.get("result", {}).get("result", {}).get("value")
                    if v:
                        st = json.loads(v)
                        if st.get("err"):
                            raise RuntimeError(st["err"])
                        if st.get("ready"):
                            break
                    await asyncio.sleep(0.3)
                for name in portrait_keys:
                    r = await ev(f"window.segmentImage({json.dumps(f'http://127.0.0.1:{port}/assets/raw/{name}.jpg')})", ap=True)
                    open(os.path.join(mask_dir, f"{name}_mask.png"), "wb").write(base64.b64decode(r["result"]["result"]["value"].split(",", 1)[1]))
                    print("Segmented portrait:", name)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except Exception:
            proc.kill()
        srv.shutdown()


def make_portrait_cutout(raw_dir: str, mask_dir: str, cut_dir: str, name: str, seed: int, gold_rim: bool, suffix: str) -> None:
    img = Image.open(os.path.join(raw_dir, f"{name}.jpg")).convert("RGB")
    mk = Image.open(os.path.join(mask_dir, f"{name}_mask.png")).convert("L").resize(img.size, Image.Resampling.BICUBIC)
    w0, h0 = img.size
    if h0 / w0 > 1.45:
        img = img.crop((0, 0, w0, int(w0 * 1.32)))
        mk = mk.crop((0, 0, w0, int(w0 * 1.32)))
    th = 860
    tw = int(img.width * th / img.height)
    img = img.resize((tw, th), Image.Resampling.LANCZOS)
    mk = mk.resize((tw, th), Image.Resampling.BICUBIC)

    pad = 72
    W, H = tw + pad * 2, th + pad * 2
    cr = Image.new("RGB", (W, H), (0, 0, 0))
    cr.paste(img, (pad, pad))
    cm = Image.new("L", (W, H), 0)
    cm.paste(mk, (pad, pad))
    m = np.asarray(cm, dtype=np.float32) / 255.0
    om = m[pad : pad + th, pad : pad + tw]
    if np.mean([om[:35, :35].mean(), om[:35, -35:].mean()]) > om[int(th * 0.25) : int(th * 0.65), int(tw * 0.3) : int(tw * 0.7)].mean():
        inv = np.zeros_like(m)
        inv[pad : pad + th, pad : pad + tw] = 1.0 - om
        m = inv
    mp = np.asarray(Image.fromarray((np.clip((m - 0.42) / 0.32, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0

    rgb = np.asarray(cr, dtype=np.float32) / 255.0
    lum = 0.35 * rgb[..., 0] + 0.55 * rgb[..., 1] + 0.10 * rgb[..., 2]
    fg = lum[mp > 0.5]
    if len(fg) > 400:
        p04, p97 = np.percentile(fg, [4, 97])
        lum = np.clip((lum - p04) / max(0.08, p97 - p04), 0, 1)
    lum = np.clip((lum - 0.5) * 1.24 + 0.5, 0, 1)
    lum = lum * lum * (3 - 2 * lum) * 0.40 + lum * 0.60

    pn = fbm(H, W, seed + 11)
    rng = np.random.default_rng(seed + 22)
    yy, xx = np.mgrid[0:H, 0:W]
    lt = np.clip(lum + rng.normal(0, 0.028, (H, W)) + 0.026 * np.sin((xx + yy) * 0.9) * np.sin((xx - yy) * 0.9) + (pn - 0.5) * 0.07, 0, 1)
    prgb = np.stack([20 + lt * 220, 18 + lt * 210, 15 + lt * 194], axis=-1)

    tear = fbm(H, W, seed + 55)
    pa = np.clip((dilate(mp, 26) + (tear - 0.5) * 0.60 - 0.42) * 8.5, 0, 1)
    bcut = pad + th - 6
    cw = (tear[bcut, :] - 0.5) * 13.0
    cutm = np.clip((bcut + cw[None, :] - yy.astype(np.float32)) * 0.5, 0, 1)
    pa *= cutm
    mp *= cutm

    ps = 0.90 + 0.14 * (pn - 0.5)
    pcol = np.stack([np.clip(242 * ps, 0, 255), np.clip(235 * ps, 0, 255), np.clip(220 * ps, 0, 255)], axis=-1)
    if gold_rim:
        ga = np.clip((dilate(mp, 34) + (tear - 0.5) * 0.65 - 0.44) * 8.0, 0, 1) * cutm
        gcol = np.stack([np.clip(242 * ps, 0, 255), np.clip(183 * ps, 0, 255), np.clip(12 * ps, 0, 255)], axis=-1)
        crgb = pcol * pa[..., None] + gcol * ga[..., None] * (1 - pa[..., None])
        ca = np.maximum(ga, pa)
    else:
        crgb, ca = pcol * pa[..., None], pa

    frgb = prgb * mp[..., None] + crgb * (1 - mp[..., None])
    fa = np.maximum(ca, mp)
    out = Image.fromarray(np.dstack([np.clip(frgb, 0, 255).astype(np.uint8), np.clip(fa * 255, 0, 255).astype(np.uint8)]), "RGBA")
    bb = out.getbbox()
    if bb:
        out = out.crop((max(0, bb[0] - 8), max(0, bb[1] - 8), min(W, bb[2] + 8), min(H, bb[3] + 8)))
    os.makedirs(cut_dir, exist_ok=True)
    out.save(os.path.join(cut_dir, f"{name}{suffix}.png"))
    print("Saved cutout:", f"{name}{suffix}.png", out.size)


def bake_plate(src_path: str, out_path: str, seed: int = 311) -> None:
    if not os.path.exists(src_path):
        return
    im = Image.open(src_path).convert("RGB")
    tw, th = 1100, 740
    tar = tw / th
    w0, h0 = im.size
    if w0 / h0 > tar:
        nw = int(h0 * tar)
        x0 = (w0 - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h0))
    else:
        nh = int(w0 / tar)
        y0 = (h0 - nh) // 2
        im = im.crop((0, y0, w0, y0 + nh))
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    lum = 0.34 * arr[..., 0] + 0.56 * arr[..., 1] + 0.10 * arr[..., 2]
    p03, p97 = np.percentile(lum, [3, 97])
    lum = np.clip((lum - p03) / max(0.08, p97 - p03), 0, 1)
    lum = np.clip((lum - 0.5) * 1.28 + 0.5, 0, 1)
    pn = fbm(th, tw, seed=seed)
    yy, xx = np.mgrid[0:th, 0:tw]
    ht = 0.032 * np.sin((xx + yy) * 0.88) * np.sin((xx - yy) * 0.88)
    edge = np.clip((np.maximum(np.abs(xx / tw - 0.5) * 2, np.abs(yy / th - 0.5) * 2) - 0.80) / 0.20, 0, 1) ** 1.5 * 0.36
    lt = np.clip(lum + ht + (pn - 0.5) * 0.10 - edge, 0, 1)
    rgb = np.stack([22 + lt * 216, 20 + lt * 208, 17 + lt * 192], axis=-1).astype(np.uint8)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    Image.fromarray(rgb, "RGB").save(out_path, quality=94)
    print("Baked archival plate:", os.path.basename(out_path))


def matte_diorama(src_path: str, out_dir: str, stem: str, top_safe: bool = False) -> None:
    """v3.5 Hybrid: Remove charcoal studio backdrop -> seamless RGBA cut + 2.5D selective mustard-gold parallax layer."""
    if not os.path.exists(src_path):
        return
    im = Image.open(src_path).convert("RGB")
    tw, th = 1600, 900
    tar = tw / th
    w0, h0 = im.size
    if w0 / h0 > tar:
        nw = int(h0 * tar)
        x0 = (w0 - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h0))
    else:
        nh = int(w0 / tar)
        y0 = (h0 - nh) // 2
        im = im.crop((0, y0, w0, y0 + nh))
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    lum = 0.30 * arr[..., 0] + 0.59 * arr[..., 1] + 0.11 * arr[..., 2]
    sat = np.max(arr, axis=-1) - np.min(arr, axis=-1)
    fg_score = np.maximum((lum - 110.0) / 38.0, (sat - 42.0) / 38.0)
    alpha = np.clip(fg_score, 0.0, 1.0)
    a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L")
    closed = a_img.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(1.6))
    alpha_clean = np.maximum(alpha, np.asarray(closed, dtype=np.float32) / 255.0)

    yy, xx = np.mgrid[0:th, 0:tw]
    nx = np.abs(xx / (tw * 0.5) - 1.0)
    ny = np.abs(yy / (th * 0.5) - 1.0)
    if top_safe:
        edge_fade = np.clip(1.0 - np.maximum((nx - 0.90) / 0.10, ((yy / th) - 0.92) / 0.08), 0.0, 1.0)
    else:
        edge_fade = np.clip(1.0 - np.maximum((nx - 0.90) / 0.10, (ny - 0.90) / 0.10), 0.0, 1.0)
    alpha_final = np.clip(alpha_clean * edge_fade, 0.0, 1.0)

    out_rgb = np.clip((arr - 128.0) * 1.05 + 128.0, 0, 255).astype(np.uint8)
    os.makedirs(out_dir, exist_ok=True)
    Image.fromarray(np.dstack([out_rgb, (alpha_final * 255).astype(np.uint8)]), "RGBA").save(os.path.join(out_dir, f"{stem}_cut.png"))

    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    gold_mask = np.clip(((r - b) - 50.0) / 55.0, 0.0, 1.0) * np.clip(((g - b) - 25.0) / 45.0, 0.0, 1.0) * alpha_final
    g_img = Image.fromarray((gold_mask * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.4))
    Image.fromarray(np.dstack([out_rgb, np.asarray(g_img, dtype=np.uint8)]), "RGBA").save(os.path.join(out_dir, f"{stem}_gold.png"))
    print(f"Matted 2.5D diorama: {stem}_cut.png & {stem}_gold.png")


def bake_newspaper(out_path: str, seed: int, masthead: str, date_str: str, h1: str, h2: str, h3: str, paragraphs: list[str]) -> None:
    W, H = 1280, 1280
    pn = fbm(H, W, seed=seed)
    base = np.stack(
        [np.clip(226 * (0.92 + 0.14 * (pn - 0.5)), 20, 248), np.clip(218 * (0.92 + 0.14 * (pn - 0.5)), 20, 248), np.clip(202 * (0.92 + 0.14 * (pn - 0.5)), 20, 248)],
        axis=-1,
    ).astype(np.uint8)
    im = Image.fromarray(base, "RGB")
    d = ImageDraw.Draw(im)
    ink, soft = (26, 24, 22), (58, 54, 48)
    d.line((36, 36, W - 36, 36), fill=ink, width=5)
    d.text((44, 52), masthead, font=load_font("serif_bold", 42), fill=ink)
    d.text((W - 360, 70), date_str, font=load_font("serif_bold", 22), fill=soft)
    d.line((36, 122, W - 36, 122), fill=ink, width=4)
    d.text((44, 136), h1, font=load_font("condensed", 80), fill=ink)
    d.line((36, 250, W - 36, 250), fill=ink, width=3)
    d.text((44, 266), h2, font=load_font("serif_bold", 34), fill=ink)
    d.text((W // 2 + 20, 266), h3, font=load_font("condensed", 34), fill=(175, 118, 8))
    fb = load_font("serif", 19)
    rg = random.Random(seed + 9)
    for c in range(4):
        cx = 44 + c * 298
        y = 340
        while y < H - 55:
            words = paragraphs[rg.randrange(len(paragraphs))].split()
            line = ""
            for wt in words:
                t = (line + " " + wt).strip()
                if d.textlength(t, font=fb) <= 272:
                    line = t
                else:
                    d.text((cx, y), line, font=fb, fill=soft)
                    y += 24
                    line = wt
                    if y >= H - 55:
                        break
            if line and y < H - 55:
                d.text((cx, y), line, font=fb, fill=soft)
                y += 30
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    im.save(out_path, quality=91)
    print("Baked newspaper:", os.path.basename(out_path))


async def run_manifest(project_dir: str, manifest_path: str) -> None:
    cfg = json.load(open(manifest_path, encoding="utf-8"))
    raw_dir = os.path.join(project_dir, "assets", "raw")
    mask_dir = os.path.join(project_dir, "assets", "masks")
    cut_dir = os.path.join(project_dir, "assets", "cutouts")
    tex_dir = os.path.join(project_dir, "assets", "textures")
    dio_dir = os.path.join(project_dir, "assets", "dioramas")
    for d in [raw_dir, mask_dir, cut_dir, tex_dir, dio_dir]:
        os.makedirs(d, exist_ok=True)

    portraits = []
    for p in cfg.get("portraits", []):
        dest = os.path.join(raw_dir, f"{p['key']}.jpg")
        ok = fetch_wiki_lead(p.get("wiki", ""), dest) or fetch_commons(p.get("commons", ""), dest)
        if ok:
            portraits.append(p["key"])

    if portraits:
        await segment_portraits(project_dir, portraits)
        for i, key in enumerate(portraits):
            make_portrait_cutout(raw_dir, mask_dir, cut_dir, key, 100 + i * 23, False, "_cream")
            make_portrait_cutout(raw_dir, mask_dir, cut_dir, key, 200 + i * 23, True, "_gold")

    for i, lm in enumerate(cfg.get("plates", [])):
        dest = os.path.join(raw_dir, f"{lm['key']}.jpg")
        ok = fetch_wiki_lead(lm.get("wiki", ""), dest) or fetch_commons(lm.get("commons", ""), dest)
        if ok:
            bake_plate(dest, os.path.join(tex_dir, f"plate_{lm['key']}.jpg"), seed=611 + i * 13)

    for dio in cfg.get("dioramas", []):
        matte_diorama(os.path.join(project_dir, dio["src"]), dio_dir, dio["stem"], top_safe=dio.get("top_safe", False))

    for i, nw in enumerate(cfg.get("newspapers", [])):
        bake_newspaper(
            os.path.join(tex_dir, nw["file"]), 771 + i,
            nw["masthead"], nw["date"], nw["h1"], nw["h2"], nw["h3"], nw["paragraphs"],
        )


def main():
    ap = argparse.ArgumentParser(description="PaperKit Studio cross-platform asset toolkit.")
    ap.add_argument("--project", required=True, help="Episode project directory.")
    ap.add_argument("--manifest", required=True, help="JSON manifest specifying portraits, plates, dioramas, and newspapers.")
    args = ap.parse_args()
    asyncio.run(run_manifest(os.path.abspath(args.project), os.path.abspath(args.manifest)))


if __name__ == "__main__":
    main()
