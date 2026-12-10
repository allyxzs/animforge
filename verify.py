"""Verificação headless do AnimForge: editor, timeline, onion skin, preview, import/export, GIF, JSON, biblioteca."""
import asyncio
import base64
import functools
import http.server
import io
import json
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path("/home/hatch/workspace/animforge")
CHROME = "/home/hatch/workspace/mazora-run/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8332
URL = f"http://127.0.0.1:{PORT}/index.html"

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def make_png(size, pixels):
    """pixels: dict (x, y) -> (r, g, b, a). Retorna bytes PNG."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    for (x, y), c in pixels.items():
        img.putpixel((x, y), c)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


async def opaque_px(page, canvas_id):
    return await page.evaluate(
        """(id) => {
          const c = document.getElementById(id);
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
          let n = 0;
          for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++;
          return n;
        }""",
        canvas_id,
    )


async def drop_png(page, png_bytes, filename="teste.png"):
    b64 = base64.b64encode(png_bytes).decode()
    await page.evaluate(
        """([b64, filename]) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const file = new File([bytes], filename, { type: 'image/png' });
          const dt = new DataTransfer();
          dt.items.add(file);
          const zone = document.getElementById('dropZone');
          zone.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
        }""",
        [b64, filename],
    )
    await page.wait_for_timeout(500)


async def main():
    serve()
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1600, "height": 1000})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(URL)
        await page.wait_for_timeout(600)

        # 1. carrega com título
        title = await page.locator("h1").inner_text()
        check("app carrega com título AnimForge", "AnimForge" in title, title)

        # 2. mascote Lia desenhado (166 pixels opacos)
        px = await opaque_px(page, "mascot")
        check("mascote Lia desenhado", px == 166, f"{px} pixels opacos")

        # 3. preset Lia tem 4 frames distintos
        st = await page.evaluate("() => window.AF.getState()")
        check("preset Lia inicial tem 4 frames", st["frameCount"] == 4 and st["name"] == "Lia andando",
              f"{st['frameCount']} frames, nome={st['name']}")
        hashes = [await page.evaluate(f"() => window.AF.frameDataURL({i})") for i in range(4)]
        check("frames da Lia andando são distintos", len(set(hashes)) == 4,
              f"{len(set(hashes))} hashes distintos em 4 frames")

        # 4. preview anima (vários hashes ao longo do tempo; o ciclo tem 4 frames,
        #    então uma única comparação pode cair no mesmo frame)
        seen = set()
        for _ in range(5):
            seen.add(await page.evaluate("() => window.AF.previewDataURL()"))
            await page.wait_for_timeout(150)
        check("preview anima (hash muda com o tempo)", len(seen) >= 2,
              f"{len(seen)} hashes distintos em 5 amostras")

        # 5. desenhar com o mouse altera o pixel (célula 0,0 é transparente na Lia)
        await page.evaluate("() => { window.AF.selectFrame(0); window.AF.setTool('pencil'); window.AF.setColor('#ff0000'); }")
        box = await page.locator("#editor").bounding_box()
        cell = box["width"] / 16
        await page.mouse.click(box["x"] + cell * 0.5, box["y"] + cell * 0.5)
        await page.wait_for_timeout(150)
        pxv = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        check("desenhar com o mouse pinta o pixel", pxv == "#ff0000", f"pixel={pxv}")

        # 6. borracha apaga o pixel
        await page.evaluate("() => window.AF.setTool('eraser')")
        await page.mouse.click(box["x"] + cell * 0.5, box["y"] + cell * 0.5)
        await page.wait_for_timeout(150)
        pxv = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        check("borracha apaga o pixel", pxv is None, f"pixel={pxv}")

        # 7. preenchimento pinta a região
        await page.evaluate("() => window.AF.fillAt(0, 0, 0, '#00ff00')")
        await page.wait_for_timeout(150)
        pxv = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        filled = await page.evaluate("() => window.AF.getFrame(0).filter(c => c === '#00ff00').length")
        check("preenchimento (flood fill) pinta a região", pxv == "#00ff00" and filled > 10,
              f"{filled} pixels verdes")
        await page.evaluate("() => window.AF.applyPreset('lia')")
        await page.wait_for_timeout(200)

        # 8. conta-gotas captura a cor do pixel
        await page.evaluate("() => { window.AF.selectFrame(0); window.AF.setTool('picker'); }")
        # cabelo da Lia: célula (8,0) é H (#99293f)
        await page.mouse.click(box["x"] + cell * 8.5, box["y"] + cell * 0.5)
        await page.wait_for_timeout(150)
        col = await page.evaluate("() => window.AF.getState().color")
        check("conta-gotas captura a cor do pixel", col == "#99293f", f"cor={col}")

        # 9. timeline: adicionar frame
        n0 = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        await page.locator("#btnAddFrame").click()
        await page.wait_for_timeout(150)
        n1 = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        check("timeline adiciona frame", n1 == n0 + 1, f"{n0} -> {n1}")

        # 10. timeline: duplicar frame
        await page.locator("#btnDupFrame").click()
        await page.wait_for_timeout(150)
        n2 = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        check("timeline duplica frame", n2 == n1 + 1, f"{n1} -> {n2}")

        # 11. timeline: mover para a esquerda troca a ordem
        await page.evaluate("() => { window.AF.setPixel(0, 0, 0, '#ff0000'); window.AF.selectFrame(1); window.AF.setPixel(1, 0, 0, '#0000ff'); window.AF.selectFrame(1); }")
        await page.wait_for_timeout(150)
        await page.locator("#btnMoveLeft").click()
        await page.wait_for_timeout(150)
        a = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        b = await page.evaluate("() => window.AF.getPixel(1, 0, 0)")
        check("timeline move frame para a esquerda", a == "#0000ff" and b == "#ff0000", f"f0={a}, f1={b}")

        # 12. timeline: mover para a direita volta a ordem
        await page.locator("#btnMoveRight").click()
        await page.wait_for_timeout(150)
        a = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        b = await page.evaluate("() => window.AF.getPixel(1, 0, 0)")
        check("timeline move frame para a direita", a == "#ff0000" and b == "#0000ff", f"f0={a}, f1={b}")

        # 13. timeline: excluir frame
        n3 = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        await page.locator("#btnDelFrame").click()
        await page.wait_for_timeout(150)
        n4 = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        check("timeline exclui frame", n4 == n3 - 1, f"{n3} -> {n4}")

        # 14. timeline: limpar frame
        await page.evaluate("() => { window.AF.selectFrame(0); }")
        await page.locator("#btnClearFrame").click()
        await page.wait_for_timeout(150)
        cnt = await page.evaluate("() => window.AF.getFrame(0).filter(c => c !== null).length")
        check("timeline limpa o frame", cnt == 0, f"{cnt} pixels restantes")
        await page.evaluate("() => window.AF.applyPreset('lia')")
        await page.wait_for_timeout(200)

        # 15. onion skin liga/desliga e muda o desenho do editor
        await page.evaluate("() => { window.AF.selectFrame(1); window.AF.setOnion(false, false); }")
        await page.wait_for_timeout(150)
        off = await page.evaluate("() => window.AF.editorDataURL()")
        await page.evaluate("() => window.AF.setOnion(true, false)")
        await page.wait_for_timeout(150)
        on = await page.evaluate("() => window.AF.editorDataURL()")
        check("onion skin muda o desenho do editor", off != on)
        await page.evaluate("() => window.AF.setOnion(false, false)")

        # 16. FPS muda o intervalo da prévia
        await page.evaluate("() => window.AF.setFPS(24)")
        st = await page.evaluate("() => window.AF.getState()")
        f1 = await page.evaluate("() => window.AF.previewFrame()")
        await page.wait_for_timeout(500)
        f2 = await page.evaluate("() => window.AF.previewFrame()")
        fast_changes = f1 != f2
        await page.evaluate("() => window.AF.setFPS(1)")
        g1 = await page.evaluate("() => window.AF.previewFrame()")
        await page.wait_for_timeout(300)
        g2 = await page.evaluate("() => window.AF.previewFrame()")
        check("FPS 24 avança a prévia e FPS 1 quase não avança",
              st["fps"] == 24 and fast_changes and g1 == g2,
              f"fps={st['fps']}, 24fps mudou={fast_changes}, 1fps igual={g1 == g2}")
        await page.evaluate("() => window.AF.setFPS(8)")

        # 17. importar PNG via drag-and-drop cria frame com o pixel certo
        n_before = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        png = make_png((16, 16), {(5, 5): (255, 0, 0, 255), (6, 6): (0, 255, 0, 255)})
        await drop_png(page, png)
        n_after = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        pxv = await page.evaluate("() => window.AF.getPixel(window.AF.getState().current, 5, 5)")
        check("importar PNG via drop cria frame", n_after == n_before + 1 and pxv == "#ff0000",
              f"{n_before} -> {n_after} frames, pixel={pxv}")

        # 18. importar folha de sprites com 4 colunas cria 4 frames
        await page.locator("#selImportMode").select_option("sheet")
        await page.locator("#inpCols").fill("4")
        sheet = Image.new("RGBA", (64, 16), (0, 0, 0, 0))
        for k, c in enumerate([(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 0, 255)]):
            for x in range(16):
                for y in range(16):
                    sheet.putpixel((k * 16 + x, y), c)
        buf = io.BytesIO()
        sheet.save(buf, "PNG")
        n_before = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        await drop_png(page, buf.getvalue(), "folha.png")
        n_after = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        first = await page.evaluate("() => window.AF.getFrame(window.AF.getState().frameCount - 4)")
        check("importar folha com 4 colunas cria 4 frames",
              n_after == n_before + 4 and first[0] == "#ff0000",
              f"{n_before} -> {n_after} frames, 1º pixel da 1ª fatia={first[0]}")
        await page.locator("#selImportMode").select_option("frame")

        # 19. exportar GIF válido (Pillow: formato, nº de frames, tamanho)
        n_frames = (await page.evaluate("() => window.AF.getState()"))["frameCount"]
        b64 = await page.evaluate("() => window.AF.exportGIF()")
        data = base64.b64decode(b64)
        gif = Image.open(io.BytesIO(data))
        check("export GIF válido (Pillow, nº de frames correto)",
              gif.format == "GIF" and gif.n_frames == n_frames and gif.size == (16, 16),
              f"formato={gif.format}, frames={gif.n_frames}/{n_frames}, size={gif.size}, {len(data)} bytes")

        # 20. exportar folha PNG com largura = frames × tamanho
        durl = await page.evaluate("() => window.AF.exportSheetPNG()")
        img = Image.open(io.BytesIO(base64.b64decode(durl.split(",", 1)[1])))
        check("export folha PNG com largura = frames × tamanho",
              img.format == "PNG" and img.size == (n_frames * 16, 16),
              f"size={img.size}, esperado=({n_frames * 16}, 16)")

        # 21. JSON exporta e reimporta igual
        exported = await page.evaluate("() => window.AF.exportJSON()")
        check("export JSON no formato próprio", exported["app"] == "animforge" and exported["version"] == "1.0.0"
              and len(exported["frames"]) == n_frames,
              f"app={exported['app']}, frames={len(exported['frames'])}")
        await page.evaluate("() => window.AF.applyPreset('slime')")
        await page.wait_for_timeout(200)
        res = await page.evaluate("(d) => window.AF.importJSON(d)", exported)
        st = await page.evaluate("() => window.AF.getState()")
        check("JSON exportado reimporta igual", res["ok"] and st["frameCount"] == n_frames,
              f"ok={res.get('ok')}, frames={st['frameCount']}")

        # 22. JSON inválido é rejeitado sem alterar nada
        before = await page.evaluate("() => JSON.stringify(window.AF.exportJSON())")
        res = await page.evaluate("() => window.AF.importJSON({app: 'outro', frames: []})")
        after = await page.evaluate("() => JSON.stringify(window.AF.exportJSON())")
        check("JSON de outro app é rejeitado", not res["ok"] and before == after,
              res.get("error", ""))
        res2 = await page.evaluate("() => window.AF.importJSON('não é json')")
        check("texto que não é JSON é rejeitado", not res2["ok"], res2.get("error", ""))

        # 23. preset slime tem 4 frames distintos
        await page.evaluate("() => window.AF.applyPreset('slime')")
        await page.wait_for_timeout(200)
        hashes = [await page.evaluate(f"() => window.AF.frameDataURL({i})") for i in range(4)]
        st = await page.evaluate("() => window.AF.getState()")
        check("preset Slime pulando tem 4 frames distintos",
              st["frameCount"] == 4 and len(set(hashes)) == 4,
              f"{len(set(hashes))} hashes distintos")

        # 24. biblioteca salva e sobrevive a reload
        await page.evaluate("() => window.AF.applyPreset('lia')")
        await page.wait_for_timeout(200)
        await page.locator("#saveName").fill("Biblio Teste")
        await page.locator("#btnSaveLib").click()
        await page.wait_for_timeout(300)
        items = await page.locator("#libList li").all_inner_texts()
        check("salvar na biblioteca lista a animação", any("Biblio Teste" in t for t in items), str(items))
        await page.reload()
        await page.wait_for_timeout(500)
        items = await page.locator("#libList li").all_inner_texts()
        check("biblioteca sobrevive a reload", any("Biblio Teste" in t for t in items), str(items))

        # 25. autosave sobrevive a reload
        await page.locator("#animName").fill("Autosave Teste")
        await page.locator("#animName").dispatch_event("change")
        await page.wait_for_timeout(500)
        await page.reload()
        await page.wait_for_timeout(500)
        st = await page.evaluate("() => window.AF.getState()")
        check("autosave sobrevive a reload", st["name"] == "Autosave Teste", f"nome={st['name']}")

        # 26. undo / redo
        await page.evaluate("() => { window.AF.selectFrame(0); window.AF.setPixel(0, 0, 0, '#ff0000'); }")
        await page.wait_for_timeout(150)
        p1 = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        await page.locator("#btnUndo").click()
        await page.wait_for_timeout(150)
        p2 = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        await page.locator("#btnRedo").click()
        await page.wait_for_timeout(150)
        p3 = await page.evaluate("() => window.AF.getPixel(0, 0, 0)")
        check("undo / redo restauram o pixel", p1 == "#ff0000" and p2 is None and p3 == "#ff0000",
              f"depois de pintar={p1}, undo={p2}, redo={p3}")

        # 27. zero erros de JS
        check("zero erros de JS", not errors, "; ".join(errors) if errors else "")

        fails = [c for c in CHECKS if not c[1]]
        print(f"\n{len(CHECKS)-len(fails)}/{len(CHECKS)} checks OK — erros de JS: {len(errors)}")
        if fails:
            print("FALHAS:", [f[0] for f in fails])
        else:
            print("TUDO OK — zero erros de JS")


if __name__ == "__main__":
    asyncio.run(main())
