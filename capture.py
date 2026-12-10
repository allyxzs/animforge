"""Capturas do AnimForge para o README (estados reais)."""
import asyncio
import functools
import hashlib
import http.server
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path("/home/hatch/workspace/animforge")
OUT = ROOT / "capturas"
CHROME = "/home/hatch/workspace/mazora-run/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8333


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    serve()
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = await browser.new_context(viewport={"width": 1600, "height": 1000})
        page = await ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        await page.wait_for_timeout(600)

        # Frame 1: editor com a Lia andando
        await page.evaluate("window.scrollTo(0,0)")
        await page.screenshot(path=str(OUT / "gif-editor.png"), full_page=True)
        await page.screenshot(path=str(OUT / "print-editor.png"), full_page=True)

        # Frame 2: pintando um frame (lápis vermelho no frame 2, onion skin ligado)
        await page.evaluate("() => { window.AF.selectFrame(1); window.AF.setTool('pencil'); window.AF.setColor('#ff0000'); window.AF.setOnion(true, false); }")
        box = await page.locator("#editor").bounding_box()
        cell = box["width"] / 16
        await page.mouse.click(box["x"] + cell * 8.5, box["y"] + cell * 2.5)
        await page.mouse.click(box["x"] + cell * 9.5, box["y"] + cell * 2.5)
        await page.wait_for_timeout(300)
        await page.evaluate("window.scrollTo(0,0)")
        await page.screenshot(path=str(OUT / "gif-pintando.png"), full_page=True)

        # Frame 3: preset slime pulando
        await page.locator("[data-preset='slime']").click()
        await page.wait_for_timeout(300)
        await page.evaluate("window.scrollTo(0,0)")
        await page.screenshot(path=str(OUT / "gif-slime.png"), full_page=True)

        # Frame 4: preview animando (espera alguns frames do ciclo)
        await page.evaluate("() => window.AF.setFPS(4)")
        await page.wait_for_timeout(900)
        await page.evaluate("window.scrollTo(0,0)")
        await page.screenshot(path=str(OUT / "gif-preview.png"), full_page=True)
        await page.screenshot(path=str(OUT / "print-animacao.png"), full_page=True)

        # GIF com os 4 frames distintos
        names = ["gif-editor.png", "gif-pintando.png", "gif-slime.png", "gif-preview.png"]
        frames = []
        hashes = []
        for name in names:
            path = OUT / name
            img = Image.open(path).convert("RGB")
            img.thumbnail((800, 500))
            frames.append(img)
            hashes.append(hashlib.md5(path.read_bytes()).hexdigest())
        frames[0].save(OUT / "demo.gif", save_all=True, append_images=frames[1:],
                        duration=1400, loop=0, optimize=True)
        print("demo.gif", (OUT / "demo.gif").stat().st_size, "bytes; frames distintos:", len(set(hashes)))
        print("MD5s:", hashes)
        print("erros de JS:", errors if errors else "0")


if __name__ == "__main__":
    asyncio.run(main())
