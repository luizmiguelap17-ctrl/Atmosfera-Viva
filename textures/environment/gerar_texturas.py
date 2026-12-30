#!/usr/bin/env python3
"""
Gerador de texturas atmosféricas leves para o Resource Pack 'Atmosfera Viva'.
Requer apenas Pillow (pip install pillow).

Arquivos gerados:
- textures/environment/overworld_cubemap/cubemap_0..5.png (256x256 RGBA, gradiente leve)
- textures/environment/sun.png (128x128 RGB, fundo preto para additive blending)
- textures/environment/moon_phases.png (256x128 RGB, grid 4x2 com as 8 fases da lua)
- textures/colormap/grass.png e foliage.png (256x256 RGB, verdes Vanilla+ vibrantes)
- pack_icon.png (128x128 RGB, ícone do pacote no menu do Minecraft)
"""

from pathlib import Path
import math
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
PACK_ROOT = BASE_DIR.parent.parent
CUBEMAP_DIR = BASE_DIR / "overworld_cubemap"
COLORMAP_DIR = PACK_ROOT / "textures" / "colormap"

# Ajustes fáceis (0.0 a 1.0)
CUBEMAP_SIZE = 256       # 256 mantém o uso de RAM no celular abaixo de ~2 MB
SKY_HAZE_ALPHA = 72      # Intensidade do véu azul-celeste no horizonte (0..255)
SUN_GLOW_STRENGTH = 0.88 # Intensidade do halo dourado do sol (0.0..1.0)
MOON_GLOW_STRENGTH = 0.65


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(lerp(c1[0], c2[0], t))),
        int(round(lerp(c1[1], c2[1], t))),
        int(round(lerp(c1[2], c2[2], t))),
    )


def clamp_byte(v: float) -> int:
    return max(0, min(255, int(round(v))))


def gerar_cubemap() -> None:
    """Gera as 6 faces do overworld_cubemap sem costuras visíveis."""
    CUBEMAP_DIR.mkdir(parents=True, exist_ok=True)
    size = CUBEMAP_SIZE

    horizon_color = (182, 224, 255)  # Azul-celeste suave no horizonte
    mid_sky_color = (118, 186, 248)  # Azul claro no meio do céu
    zenith_color = (78, 148, 228)    # Azul mais limpo no topo

    # Faces laterais (0 a 3): uniformes na horizontal = zero costuras
    side = Image.new("RGBA", (size, size))
    side_px = side.load()
    for y in range(size):
        # y=0 é topo (zênite), y=size-1 é base (abaixo do horizonte)
        v = y / (size - 1)
        if v < 0.55:
            t = v / 0.55
            rgb = lerp_rgb(zenith_color, mid_sky_color, t)
            alpha = int(round(lerp(8, SKY_HAZE_ALPHA * 0.55, t ** 1.4)))
        elif v < 0.80:
            t = (v - 0.55) / 0.25
            rgb = lerp_rgb(mid_sky_color, horizon_color, t)
            alpha = int(round(lerp(SKY_HAZE_ALPHA * 0.55, SKY_HAZE_ALPHA, t)))
        else:
            t = (v - 0.80) / 0.20
            rgb = horizon_color
            alpha = int(round(lerp(SKY_HAZE_ALPHA, SKY_HAZE_ALPHA * 0.70, t)))

        for x in range(size):
            side_px[x, y] = (rgb[0], rgb[1], rgb[2], alpha)

    for idx in range(4):
        side.save(CUBEMAP_DIR / f"cubemap_{idx}.png", optimize=True)

    # Face superior (4 = zênite): muito translúcida para manter estrelas e ciclo dia/noite
    top = Image.new("RGBA", (size, size), (zenith_color[0], zenith_color[1], zenith_color[2], 8))
    top.save(CUBEMAP_DIR / "cubemap_4.png", optimize=True)

    # Face inferior (5 = nadir): combina com a borda inferior das faces laterais
    bottom_alpha = int(round(SKY_HAZE_ALPHA * 0.70))
    bottom = Image.new("RGBA", (size, size), (horizon_color[0], horizon_color[1], horizon_color[2], bottom_alpha))
    bottom.save(CUBEMAP_DIR / "cubemap_5.png", optimize=True)


