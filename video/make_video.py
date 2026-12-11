#!/usr/bin/env python3
"""Gera video vertical (720x1280, 20 fps, H.264, sem audio) so com telas de texto."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 20
BG, ORANGE, WHITE = (10, 42, 32), (240, 138, 28), (255, 255, 255)   # verde #0A2A20 (amostrado do design da marca)
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
MAXW = 640            # largura util (margem de 40 px)
SLIDE, STAGGER = 0.8, 0.12   # duracao da entrada e atraso entre linhas (s)
CAPS = {"hero": 230, "main": 84, "small": 42}
COLOR = {"hero": ORANGE, "main": ORANGE, "small": WHITE}
GAP = {"hero": 18, "main": 26, "small": 26}

# (duracao, estatica?, [(estilo, texto), ...])  -- textos exatos do roteiro
M, S, Hh = "main", "small", "hero"
SCREENS = [
 (5, True,  [(M,"8 em cada 10 posts"),(M,"de nutrição dos maiores"),(M,"influenciadores"),(M,"são desinformação")]),
 (4, False, [(S,"Estudo da"),(M,"Universidade de Camberra"),(M,"JMIR Formative Research"),(S,"novembro de 2026")]),
 (4, False, [(M,"100 grandes influenciadores"),(M,"Instagram e TikTok"),(M,"1.000 postagens analisadas")]),
 (5, False, [(Hh,"78,5%"),(M,"das postagens"),(M,"eram desinformação"),(S,"Só 16,8% de alta qualidade")]),
 (5, False, [(Hh,"Só 24%"),(M,"tinham formação"),(M,"verificável em nutrição")]),
 (4, False, [(Hh,"Só 9"),(M,"eram nutricionistas"),(M,"com credencial verificada")]),
 (3, False, [(M,"A desinformação"),(M,"segue 5 padrões")]),
 (4, False, [(M,"1. Medo"),(S,'"tóxico" · "veneno"'),(S,'"você foi enganado"')]),
 (4, False, [(M,"2. Saúde como moral"),(S,'o "natural" é bom'),(S,"o processado é fracasso")]),
 (4, False, [(M,"3. Tudo ou nada"),(S,'"nunca coma isso"'),(S,"só uma dieta é certa")]),
 (4, False, [(M,"4. Informação incompleta"),(S,"meia verdade"),(S,"sem contexto, sem dose")]),
 (5, False, [(M,"5. Venda de produto"),(M,"76% vendiam suplementos"),(S,"sem dizer que era publicidade")]),
 (5, False, [(M,"Alcance"),(M,"não é"),(M,"credibilidade")]),
 (6, False, [(S,"Antes de seguir uma dica:"),(M,"quem fala?"),(M,"tem CRN?"),(M,"está vendendo algo?"),(S,"Carmen Zita · Nutricionista")]),
]

LOGO_SCALE = 1.2   # logo extraida do design (150x66 px); ampliacao pequena para nao perder nitidez
_logo = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_nutrir_competencias.png")).convert("RGBA")
LOGO = _logo.resize((round(_logo.width * LOGO_SCALE), round(_logo.height * LOGO_SCALE)), Image.LANCZOS)
LOGO_POS = ((W - LOGO.width) // 2, H - 150 - LOGO.height)

def font(sz): return ImageFont.truetype(FONT, sz)

def fit(texts, cap):
    """Maior tamanho (<= cap) em que todos os textos cabem em MAXW."""
    sz = cap
    while sz > 16 and max(font(sz).getlength(t) for t in texts) > MAXW:
        sz -= 2
    return sz

def build_screen(lines):
    """Pre-renderiza cada linha (RGBA) e calcula a posicao y do bloco centralizado."""
    sizes = {}
    for st in (Hh, M, S):
        ts = [t for s, t in lines if s == st]
        if ts: sizes[st] = fit(ts, CAPS[st])
    items, total = [], 0
    for st, t in lines:
        f = font(sizes[st])
        l, tp, r, b = f.getbbox(t)
        w, h = int(r - l) + 4, int(b - tp) + 4
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((2 - l, 2 - tp), t, font=f, fill=COLOR[st])
        items.append((img, GAP[st]))
        total += h
    total += sum(g for _, g in items[:-1])
    y = (H - total) // 2
    out = []
    for img, g in items:
        out.append((img, y)); y += img.height + g
    return out

def ease(t):  # desaceleracao suave (ease-out cubico)
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def frame(items, t, static):
    im = Image.new("RGB", (W, H), BG)
    for i, (img, y) in enumerate(items):
        xf = (W - img.width) // 2
        if static: x = xf
        else:
            p = ease((t - i * STAGGER) / SLIDE)
            start = -img.width if i % 2 == 0 else W    # alterna esquerda/direita
            x = round(start + (xf - start) * p)
        im.paste(img, (x, y), img)
    im.paste(LOGO, LOGO_POS, LOGO)   # logomarca fixa no rodape, desde o quadro 0
    return im

def main(out):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for dur, static, lines in SCREENS:
        items = build_screen(lines)
        for n in range(dur * FPS):
            p.stdin.write(frame(items, n / FPS, static).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg falhou")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "video_apoio.mp4")
