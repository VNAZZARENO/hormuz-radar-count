"""output/clip.mp4 and output/poster.png, frame by frame from visualization/index.html?clip=1. Arguments: folder, step."""
import subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FPS, DUR, POSTER = 30, 12, .93

def main(folder=None, step=1):
    tmp = Path(folder or tempfile.mkdtemp()); tmp.mkdir(parents=True, exist_ok=True); n = FPS * DUR; err = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True); g = b.new_page(viewport=dict(width=1080, height=1080), device_scale_factor=1)
        g.on("pageerror", lambda e: err.append(str(e))); g.goto((ROOT / "visualization/index.html").as_uri() + "?clip=1"); g.wait_for_function("window.READY===true", timeout=60000)
        for i in range(0, n, step): g.evaluate("t=>renderFrame(t)", i / n); g.screenshot(path=str(tmp / f"f{i:04d}.png"))
        g.evaluate("t=>renderFrame(t)", POSTER); g.screenshot(path=str(ROOT / "output/poster.png")); b.close()
    if err: sys.exit("; ".join(err))
    if step == 1:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "f%04d.png"), "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", "-threads", "2", str(ROOT / "output/clip.mp4")], check=True)
    print("ok", tmp)

def shots(folder):
    """Page at 1440 and 390 px, in pieces, plus any script error."""
    tmp = Path(folder); tmp.mkdir(parents=True, exist_ok=True); err = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for w, h in ((1440, 1000), (390, 844)):
            g = b.new_page(viewport=dict(width=w, height=h), device_scale_factor=1); g.on("pageerror", lambda e: err.append(str(e))); g.goto((ROOT / "visualization/index.html").as_uri()); g.wait_for_function("window.READY===true", timeout=60000); g.wait_for_timeout(500)
            H = g.evaluate("document.documentElement.scrollHeight"); print(w, H, "overflow", g.evaluate("document.documentElement.scrollWidth-innerWidth"))
            for i, y in enumerate(range(0, H, h)): g.evaluate("y=>scrollTo(0,y)", y); g.wait_for_timeout(60); g.screenshot(path=str(tmp / f"p{w}_{i:02d}.png"))
        b.close()
    print("errors", err)

if __name__ == "__main__":
    shots(sys.argv[2]) if sys.argv[1:2] == ["shots"] else main(sys.argv[1] if len(sys.argv) > 1 else None, int(sys.argv[2]) if len(sys.argv) > 2 else 1)