def gerar_sol() -> None:
    """Gera sun.png (128x128 RGB) sobre fundo preto puro para blending aditivo."""
    size = 128
    img = Image.new("RGB", (size, size), (0, 0, 0))
    px = img.load()
    half = (size - 1) / 2.0

    # Cores do halo dourado suave e núcleo Vanilla+
    outer_glow = (255, 148, 52)
    inner_glow = (255, 222, 128)
    core_color = (255, 252, 232)

    for y in range(size):
        for x in range(size):
            dx = (x - half) / half
            dy = (y - half) / half
            dist = math.sqrt(dx * dx + dy * dy)
            # Distância de Chebyshev (suavemente quadrada) para estética Vanilla+
            box_dist = max(abs(dx), abs(dy))

            r = g = b = 0.0

            # Halo radial largo e suave (zero borda quadrada dura)
            if dist < 1.0:
                halo = ((1.0 - dist) ** 2.5) * 0.62 * SUN_GLOW_STRENGTH
                col = lerp_rgb(inner_glow, outer_glow, min(1.0, dist * 1.12))
                r += col[0] * halo
                g += col[1] * halo
                b += col[2] * halo

            # Brilho intermediário quente ao redor do disco solar
            if dist < 0.56:
                bloom = ((1.0 - dist / 0.56) ** 1.9) * 0.78 * SUN_GLOW_STRENGTH
                r += inner_glow[0] * bloom
                g += inner_glow[1] * bloom
                b += inner_glow[2] * bloom

            # Núcleo quadrado Vanilla+ limpo (gradiente radial evita X nas diagonais)
            core_half = 0.23
            if box_dist <= core_half:
                edge_soft = 1.0
                if box_dist > core_half - 0.025:
                    edge_soft = (core_half - box_dist) / 0.025
                rad_t = min(1.0, dist / (core_half * 1.25))
                core_col = lerp_rgb(core_color, inner_glow, (rad_t ** 2.0) * 0.22)
                r = lerp(r, core_col[0], edge_soft)
                g = lerp(g, core_col[1], edge_soft)
                b = lerp(b, core_col[2], edge_soft)

            px[x, y] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "sun.png", optimize=True)


