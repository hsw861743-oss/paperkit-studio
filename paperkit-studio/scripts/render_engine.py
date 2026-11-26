"""Cross-Platform Multi-Worker Renderer, Dual-Cover Exporter & AV Verifier for PaperKit Studio."""
import argparse
import asyncio
import base64
import json
import os
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import aiohttp
from PIL import Image

from common import find_chrome, find_ffmpeg


class HighBacklogHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128


def start_http(root_dir: str):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=root_dir, **kw)
        def log_message(self, *a):
            pass

    srv = HighBacklogHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def launch_chrome(chrome_bin: str, url: str, debug_port: int, prof_dir: str):
    os.makedirs(prof_dir, exist_ok=True)
    return subprocess.Popen(
        [
            chrome_bin, "--headless=new", "--disable-gpu-sandbox", "--no-first-run",
            f"--remote-debugging-port={debug_port}", f"--user-data-dir={prof_dir}",
            "--window-size=1920,1080", url,
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


async def connect_ws(sess, debug_port: int):
    for _ in range(80):
        try:
            async with sess.get(f"http://127.0.0.1:{debug_port}/json") as r:
                pages = [t["webSocketDebuggerUrl"] for t in await r.json() if t.get("type") == "page"]
                if pages:
                    return await sess.ws_connect(pages[0], max_msg_size=128 * 1024 * 1024)
        except Exception:
            pass
        await asyncio.sleep(0.2)
    raise RuntimeError(f"Chrome remote debugging port {debug_port} unreachable.")


async def cdp_eval(ws, mid: int, expr: str):
    await ws.send_json({"id": mid, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True, "awaitPromise": True}})
    while True:
        m = await ws.receive_json()
        if m.get("id") == mid:
            if "exceptionDetails" in m.get("result", {}):
                raise RuntimeError("JS Exception: " + json.dumps(m["result"]["exceptionDetails"]))
            return m.get("result", {}).get("result", {}).get("value")


async def wait_ready(ws, start_id: int = 1) -> int:
    mid = start_id
    for _ in range(120):
        v = await cdp_eval(ws, mid, "JSON.stringify({ready: !!window.__READY, err: window.__ERR || null})")
        mid += 1
        if v:
            st = json.loads(v)
            if st.get("err"):
                raise RuntimeError("Page error: " + str(st["err"]))
            if st.get("ready"):
                return mid
        await asyncio.sleep(0.2)
    raise TimeoutError("Page did not reach window.__READY = true.")


async def render_cover(chrome_bin: str, port: int, mode: str, out_path: str, seg_dir: str, debug_port: int) -> None:
    prof = os.path.join(seg_dir, f"prof_cov_{mode}")
    proc = launch_chrome(chrome_bin, f"http://127.0.0.1:{port}/web/cover.html?mode={mode}", debug_port, prof)
    try:
        async with aiohttp.ClientSession() as sess:
            async with await connect_ws(sess, debug_port) as ws:
                mid = await wait_ready(ws, 1)
                data_url = await cdp_eval(ws, mid, "window.getCoverPng()")
                raw = base64.b64decode(data_url.split(",", 1)[1])
                with open(out_path, "wb") as f:
                    f.write(raw)
                print(f"Saved cover ({mode}): {out_path} ({len(raw)//1024} KB)")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except Exception:
            proc.kill()


async def run_preview(project_dir: str, cover_prefix: str, base_port: int) -> None:
    chrome_bin = find_chrome()
    out_dir = os.path.join(project_dir, "output")
    seg_dir = os.path.join(project_dir, "_segs")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(seg_dir, exist_ok=True)
    tl = json.load(open(os.path.join(project_dir, "audio", "timeline.json"), encoding="utf-8"))
    srv, port = start_http(project_dir)

    scenes = tl["scenes"]
    prof = os.path.join(seg_dir, "prof_prev")
    proc = launch_chrome(chrome_bin, f"http://127.0.0.1:{port}/web/engine.html", base_port, prof)
    frames = []
    try:
        async with aiohttp.ClientSession() as sess:
            async with await connect_ws(sess, base_port) as ws:
                mid = await wait_ready(ws, 1)
                for sc in scenes:
                    ts = sc["start"] + sc["duration"] * 0.82
                    data_url = await cdp_eval(ws, mid, f"window.getFrameDataUrl({ts:.4f}, 0.90)")
                    mid += 1
                    fp = os.path.join(seg_dir, f"prev_{sc['id']}.jpg")
                    open(fp, "wb").write(base64.b64decode(data_url.split(",", 1)[1]))
                    frames.append(fp)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except Exception:
            proc.kill()

    cols = 4 if len(frames) > 6 else min(max(1, len(frames)), 3)
    rows = (len(frames) + cols - 1) // cols
    tw, th = (480, 270) if cols == 4 else (640, 360)
    sheet = Image.new("RGB", (tw * cols, th * rows), (14, 14, 16))
    for i, fp in enumerate(frames):
        r, c = divmod(i, cols)
        sheet.paste(Image.open(fp).resize((tw, th), Image.Resampling.LANCZOS), (c * tw, r * th))
    sp = os.path.join(out_dir, f"preview_sheet_{len(frames)}.jpg")
    sheet.save(sp, quality=91)
    print(f"Saved {len(frames)}-scene preview sheet: {sp}")

    if os.path.exists(os.path.join(project_dir, "web", "cover.html")):
        await render_cover(chrome_bin, port, "16x9", os.path.join(out_dir, f"{cover_prefix}_cover_16x9.png"), seg_dir, base_port + 1)
        await render_cover(chrome_bin, port, "4x3", os.path.join(out_dir, f"{cover_prefix}_cover_4x3.png"), seg_dir, base_port + 2)
    srv.shutdown()


async def worker_render(chrome_bin: str, ffmpeg_bin: str, port: int, seg_dir: str, w_idx: int, f_start: int, f_end: int, fps: int, base_port: int) -> str:
    await asyncio.sleep(w_idx * 0.5)
    dp = base_port + 10 + w_idx
    prof = os.path.join(seg_dir, f"prof_w{w_idx}")
    seg_path = os.path.join(seg_dir, f"seg_{w_idx:02d}.mp4")
    proc = launch_chrome(chrome_bin, f"http://127.0.0.1:{port}/web/engine.html", dp, prof)
    ff_log = open(seg_path + ".ffmpeg.log", "wb")
    ff = subprocess.Popen(
        [
            ffmpeg_bin, "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", seg_path,
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_log,
    )
    t0 = time.time()
    count = f_end - f_start
    try:
        async with aiohttp.ClientSession() as sess:
            async with await connect_ws(sess, dp) as ws:
                mid = await wait_ready(ws, 1)
                for idx, f in enumerate(range(f_start, f_end)):
                    ts = f / float(fps)
                    data_url = await cdp_eval(ws, mid, f"window.getFrameDataUrl({ts:.5f}, 0.90)")
                    mid += 1
                    ff.stdin.write(base64.b64decode(data_url.split(",", 1)[1]))
                    if (idx + 1) % 300 == 0 or (idx + 1) == count:
                        el = time.time() - t0
                        print(f"[W{w_idx}] {idx+1}/{count} ({(idx+1)/max(el,0.01):.1f} fps)", flush=True)
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError(f"FFmpeg worker {w_idx} failed.")
    finally:
        ff_log.close()
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except Exception:
            proc.kill()
    return seg_path


async def run_full(project_dir: str, out_name: str, workers: int, base_port: int) -> None:
    t0 = time.time()
    chrome_bin = find_chrome()
    ffmpeg_bin, _ = find_ffmpeg()
    out_dir = os.path.join(project_dir, "output")
    seg_dir = os.path.join(project_dir, "_segs")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(seg_dir, exist_ok=True)
    tl = json.load(open(os.path.join(project_dir, "audio", "timeline.json"), encoding="utf-8"))
    fps = tl.get("fps", 30)
    total_frames = int(round(tl["total_duration"] * fps))
    print(f"Rendering {total_frames} frames @ {fps}fps ({tl['total_duration']:.2f}s) across {workers} workers...")

    srv, port = start_http(project_dir)
    chunk = (total_frames + workers - 1) // workers
    tasks = []
    for w in range(workers):
        fs, fe = w * chunk, min(total_frames, (w + 1) * chunk)
        if fs < fe:
            tasks.append(worker_render(chrome_bin, ffmpeg_bin, port, seg_dir, w, fs, fe, fps, base_port))
    segs = await asyncio.gather(*tasks)

    concat_txt = os.path.join(seg_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s.replace(chr(92), '/')}'\n")
    final_mp4 = os.path.join(out_dir, out_name)
    subprocess.run(
        [
            ffmpeg_bin, "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-i", os.path.join(project_dir, "audio", "final_mix.wav"),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart", final_mp4,
        ],
        check=True,
    )
    srv.shutdown()
    mb = os.path.getsize(final_mp4) / (1024 * 1024)
    print(f"DONE! {final_mp4} ({mb:.2f} MB) in {time.time() - t0:.1f}s")


def run_verify(project_dir: str, out_name: str) -> None:
    ffmpeg_bin, ffprobe_bin = find_ffmpeg()
    mp4 = os.path.join(project_dir, "output", out_name)
    tl = json.load(open(os.path.join(project_dir, "audio", "timeline.json"), encoding="utf-8"))
    info = subprocess.check_output(
        [ffprobe_bin, "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels", "-of", "json", mp4]
    ).decode()
    print(info)
    scenes = tl["scenes"]
    idxs = sorted(set([0, len(scenes) // 2, max(0, len(scenes) - 2)]))
    seg_dir = os.path.join(project_dir, "_segs")
    os.makedirs(seg_dir, exist_ok=True)
    for idx in idxs:
        sc = scenes[idx]
        clip = os.path.join(seg_dir, f"verify_{sc['id']}.mp4")
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-ss", f"{sc['start']:.2f}", "-t", f"{sc['duration']:.2f}", "-i", mp4,
                "-vf", "scale=960:540", "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-c:a", "aac", "-b:a", "128k", clip,
            ],
            check=True,
        )
        print(f"Extracted verification clip: {clip} ({sc['duration']:.2f}s)")


def main():
    ap = argparse.ArgumentParser(description="PaperKit Studio multi-worker renderer and verifier.")
    ap.add_argument("mode", choices=["preview", "full", "verify"])
    ap.add_argument("--project", required=True, help="Episode project directory.")
    ap.add_argument("--out-name", default="final_paperkit_1080p30.mp4", help="Output MP4 filename.")
    ap.add_argument("--cover-prefix", default="paperkit", help="Filename prefix for dual covers.")
    ap.add_argument("--workers", type=int, default=4, help="Parallel Chrome render workers.")
    ap.add_argument("--base-port", type=int, default=9850, help="Starting CDP debug port.")
    args = ap.parse_args()
    proj = os.path.abspath(args.project)
    if args.mode == "preview":
        asyncio.run(run_preview(proj, args.cover_prefix, args.base_port))
    elif args.mode == "full":
        asyncio.run(run_full(proj, args.out_name, args.workers, args.base_port))
    else:
        run_verify(proj, args.out_name)


if __name__ == "__main__":
    main()
