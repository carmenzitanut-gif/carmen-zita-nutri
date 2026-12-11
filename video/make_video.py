#!/usr/bin/env python3
"""Gera video vertical (720x1280, 20 fps, H.264, sem audio) so com telas de texto."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

W, H, FPS = 720, 1280, 20
BG, ORANGE, WHITE = (10, 42, 32), (240, 138, 28), (255, 255, 255)   # verde #0A2A20 (amostrado do design da marca)
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
MAXW = 640            # largura util (margem de 40 px)
SLIDE, STAGGER = 0.8, 0.12   # duracao da entrada e atraso entre linhas (s)
CAPS = {"hero": 230, "main": 84, "small": 42}
COLOR = {"hero": ORANGE, "main": ORANGE, "small": WHITE}
GAP = {"hero": 18, "main": 26, "small": 26}

# (duracao, estatica?, [(estilo, texto), ...], foto opcional)  -- textos exatos do roteiro
M, S, Hh = "main", "small", "hero"
HERE = os.path.dirname(os.path.abspath(__file__))
# Fotos que "saem" da lateral esquerda, coladas na borda e no rodape (sem margem).
# col = coluna do texto (x0, x1) no lado oposto; zone = faixa vertical do texto; logo = (centro x, topo y)
PHOTO_COVER = dict(file="assets/foto_capa.png",  width=413, x=0, bright=1.00, col=(415, 705), zone=(250, 1010),
                   caps={"main": 52, "small": 38}, logo=(557, 1081))
PHOTO_END   = dict(file="assets/foto_final.png", width=720, x=0, bright=0.95, col=(400, 705), zone=(290, 800),
                   caps={"main": 50, "small": 36}, logo=(557, 1081))
SCREENS = [
 (5, True,  [(M,"8 em cada 10 posts"),(M,"de nutrição dos maiores"),(M,"influenciadores"),(M,"são desinformação")], PHOTO_COVER),
 (4, False, [(S,"Estudo da"),(M,"Universidade de Camberra"),(M,"JMIR Formative Research"),(S,"novembro de 2026")]),
 (4, False, [(M,"100 grandes influenciadores"),(M,"Instagram e TikTok"),(M,"1.000 postagens analisadas")]),
 (5, False, [(Hh,"78,5%"),(M,"das postagens"),(M,"eram desinformação"),(S,"Só 16,8% de alta qualidade")]),
 (5, False, [(Hh,"Só 24%"),(M,"dos influenciadores"),(M,"tinham formação"),(M,"verificável em nutrição")]),
 (4, False, [(Hh,"Só 11"),(M,"eram nutricionistas"),(M,"com credencial verificada")]),
 (3, False, [(M,"A desinformação"),(M,"segue 5 padrões")]),
 (4, False, [(M,"1. Medo"),(S,'"tóxico" · "veneno"'),(S,'"você foi enganado"')]),
 (4, False, [(M,"2. Saúde como moral"),(S,'o "natural" é bom'),(S,"o processado é fracasso")]),
 (4, False, [(M,"3. Tudo ou nada"),(S,'"nunca coma isso"'),(S,"só uma dieta é certa")]),
 (4, False, [(M,"4. Informação incompleta"),(S,"meia verdade"),(S,"sem contexto, sem dose")]),
 (5, False, [(M,"5. Venda de produto"),(M,"76% promoviam suplementos"),(S,"a maioria sem aviso de publicidade")]),
 (5, False, [(M,"Alcance"),(M,"não é"),(M,"credibilidade")]),
 (6, False, [(S,"Antes de seguir uma dica:"),(M,"quem fala?"),(M,"tem CRN?"),(M,"está vendendo algo?")], PHOTO_END),
]

LOGO_SCALE = 1.2   # logo extraida do design (150x66 px); ampliacao pequena para nao perder nitidez
_logo = Image.open(os.path.join(HERE, "logo_nutrir_competencias.png")).convert("RGBA")
LOGO = _logo.resize((round(_logo.width * LOGO_SCALE), round(_logo.height * LOGO_SCALE)), Image.LANCZOS)
LOGO_POS = ((W - LOGO.width) // 2, H - 120 - LOGO.height)

def font(sz): return ImageFont.truetype(FONT, sz)

def fit(texts, cap):
    """Maior tamanho (<= cap) em que todos os textos cabem em MAXW."""
    sz = cap
    while sz > 16 and max(font(sz).getlength(t) for t in texts) > MAXW:
        sz -= 2
    return sz

def render_line(t, f, color):
    l, tp, r, b = f.getbbox(t)
    img = Image.new("RGBA", (int(r - l) + 4, int(b - tp) + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2 - l, 2 - tp), t, font=f, fill=color)
    return img

def wrap(text, f, maxw):
    """Quebra o texto em linhas que cabem em maxw (so entre palavras)."""
    out, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if cur and f.getlength(trial) > maxw: out.append(cur); cur = w
        else: cur = trial
    return out + [cur]

def build_screen(lines, photo=None):
    """Pre-renderiza as linhas. Retorna [(imagem, x_final ou None, y)]; None = centralizado."""
    if photo:   # coluna lateral, alinhada a esquerda, com quebra de linha
        x0, x1 = photo["col"]; maxw = x1 - x0
        sizes = {}
        for st in (M, S):
            ts = [t for s_, t in lines if s_ == st]
            if not ts: continue
            sz = photo["caps"][st]
            while sz > 16 and max(font(sz).getlength(w) for t in ts for w in t.split()) > maxw: sz -= 2
            sizes[st] = sz
        rows = []   # (img, gap_depois)
        for st, t in lines:
            f = font(sizes[st]); parts = wrap(t, f, maxw)
            for j, part in enumerate(parts):
                rows.append((render_line(part, f, COLOR[st]), 6 if j < len(parts) - 1 else round(GAP[st] * 0.9)))
        total = sum(i.height for i, _ in rows) + sum(g for _, g in rows[:-1])
        y = (photo["zone"][0] + photo["zone"][1] - total) // 2
        out = []
        for img, g in rows:
            out.append((img, x0, y)); y += img.height + g
        return out
    sizes = {}
    for st in (Hh, M, S):
        ts = [t for s_, t in lines if s_ == st]
        if ts: sizes[st] = fit(ts, CAPS[st])
    items = [(render_line(t, font(sizes[st]), COLOR[st]), GAP[st]) for st, t in lines]
    total = sum(i.height for i, _ in items) + sum(g for _, g in items[:-1])
    y = (H - total) // 2
    out = []
    for img, g in items:
        out.append((img, None, y)); y += img.height + g
    return out

def build_base(photo):
    """Fundo verde; com foto: a pessoa recortada, colada na lateral esquerda e no rodape."""
    base = Image.new("RGB", (W, H), BG)
    if not photo:
        return base
    ph = Image.open(os.path.join(HERE, photo["file"])).convert("RGBA")
    ph = ph.resize((photo["width"], round(ph.height * photo["width"] / ph.width)), Image.LANCZOS)
    rgb = ImageEnhance.Brightness(ph.convert("RGB")).enhance(photo["bright"])
    ph = Image.merge("RGBA", (*rgb.split(), ph.getchannel("A")))
    base.paste(ph, (photo["x"], H - ph.height), ph)
    return base

def ease(t):  # desaceleracao suave (ease-out cubico)
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def frame(base, items, t, static, logo_pos):
    im = base.copy()
    for i, (img, xf, y) in enumerate(items):
        if xf is None:
            xf = (W - img.width) // 2
            start = -img.width if i % 2 == 0 else W    # alterna esquerda/direita
        else:
            start = W                                   # coluna lateral: entra pela direita
        if static: x = xf
        else:
            p = ease((t - i * STAGGER) / SLIDE)
            x = round(start + (xf - start) * p)
        im.paste(img, (x, y), img)
    im.paste(LOGO, logo_pos, LOGO)   # logomarca fixa, desde o quadro 0
    return im

def main(out):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for dur, static, lines, *opt in SCREENS:
        photo = opt[0] if opt else None
        base = build_base(photo)
        items = build_screen(lines, photo)
        lp = (round(photo["logo"][0] - LOGO.width / 2), photo["logo"][1]) if photo else LOGO_POS
        for n in range(dur * FPS):
            p.stdin.write(frame(base, items, n / FPS, static, lp).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg falhou")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "video_apoio.mp4")