def gerar_fases_lua() -> None:
    """
    Gera moon_phases.png (256x128 RGB) em grade 4x2 (células 64x64)
    sobre fundo preto puro para blending aditivo no Minecraft Bedrock.
    Ordem das fases no Minecraft:
      Linha 0: [Cheia, Minguante Gibosa, Quarto Minguante, Minguante Crescente]
      Linha 1: [Nova, Crescente, Quarto Crescente, Crescente Gibosa]
    """
    cell = 64
    cols, rows = 4, 2
    img = Image.new("RGB", (cell * cols, cell * rows), (0, 0, 0))
    px = img.load()

    glow_color = (158, 198, 255)
    moon_light = (234, 242, 255)
    crater_tint = (196, 210, 232)

    # Pequeno mapa de crateras determinístico (estilo Vanilla+ em blocos sutis)
    def crater_factor(u: float, v: float) -> float:
        spots = [
            (-0.35, -0.25, 0.24, 0.14),
            (0.28, -0.35, 0.18, 0.10),
            (0.18, 0.22, 0.28, 0.15),
            (-0.22, 0.38, 0.16, 0.09),
            (0.45, 0.02, 0.12, 0.08),
        ]
        qu = round(u * 8) / 8
        qv = round(v * 8) / 8
        shade = 0.0
        for cx, cy, rad, strength in spots:
            d = math.hypot(qu - cx, qv - cy)
            if d < rad:
                shade = max(shade, strength * (1.0 - (d / rad) * 0.6))
        return shade

    phases = [
        (1.00, "full"),    # 0: Cheia
        (0.75, "left"),    # 1: Minguante gibosa
        (0.50, "left"),    # 2: Quarto minguante
        (0.25, "left"),    # 3: Minguante fina
        (0.08, "new"),     # 4: Lua nova (leve contorno prateado)
        (0.25, "right"),   # 5: Crescente fina
        (0.50, "right"),   # 6: Quarto crescente
        (0.75, "right"),   # 7: Crescente gibosa
    ]

    half = (cell - 1) / 2.0
    core_half = 0.30

    for idx, (vis, mode) in enumerate(phases):
        ox = (idx % cols) * cell
        oy = (idx // cols) * cell

        # Desloca o centro do halo levemente para o lado iluminado
        glow_cx = 0.0
        if mode == "left":
            glow_cx = -0.18 * (1.0 - vis)
        elif mode == "right":
            glow_cx = 0.18 * (1.0 - vis)

        for ly in range(cell):
            for lx in range(cell):
                dx = (lx - half) / half
                dy = (ly - half) / half
                dist_glow = math.hypot(dx - glow_cx, dy)
                box_dist = max(abs(dx), abs(dy))

                r = g = b = 0.0

                # Halo prateado-azulado suave proporcional à fase
                if dist_glow < 0.96:
                    halo = ((1.0 - dist_glow / 0.96) ** 2.6) * 0.42 * MOON_GLOW_STRENGTH * (0.20 + 0.80 * vis)
                    r += glow_color[0] * halo
                    g += glow_color[1] * halo
                    b += glow_color[2] * halo

                # Disco quadrado Vanilla+ da lua
                if box_dist <= core_half:
                    u = dx / core_half  # [-1, 1]
                    v = dy / core_half  # [-1, 1]
                    edge_soft = 1.0
                    if box_dist > core_half - 0.04:
                        edge_soft = (core_half - box_dist) / 0.04

                    if mode == "full":
                        lit = 1.0
                    elif mode == "new":
                        lit = 0.16 if box_dist > core_half - 0.075 else 0.04
                    elif mode == "left":
                        cut = -1.0 + 2.0 * vis
                        lit = max(0.05, min(1.0, (cut - u) / 0.14 + 0.5))
                    else:
                        cut = 1.0 - 2.0 * vis
                        lit = max(0.05, min(1.0, (u - cut) / 0.14 + 0.5))

                    cr = crater_factor(u, v)
                    base_col = lerp_rgb(moon_light, crater_tint, min(1.0, cr * 4.5))
                    # Mistura sem escurecer o halo nem criar borda fantasma no lado escuro
                    lit_r = base_col[0] * lit
                    lit_g = base_col[1] * lit
                    lit_b = base_col[2] * lit
                    r = max(r, lit_r * edge_soft) if mode != "new" else lerp(r, lit_r, edge_soft)
                    g = max(g, lit_g * edge_soft) if mode != "new" else lerp(g, lit_g, edge_soft)
                    b = max(b, lit_b * edge_soft) if mode != "new" else lerp(b, lit_b, edge_soft)

                px[ox + lx, oy + ly] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "moon_phases.png", optimize=True)


def gerar_colormaps() -> None:
    """
    Gera colormaps triangulares 256x256 (grass.png e foliage.png) com greens
    ligeiramente mais vibrantes que o vanilla, sem parecer neon.
    """
    COLORMAP_DIR.mkdir(parents=True, exist_ok=True)
    size = 256

    def build_map(
        warm_wet: tuple[int, int, int],
        warm_dry: tuple[int, int, int],
        cold_wet: tuple[int, int, int],
        output_name: str,
    ) -> None:
        img = Image.new("RGB", (size, size))
        px = img.load()
        for y in range(size):
            for x in range(size):
                # No formato triangular do Minecraft:
                # x=0,y=0 -> quente e úmido (selva)
                # x=0,y=255 -> quente e seco (savana/deserto)
                # x=255,y=255 -> frio e seco (taiga/montanhas)
                temp = 1.0 - x / (size - 1)
                rain = (1.0 - y / (size - 1)) * temp
                # Interpolação baricêntrica simples entre os 3 climas
                c_dry = lerp_rgb(cold_wet, warm_dry, temp)
                c = lerp_rgb(c_dry, warm_wet, rain)
                px[x, y] = c
        img.save(COLORMAP_DIR / output_name, optimize=True)

    # Grama: esmeralda viva nas planícies, dourado natural no deserto/savana, verde fresco na taiga
    build_map(
        warm_wet=(82, 206, 62),    # Selva / floresta úmida vibrante
        warm_dry=(188, 186, 84),   # Savana / deserto aquecido
        cold_wet=(112, 186, 128),  # Taiga / montanhas frescas
        output_name="grass.png",
    )

    # Folhagens: copas ricas e limpas com excelente contraste contra o céu azul-celeste
    build_map(
        warm_wet=(56, 188, 42),    # Folhagem tropical viva
        warm_dry=(172, 174, 58),   # Folhagem seca dourada
        cold_wet=(90, 168, 108),   # Folhagem fria/alpina
        output_name="foliage.png",
    )


