"""Cross-platform environment detection for PaperKit Studio (Windows / macOS / Linux)."""
import os
import platform
import shutil
from PIL import ImageFont


def find_chrome() -> str:
    """Locate Google Chrome / Chromium / Edge executable across platforms."""
    env_p = os.environ.get("CHROME_PATH") or os.environ.get("PAPERKIT_CHROME")
    if env_p and os.path.exists(env_p):
        return env_p

    sys_name = platform.system()
    candidates = []
    if sys_name == "Windows":
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
        ]
    elif sys_name == "Darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ]
    else:
        for bin_name in ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]:
            found = shutil.which(bin_name)
            if found:
                return found

    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError(
        "Chrome/Chromium executable not found. Install Google Chrome or set CHROME_PATH."
    )


def find_ffmpeg() -> tuple[str, str]:
    """Locate ffmpeg and ffprobe on PATH."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise FileNotFoundError("ffmpeg and ffprobe must be installed and available on PATH.")
    return ffmpeg, ffprobe


def load_font(style: str, size: int):
    """Load a bold/condensed/serif system font across Windows, macOS, and Linux."""
    sys_name = platform.system()
    if sys_name == "Windows":
        fdir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        table = {
            "condensed": [os.path.join(fdir, "impact.ttf"), os.path.join(fdir, "ariblk.ttf")],
            "serif_bold": [os.path.join(fdir, "georgiab.ttf"), os.path.join(fdir, "timesbd.ttf")],
            "serif": [os.path.join(fdir, "georgia.ttf"), os.path.join(fdir, "times.ttf")],
        }
    elif sys_name == "Darwin":
        table = {
            "condensed": ["/System/Library/Fonts/Supplemental/Impact.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf"],
            "serif_bold": ["/System/Library/Fonts/Supplemental/Georgia Bold.ttf", "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"],
            "serif": ["/System/Library/Fonts/Supplemental/Georgia.ttf", "/System/Library/Fonts/Supplemental/Times New Roman.ttf"],
        }
    else:
        table = {
            "condensed": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"],
            "serif_bold": ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"],
            "serif": ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"],
        }
    for path in table.get(style, []):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()
