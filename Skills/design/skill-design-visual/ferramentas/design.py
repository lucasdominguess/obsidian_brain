#!/usr/bin/env python3
"""Ferramentas de apoio ao design visual (skill-design-visual).

Comandos:
  render ENTRADA.html|.svg [--tamanho LxA] [--escala N] [--transparente] [--espera MS] [-o SAIDA.png]
  folha IMG [IMG ...] [--rotulos "A,B,C"] [--largura 480] [--colunas N] -o SAIDA.png
  revisar IMG [-o SAIDA.png]
  contraste TEXTO FUNDO [TEXTO FUNDO ...]
  paleta IMG [--cores 6] [-o AMOSTRA.png]
  exportar IMG [--larguras 1080,540] [--formatos png,webp,jpg] [--fundo "#ffffff"] [--pasta DIR]

Python 3.10+. "render" usa Microsoft Edge ou Google Chrome em modo headless (caminho em
DESIGN_NAVEGADOR, se quiser outro). Os demais comandos usam Pillow.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


# ---------- utilidades ----------

def falhar(msg: str) -> None:
    print(f"ERRO: {msg}", file=sys.stderr)
    raise SystemExit(1)


def pil():
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps  # noqa: F401
    except ImportError:
        falhar("Pillow não está instalado (pip install pillow). Peça ao usuário antes de instalar.")
    import PIL
    return PIL


def fonte(tamanho: int, negrito: bool = False):
    from PIL import ImageFont
    nomes = (["seguisb.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"] if negrito else []) + \
            ["segoeui.ttf", "DejaVuSans.ttf", "arial.ttf", "Helvetica.ttc"]
    for n in nomes:
        try:
            return ImageFont.truetype(n, tamanho)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()


def cor_rgb(txt: str) -> tuple[int, int, int]:
    h = txt.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        falhar(f"cor inválida: {txt} (use #rrggbb ou #rgb)")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def hex_de(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


# ---------- render ----------

def achar_navegador() -> str:
    env = os.environ.get("DESIGN_NAVEGADOR")
    if env and Path(env).exists():
        return env
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    local = os.environ.get("LOCALAPPDATA", "")
    candidatos = [
        rf"{pf86}\Microsoft\Edge\Application\msedge.exe",
        rf"{pf}\Microsoft\Edge\Application\msedge.exe",
        rf"{pf}\Google\Chrome\Application\chrome.exe",
        rf"{local}\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidatos:
        if c and Path(c).exists():
            return c
    for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(n):
            return shutil.which(n)  # type: ignore[return-value]
    falhar("não achei Edge nem Chrome. Defina DESIGN_NAVEGADOR com o caminho do executável.")
    return ""


def tamanho_svg(p: Path) -> tuple[int, int] | None:
    cab = p.read_text(encoding="utf-8", errors="ignore")[:4000]
    m = re.search(r"<svg\b[^>]*>", cab, re.S)
    if not m:
        return None
    tag = m.group(0)

    def attr(nome: str) -> str | None:
        a = re.search(rf'\s{nome}\s*=\s*["\']([^"\']+)["\']', tag)
        return a.group(1) if a else None

    w, h = attr("width"), attr("height")
    if w and h and re.fullmatch(r"[\d.]+(px)?", w) and re.fullmatch(r"[\d.]+(px)?", h):
        return round(float(w.rstrip("px"))), round(float(h.rstrip("px")))
    vb = attr("viewBox")
    if vb:
        partes = re.split(r"[\s,]+", vb.strip())
        if len(partes) == 4:
            return round(float(partes[2])), round(float(partes[3]))
    return None


def cmd_render(a: argparse.Namespace) -> None:
    entrada = Path(a.entrada).resolve()
    if not entrada.exists():
        falhar(f"arquivo não existe: {entrada}")
    ext = entrada.suffix.lower()
    if ext not in (".html", ".htm", ".svg"):
        falhar("render aceita .html, .htm ou .svg")
    if a.tamanho:
        m = re.fullmatch(r"(\d+)[xX×](\d+)", a.tamanho)
        if not m:
            falhar("use --tamanho LARGURAxALTURA, por exemplo 1080x1350")
        w, h = int(m.group(1)), int(m.group(2))
    elif ext == ".svg" and (t := tamanho_svg(entrada)):
        w, h = t
    else:
        falhar("informe --tamanho LARGURAxALTURA (o HTML deve ter html, body com o mesmo tamanho)")
    saida = Path(a.o).resolve() if a.o else entrada.with_suffix(".png")
    saida.parent.mkdir(parents=True, exist_ok=True)
    if saida.exists():
        saida.unlink()
    perfil = tempfile.mkdtemp(prefix="design-render-")
    args = [achar_navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--mute-audio",
            f"--user-data-dir={perfil}", f"--force-device-scale-factor={a.escala}",
            f"--window-size={w},{h}", f"--virtual-time-budget={a.espera}", f"--screenshot={saida}"]
    if a.transparente:
        args.append("--default-background-color=00000000")
    args.append(entrada.as_uri())
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        falhar("o navegador não respondeu em 90 s")
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
    if not saida.exists():
        falhar("o navegador não gerou a imagem.\n" + (r.stderr or r.stdout)[-800:])
    esperado = (round(w * a.escala), round(h * a.escala))
    try:
        pil()
        from PIL import Image
        with Image.open(saida) as im:
            real = im.size
    except SystemExit:
        real = esperado
    aviso = "" if real == esperado else f"  AVISO: esperado {esperado[0]}x{esperado[1]}"
    print(f"{saida}  {real[0]}x{real[1]}{aviso}")


# ---------- folha de direções ----------

def cmd_folha(a: argparse.Namespace) -> None:
    pil()
    from PIL import Image, ImageDraw
    caminhos = [Path(p) for p in a.imagens]
    for p in caminhos:
        if not p.exists():
            falhar(f"arquivo não existe: {p}")
    rotulos = [r.strip() for r in a.rotulos.split(",")] if a.rotulos else []
    rotulos += [chr(ord("A") + i) for i in range(len(rotulos), len(caminhos))]
    imgs = []
    for p in caminhos:
        im = Image.open(p).convert("RGBA")
        esc = a.largura / im.width
        imgs.append(im.resize((a.largura, max(1, round(im.height * esc))), Image.LANCZOS))
    cols = a.colunas or min(3, len(imgs))
    linhas = (len(imgs) + cols - 1) // cols
    pad, rot_h = 40, 56
    cel_h = max(i.height for i in imgs)
    larg = pad + cols * (a.largura + pad)
    alt = pad + linhas * (cel_h + rot_h + pad)
    folha = Image.new("RGB", (larg, alt), (231, 231, 234))
    d = ImageDraw.Draw(folha)
    f = fonte(24, negrito=True)
    for i, im in enumerate(imgs):
        c, l = i % cols, i // cols
        x = pad + c * (a.largura + pad)
        y = pad + l * (cel_h + rot_h + pad)
        d.rectangle([x - 1, y - 1, x + im.width, y + im.height], outline=(200, 200, 206))
        folha.paste(im, (x, y), im)
        d.text((x, y + im.height + 14), rotulos[i], fill=(39, 39, 42), font=f)
    saida = Path(a.o)
    saida.parent.mkdir(parents=True, exist_ok=True)
    folha.save(saida)
    print(f"{saida.resolve()}  {folha.width}x{folha.height}  ({len(imgs)} peças)")


# ---------- revisão visual ----------

def cmd_revisar(a: argparse.Namespace) -> None:
    pil()
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    p = Path(a.imagem)
    if not p.exists():
        falhar(f"arquivo não existe: {p}")
    orig = Image.open(p).convert("RGB")

    def em_largura(im, lw):
        return im.resize((lw, max(1, round(im.height * lw / im.width))), Image.LANCZOS)

    cel = em_largura(orig, 360)
    paineis = [
        ("celular (360 px)", cel),
        ("desfocada: hierarquia", cel.filter(ImageFilter.GaussianBlur(radius=6))),
        ("cinza: contraste de valor", ImageOps.grayscale(cel).convert("RGB")),
        ("miniatura (120 px)", em_largura(orig, 120)),
    ]
    pad, rot_h = 32, 44
    larg = pad + sum(im.width + pad for _, im in paineis)
    alt = pad + rot_h + max(im.height for _, im in paineis) + pad
    folha = Image.new("RGB", (larg, alt), (231, 231, 234))
    d = ImageDraw.Draw(folha)
    f = fonte(18, negrito=True)
    x = pad
    for nome, im in paineis:
        d.text((x, pad), nome, fill=(39, 39, 42), font=f)
        d.rectangle([x - 1, pad + rot_h - 1, x + im.width, pad + rot_h + im.height], outline=(200, 200, 206))
        folha.paste(im, (x, pad + rot_h))
        x += im.width + pad
    saida = Path(a.o) if a.o else p.with_name(p.stem + "_revisao.png")
    folha.save(saida)
    print(f"{saida.resolve()}  original {orig.width}x{orig.height}, proporção {orig.width / orig.height:.3f}")
    margens(orig)


def margens(im) -> None:
    """Estima a distância do conteúdo até cada borda, usando a cor dos cantos como fundo."""
    from PIL import Image, ImageChops
    w, h = im.size
    cantos = [im.getpixel(xy) for xy in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    fundo = tuple(sorted(c[i] for c in cantos)[1] for i in range(3))
    dif = ImageChops.difference(im, Image.new("RGB", im.size, fundo)).convert("L")
    caixa = dif.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not caixa:
        print("Margens: não achei conteúdo diferente do fundo.")
        return
    esq, topo, dir_, base = caixa[0], caixa[1], w - caixa[2], h - caixa[3]
    minimo = round(w * 0.06)
    print(f"Margens do conteúdo (estimadas pela cor dos cantos): esquerda {esq}, direita {dir_}, "
          f"topo {topo}, base {base} px.")
    curtas = [n for n, v in (("esquerda", esq), ("direita", dir_), ("topo", topo), ("base", base)) if v < minimo]
    if curtas:
        print(f"AVISO: abaixo de {minimo} px (6% da largura) em: {', '.join(curtas)}. Confira se é sangria "
              f"intencional ou texto apertado na borda. Fundo com gradiente ou textura engana esta medida.")
    print("Confira: na desfocada, a mancha mais forte é a mensagem principal? No celular e na miniatura, "
          "título e chamada ainda se leem? No cinza, texto e fundo se separam?")


# ---------- contraste WCAG ----------

def luminancia(rgb) -> float:
    def canal(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def cmd_contraste(a: argparse.Namespace) -> None:
    if len(a.cores) % 2:
        falhar("passe as cores em pares: TEXTO FUNDO [TEXTO FUNDO ...]")
    for i in range(0, len(a.cores), 2):
        t, f = cor_rgb(a.cores[i]), cor_rgb(a.cores[i + 1])
        l1, l2 = sorted((luminancia(t), luminancia(f)), reverse=True)
        r = (l1 + 0.05) / (l2 + 0.05)
        sim = lambda ok: "sim" if ok else "NÃO"  # noqa: E731
        print(f"{hex_de(t)} sobre {hex_de(f)}: {r:.2f}:1  | texto normal AA (4,5) {sim(r >= 4.5)} · "
              f"texto grande/ícone AA (3) {sim(r >= 3)} · AAA (7) {sim(r >= 7)}")


# ---------- paleta ----------

def cmd_paleta(a: argparse.Namespace) -> None:
    pil()
    from PIL import Image, ImageDraw
    p = Path(a.imagem)
    if not p.exists():
        falhar(f"arquivo não existe: {p}")
    im = Image.open(p).convert("RGBA")
    im.thumbnail((300, 300), Image.NEAREST)  # NEAREST: mantém as cores exatas, sem misturar bordas
    pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    opacos = [px[:3] for px in pixels if px[3] > 200]
    if not opacos:
        falhar("a imagem é toda transparente")
    contagem: dict[tuple, int] = {}
    for px in opacos:
        contagem[px] = contagem.get(px, 0) + 1
    # agrupa tons quase iguais (antialias, ruído) na cor mais frequente do grupo, sem fazer média
    grupos: list[list] = []
    for c, n in sorted(contagem.items(), key=lambda kv: -kv[1]):
        for g in grupos:
            if sum((x - y) ** 2 for x, y in zip(c, g[0])) <= 40 ** 2:
                g[1] += n
                break
        else:
            grupos.append([c, n])
    total = len(opacos)
    grupos.sort(key=lambda g: -g[1])
    cores = [(g[0], g[1] / total) for g in grupos[:a.cores]]
    for c, frac in cores:
        print(f"{hex_de(c)}  {frac:6.1%}")
    if a.o:
        amostra = Image.new("RGB", (120 * len(cores), 160), (255, 255, 255))
        d = ImageDraw.Draw(amostra)
        f = fonte(16)
        for i, (c, _) in enumerate(cores):
            d.rectangle([i * 120, 0, i * 120 + 119, 119], fill=c)
            d.text((i * 120 + 10, 130), hex_de(c), fill=(39, 39, 42), font=f)
        amostra.save(a.o)
        print(Path(a.o).resolve())


# ---------- exportar ----------

def cmd_exportar(a: argparse.Namespace) -> None:
    pil()
    from PIL import Image
    p = Path(a.imagem)
    if not p.exists():
        falhar(f"arquivo não existe: {p}")
    orig = Image.open(p)
    pasta = Path(a.pasta) if a.pasta else p.parent
    pasta.mkdir(parents=True, exist_ok=True)
    larguras = [int(x) for x in a.larguras.split(",")] if a.larguras else [orig.width]
    for lw in larguras:
        if lw > orig.width:
            print(f"AVISO: {lw} px é maior que o original ({orig.width}); a imagem vai perder nitidez.")
        im = orig.resize((lw, max(1, round(orig.height * lw / orig.width))), Image.LANCZOS)
        for fmt in a.formatos.split(","):
            fmt = fmt.strip().lower()
            destino = pasta / f"{p.stem}_{lw}.{fmt}"
            if fmt in ("jpg", "jpeg"):
                base = Image.new("RGB", im.size, cor_rgb(a.fundo))
                base.paste(im, mask=im.convert("RGBA").split()[3])
                base.save(destino, "JPEG", quality=90, optimize=True, progressive=True)
            elif fmt == "webp":
                im.save(destino, "WEBP", quality=90, method=6)
            elif fmt == "png":
                im.save(destino, "PNG", optimize=True)
            else:
                falhar(f"formato não suportado: {fmt} (use png, webp ou jpg)")
            print(f"{destino.resolve()}  {im.width}x{im.height}  {destino.stat().st_size / 1024:.0f} KB")


# ---------- main ----------

def main() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(description="Apoio ao design visual: render, folha, revisar, contraste, "
                                             "paleta, exportar.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="HTML ou SVG para PNG (Edge/Chrome headless)")
    r.add_argument("entrada")
    r.add_argument("--tamanho", help="LARGURAxALTURA em px (obrigatório para HTML)")
    r.add_argument("--escala", type=float, default=1, help="densidade: 2 gera o dobro de pixels (retina)")
    r.add_argument("--transparente", action="store_true", help="fundo transparente (o body também deve ser)")
    r.add_argument("--espera", type=int, default=2000, help="ms de tempo virtual para fontes e imagens carregarem")
    r.add_argument("-o", help="PNG de saída (padrão: mesmo nome da entrada)")
    r.set_defaults(f=cmd_render)

    fo = sub.add_parser("folha", help="junta várias peças numa folha rotulada (direções lado a lado)")
    fo.add_argument("imagens", nargs="+")
    fo.add_argument("--rotulos", help='rótulos separados por vírgula, ex.: "A tipográfica,B geométrica"')
    fo.add_argument("--largura", type=int, default=480, help="largura de cada peça na folha")
    fo.add_argument("--colunas", type=int)
    fo.add_argument("-o", required=True)
    fo.set_defaults(f=cmd_folha)

    rv = sub.add_parser("revisar", help="versões reduzida, desfocada, cinza e miniatura para autocrítica")
    rv.add_argument("imagem")
    rv.add_argument("-o")
    rv.set_defaults(f=cmd_revisar)

    c = sub.add_parser("contraste", help="razão de contraste WCAG de pares TEXTO FUNDO")
    c.add_argument("cores", nargs="+")
    c.set_defaults(f=cmd_contraste)

    pa = sub.add_parser("paleta", help="cores dominantes de uma imagem de referência")
    pa.add_argument("imagem")
    pa.add_argument("--cores", type=int, default=6)
    pa.add_argument("-o", help="PNG com as amostras")
    pa.set_defaults(f=cmd_paleta)

    ex = sub.add_parser("exportar", help="redimensiona e salva em png, webp e jpg")
    ex.add_argument("imagem")
    ex.add_argument("--larguras", help="ex.: 1080,540")
    ex.add_argument("--formatos", default="png", help="png,webp,jpg")
    ex.add_argument("--fundo", default="#ffffff", help="cor de fundo para jpg quando houver transparência")
    ex.add_argument("--pasta")
    ex.set_defaults(f=cmd_exportar)

    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