def gerar_pack_icon() -> None:
    """Gera pack_icon.png (128x128 RGB) para o menu do Minecraft."""
    size = 128
    img = Image.new("RGB", (size, size))
    px = img.load()

    # Céu degradê amanhecer -> azul-celeste -> topo azul sereno
    for y in range(size):
        v = y / (size - 1)
        if v < 0.42:
            col = lerp_rgb((56, 134, 224), (132, 206, 255), v / 0.42)
        elif v < 0.62:
            col = lerp_rgb((132, 206, 255), (255, 210, 142), (v - 0.42) / 0.20)
        elif v < 0.68:
            col = lerp_rgb((255, 210, 142), (255, 178, 108), (v - 0.62) / 0.06)
        else:
            # Água cristalina refletindo o céu
            t = (v - 0.68) / 0.32
            col = lerp_rgb((56, 188, 228), (18, 96, 152), t)
        for x in range(size):
            px[x, y] = col

    # Sol suave com halo dourado no horizonte
    cx, cy = 64, 70
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - cx, y - cy)
            if y < 86 and d < 38:
                glow = ((1.0 - d / 38.0) ** 2.1) * 0.65
                r, g, b = px[x, y]
                px[x, y] = (
                    clamp_byte(lerp(r, 255, glow)),
                    clamp_byte(lerp(g, 232, glow)),
                    clamp_byte(lerp(b, 168, glow)),
                )
            elif y >= 86:
                # Reflexo suave na água
                dx = abs(x - cx)
                dy = (y - 86) / 42.0
                width = 18 * (1.0 - dy * 0.5)
                if dx < width and ((y // 3) % 2 == 0):
                    rf = ((1.0 - dx / width) ** 1.6) * (1.0 - dy * 0.6) * 0.45
                    r, g, b = px[x, y]
                    px[x, y] = (
                        clamp_byte(lerp(r, 255, rf)),
                        clamp_byte(lerp(g, 224, rf)),
                        clamp_byte(lerp(b, 154, rf)),
                    )

    draw = ImageDraw.Draw(img)
    # Disco solar quadrado Vanilla+
    draw.rectangle([54, 58, 74, 78], fill=(255, 250, 222))
    # Silhuetas de montanhas com névoa suave
    draw.polygon([(0, 86), (26, 62), (50, 86)], fill=(66, 114, 146))
    draw.polygon([(74, 86), (102, 56), (128, 86)], fill=(58, 104, 138))
    draw.polygon([(0, 86), (14, 72), (34, 86)], fill=(42, 82, 108))
    draw.polygon([(92, 86), (114, 68), (128, 86)], fill=(38, 78, 104))

    # Moldura sutil escura nas bordas
    draw.rectangle([0, 0, size - 1, size - 1], outline=(24, 56, 86), width=2)
    img.save(PACK_ROOT / "pack_icon.png", optimize=True)


def main() -> None:
    gerar_cubemap()
    gerar_sol()
    gerar_fases_lua()
    gerar_colormaps()
    gerar_pack_icon()
    print("Texturas geradas com sucesso em:")
    print(f"  - {CUBEMAP_DIR} (cubemap_0.png .. cubemap_5.png)")
    print(f"  - {BASE_DIR / 'sun.png'}")
    print(f"  - {BASE_DIR / 'moon_phases.png'}")
    print(f"  - {COLORMAP_DIR / 'grass.png'} e foliage.png")
    print(f"  - {PACK_ROOT / 'pack_icon.png'}")


if __name__ == "__main__":
    main()
