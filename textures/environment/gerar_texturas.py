#!/usr/bin/env python3
"""
Gerador de texturas atmosféricas leves para o Resource Pack 'Atmosfera Viva' (v1.1.0).
Requer apenas Pillow (pip install pillow).

Arquivos gerados:
- textures/environment/overworld_cubemap/cubemap_0..5.png (256x256 RGBA, gradiente leve)
- textures/environment/sun.png (512x512 RGB, raios suaves e halo amplo sobre fundo preto)
- textures/environment/moon_phases.png (256x128 RGB, grid 4x2 com as 8 fases da lua)
- textures/colormap/grass.png e foliage.png (256x256 RGB, verdes Vanilla+ mais vibrantes)
- textures/blocks/water_still_grey.png (16x512 RGBA, 32 quadros com brilho/reflexo suave)
- textures/blocks/water_flow_grey.png (32x1024 RGBA, 32 quadros fluidos com reflexos)
- pack_icon.png (128x128 RGB, ícone do pacote no menu do Minecraft)
"""

from pathlib import Path
import math
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
PACK_ROOT = BASE_DIR.parent.parent
CUBEMAP_DIR = BASE_DIR / "overworld_cubemap"
COLORMAP_DIR = PACK_ROOT / "textures" / "colormap"
BLOCKS_DIR = PACK_ROOT / "textures" / "blocks"

# Ajustes fáceis (0.0 a 1.0)
CUBEMAP_SIZE = 256         # 256 mantém o uso de RAM no celular mínimo
SKY_HAZE_ALPHA = 84        # Intensidade do véu azul-celeste no horizonte (0..255)
SUN_SIZE = 512             # 512 deixa raios e bloom ultra suaves (1 único quad, 0 impacto em FPS)
SUN_GLOW_STRENGTH = 1.0    # Intensidade do halo dourado e bloom (0.0..1.0)
SUN_RAYS_STRENGTH = 0.58   # Intensidade dos raios de luz que alcançam o jogador (0.0..1.0)
MOON_GLOW_STRENGTH = 0.72
WATER_SHIMMER_STRENGTH = 0.85  # Intensidade dos reflexos/brilhos cintilantes na água (0.0..1.0)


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


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def gerar_cubemap() -> None:
    """Gera as 6 faces do overworld_cubemap sem costuras e com azul mais vivo."""
    CUBEMAP_DIR.mkdir(parents=True, exist_ok=True)
    size = CUBEMAP_SIZE

    horizon_color = (176, 224, 255)  # Azul-celeste luminoso no horizonte
    mid_sky_color = (96, 178, 252)   # Azul vivo no meio do céu
    zenith_color = (56, 134, 228)    # Azul limpo no topo

    side = Image.new("RGBA", (size, size))
    side_px = side.load()
    for y in range(size):
        v = y / (size - 1)
        if v < 0.55:
            t = v / 0.55
            rgb = lerp_rgb(zenith_color, mid_sky_color, t)
            alpha = int(round(lerp(18, SKY_HAZE_ALPHA * 0.60, t ** 1.35)))
        elif v < 0.80:
            t = (v - 0.55) / 0.25
            rgb = lerp_rgb(mid_sky_color, horizon_color, t)
            alpha = int(round(lerp(SKY_HAZE_ALPHA * 0.60, SKY_HAZE_ALPHA, t)))
        else:
            t = (v - 0.80) / 0.20
            rgb = horizon_color
            alpha = int(round(lerp(SKY_HAZE_ALPHA, SKY_HAZE_ALPHA * 0.68, t)))

        for x in range(size):
            side_px[x, y] = (rgb[0], rgb[1], rgb[2], alpha)

    for idx in range(4):
        side.save(CUBEMAP_DIR / f"cubemap_{idx}.png", optimize=True)

    # Zênite levemente translúcido para manter estrelas e transição dia/noite
    top = Image.new("RGBA", (size, size), (zenith_color[0], zenith_color[1], zenith_color[2], 18))
    top.save(CUBEMAP_DIR / "cubemap_4.png", optimize=True)

    bottom_alpha = int(round(SKY_HAZE_ALPHA * 0.68))
    bottom = Image.new("RGBA", (size, size), (horizon_color[0], horizon_color[1], horizon_color[2], bottom_alpha))
    bottom.save(CUBEMAP_DIR / "cubemap_5.png", optimize=True)


def gerar_sol() -> None:
    """
    Gera sun.png (512x512 RGB) sobre fundo preto puro (additive blending).
    Inclui:
    - Núcleo solar Vanilla+ luminoso (sem corte quadrado duro)
    - Bloom quente multicamada que se espalha amplamente
    - Raios crepusculares suaves irradiando em direção ao jogador
    - Leve reflexo horizontal dourado para destacar amanhecer e pôr do sol
    """
    size = SUN_SIZE
    img = Image.new("RGB", (size, size), (0, 0, 0))
    px = img.load()
    half = (size - 1) / 2.0

    amber_outer = (255, 134, 42)
    gold_mid = (255, 206, 108)
    cream_inner = (255, 240, 192)
    core_color = (255, 253, 240)
    ray_tint = (255, 214, 132)

    core_half = 0.145  # Disco levemente mais refinado para deixar o halo/raios respirarem

    for y in range(size):
        dy = (y - half) / half
        ay = abs(dy)
        for x in range(size):
            dx = (x - half) / half
            ax = abs(dx)
            dist = math.hypot(dx, dy)

            if dist >= 1.0:
                continue

            # Fade suave antes da borda da textura para NUNCA mostrar contorno quadrado no céu
            edge_mask = 1.0 - smoothstep(0.76, 0.99, dist)
            box_dist = max(ax, ay)

            r = g = b = 0.0

            # 1) Véu atmosférico amplo (dourado -> âmbar)
            wide_scatter = ((1.0 - dist) ** 2.15) * 0.48 * SUN_GLOW_STRENGTH * edge_mask
            sc_col = lerp_rgb(gold_mid, amber_outer, min(1.0, dist * 1.15))
            r += sc_col[0] * wide_scatter
            g += sc_col[1] * wide_scatter
            b += sc_col[2] * wide_scatter

            # 2) Corona intermediária intensa (sensação de luz forte chegando até você)
            if dist < 0.62:
                corona = ((1.0 - dist / 0.62) ** 2.2) * 0.85 * SUN_GLOW_STRENGTH
                co_col = lerp_rgb(cream_inner, gold_mid, min(1.0, dist / 0.55))
                r += co_col[0] * corona
                g += co_col[1] * corona
                b += co_col[2] * corona

            # 3) Raios crepusculares suaves (combinando 4 principais + 4 secundários + assimetria sutil)
            if dist > 0.08:
                angle = math.atan2(dy, dx)
                rays_major = max(0.0, math.cos(angle * 4.0 + 0.35)) ** 9.0
                rays_minor = max(0.0, math.cos(angle * 8.0 - 0.50)) ** 12.0
                rays_diag = max(0.0, math.cos(angle * 6.0 + 1.10)) ** 10.0
                ray_pattern = rays_major * 0.68 + rays_minor * 0.34 + rays_diag * 0.24
                ray_falloff = ((1.0 - dist) ** 1.75) * smoothstep(0.09, 0.24, dist) * edge_mask
                ray_energy = ray_pattern * ray_falloff * 0.62 * SUN_RAYS_STRENGTH
                r += ray_tint[0] * ray_energy
                g += ray_tint[1] * ray_energy
                b += ray_tint[2] * ray_energy

            # 4) Faixa horizontal sutil (brilho anamórfico dourado no horizonte)
            if ay < 0.24:
                horiz_v = (1.0 - ay / 0.24) ** 2.8
                horiz_h = ((1.0 - ax) ** 1.8) * (1.0 - smoothstep(0.75, 0.99, ax))
                flare = horiz_v * horiz_h * 0.34 * SUN_RAYS_STRENGTH
                r += cream_inner[0] * flare
                g += cream_inner[1] * flare
                b += cream_inner[2] * flare

            # 5) Núcleo quadrado Vanilla+ macio (transição limpa para o halo)
            if box_dist <= core_half + 0.03:
                soft_core = 1.0 - smoothstep(core_half - 0.025, core_half + 0.03, box_dist)
                rad_t = min(1.0, dist / (core_half * 1.4))
                c_col = lerp_rgb(core_color, cream_inner, (rad_t ** 1.8) * 0.24)
                r = max(r, lerp(r, c_col[0], soft_core))
                g = max(g, lerp(g, c_col[1], soft_core))
                b = max(b, lerp(b, c_col[2], soft_core))

            px[x, y] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "sun.png", optimize=True)


def gerar_fases_lua() -> None:
    """
    Gera moon_phases.png (256x128 RGB) em grade 4x2 (células 64x64)
    sobre fundo preto puro para blending aditivo no Minecraft Bedrock.
    """
    cell = 64
    cols, rows = 4, 2
    img = Image.new("RGB", (cell * cols, cell * rows), (0, 0, 0))
    px = img.load()

    glow_color = (158, 202, 255)
    moon_light = (236, 244, 255)
    crater_tint = (194, 210, 234)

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
        (1.00, "full"),
        (0.75, "left"),
        (0.50, "left"),
        (0.25, "left"),
        (0.08, "new"),
        (0.25, "right"),
        (0.50, "right"),
        (0.75, "right"),
    ]

    half = (cell - 1) / 2.0
    core_half = 0.30

    for idx, (vis, mode) in enumerate(phases):
        ox = (idx % cols) * cell
        oy = (idx // cols) * cell
        glow_cx = -0.18 * (1.0 - vis) if mode == "left" else (0.18 * (1.0 - vis) if mode == "right" else 0.0)

        for ly in range(cell):
            for lx in range(cell):
                dx = (lx - half) / half
                dy = (ly - half) / half
                dist_glow = math.hypot(dx - glow_cx, dy)
                box_dist = max(abs(dx), abs(dy))

                r = g = b = 0.0
                if dist_glow < 0.96:
                    halo = ((1.0 - dist_glow / 0.96) ** 2.4) * 0.44 * MOON_GLOW_STRENGTH * (0.20 + 0.80 * vis)
                    r += glow_color[0] * halo
                    g += glow_color[1] * halo
                    b += glow_color[2] * halo

                if box_dist <= core_half:
                    u = dx / core_half
                    v = dy / core_half
                    edge_soft = (core_half - box_dist) / 0.04 if box_dist > core_half - 0.04 else 1.0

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
                    lit_r = base_col[0] * lit
                    lit_g = base_col[1] * lit
                    lit_b = base_col[2] * lit
                    r = max(r, lit_r * edge_soft) if mode != "new" else lerp(r, lit_r, edge_soft)
                    g = max(g, lit_g * edge_soft) if mode != "new" else lerp(g, lit_g, edge_soft)
                    b = max(b, lit_b * edge_soft) if mode != "new" else lerp(b, lit_b, edge_soft)

                px[ox + lx, oy + ly] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "moon_phases.png", optimize=True)


def gerar_agua_reflexiva() -> None:
    """
    Gera texturas animadas de água em tons de cinza (o Minecraft Bedrock multiplica
    pela cor de cada bioma em biomes_client.json), com ondas suaves e cintilações
    prateadas que simulam o reflexo do céu e do sol na superfície.

    - water_still_grey.png: 16x512 RGBA (32 quadros de 16x16)
    - water_flow_grey.png:  32x1024 RGBA (32 quadros de 32x32)
    """
    BLOCKS_DIR.mkdir(parents=True, exist_ok=True)
    frames = 32
    tau = math.pi * 2.0

    # --- water_still_grey.png (16x512) ---
    w_still = 16
    still_img = Image.new("RGBA", (w_still, w_still * frames))
    spx = still_img.load()

    for f in range(frames):
        phase = (f / frames) * tau
        oy = f * w_still
        for y in range(w_still):
            v = (y / w_still) * tau
            for x in range(w_still):
                u = (x / w_still) * tau

                # Ondas suaves entrelaçadas (100% tileable e sem costura no loop)
                wave1 = math.sin(u * 1.0 + v * 1.0 + phase)
                wave2 = math.sin(u * 2.0 - v * 1.0 - phase)
                wave3 = math.cos(u * 1.0 - v * 2.0 + phase * 2.0)
                ripple = (wave1 * 0.45 + wave2 * 0.35 + wave3 * 0.20)  # [-1, 1]

                # Cáustica / reflexo brilhante do céu nas cristas das ondas
                crest = max(0.0, ripple - 0.18) / 0.82
                glint = (crest ** 2.1) * 58.0 * WATER_SHIMMER_STRENGTH

                # Micro-brilho especular (simula o sol cintilando nos pixels 16x16)
                sparkle = max(0.0, math.sin(u * 2.0 + v * 2.0 + phase * 2.0) * math.cos(u - v - phase))
                sparkle_boost = (sparkle ** 4.0) * 42.0 * WATER_SHIMMER_STRENGTH

                # Tom base cinza-claro para não escurecer a água do bioma
                val = clamp_byte(196 + ripple * 16 + glint + sparkle_boost)
                # Alfa sutilmente maior onde há reflexo (mantém transparência cristalina!)
                alpha = clamp_byte(142 + glint * 0.65 + sparkle_boost * 0.70)

                spx[x, oy + y] = (val, val, val, alpha)

    still_img.save(BLOCKS_DIR / "water_still_grey.png", optimize=True)

    # --- water_flow_grey.png (32x1024) ---
    w_flow = 32
    flow_img = Image.new("RGBA", (w_flow, w_flow * frames))
    fpx = flow_img.load()

    for f in range(frames):
        phase = (f / frames) * tau
        oy = f * w_flow
        for y in range(w_flow):
            v = (y / w_flow) * tau
            for x in range(w_flow):
                u = (x / w_flow) * tau

                # Correnteza contínua descendo com faixas luminosas de reflexo
                streak = math.sin(u * 2.0 + math.sin(v - phase) * 0.7)
                flow_wave = math.sin(v * 2.0 - phase * 2.0 + u * 1.0)
                ripple = streak * 0.50 + flow_wave * 0.50

                crest = max(0.0, ripple - 0.12) / 0.88
                glint = (crest ** 1.9) * 52.0 * WATER_SHIMMER_STRENGTH

                val = clamp_byte(198 + ripple * 18 + glint)
                alpha = clamp_byte(146 + glint * 0.60)

                fpx[x, oy + y] = (val, val, val, alpha)

    flow_img.save(BLOCKS_DIR / "water_flow_grey.png", optimize=True)


def gerar_colormaps() -> None:
    """
    Gera colormaps triangulares 256x256 (grass.png e foliage.png) com cores
    mais vibrantes e equilibradas (Vanilla+ sem parecer neon).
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
                temp = 1.0 - x / (size - 1)
                rain = (1.0 - y / (size - 1)) * temp
                c_dry = lerp_rgb(cold_wet, warm_dry, temp)
                c = lerp_rgb(c_dry, warm_wet, rain)
                px[x, y] = c
        img.save(COLORMAP_DIR / output_name, optimize=True)

    # Grama: esmeralda viva e natural (mais energia nas planícies, dourado rico no deserto)
    build_map(
        warm_wet=(66, 218, 52),    # Selva / floresta úmida mais viva
        warm_dry=(198, 192, 74),   # Savana / deserto dourado luminoso
        cold_wet=(96, 196, 122),   # Taiga / montanhas verde-fresco
        output_name="grass.png",
    )

    # Folhagens: copas ricas e limpas com contraste equilibrado contra o céu
    build_map(
        warm_wet=(42, 198, 34),    # Folhagem tropical viva
        warm_dry=(182, 180, 48),   # Folhagem seca dourada
        cold_wet=(78, 178, 102),   # Folhagem alpina fresca
        output_name="foliage.png",
    )


def gerar_pack_icon() -> None:
    """Gera pack_icon.png (128x128 RGB) para o menu do Minecraft."""
    size = 128
    img = Image.new("RGB", (size, size))
    px = img.load()

    for y in range(size):
        v = y / (size - 1)
        if v < 0.42:
            col = lerp_rgb((46, 128, 232), (120, 202, 255), v / 0.42)
        elif v < 0.62:
            col = lerp_rgb((120, 202, 255), (255, 204, 124), (v - 0.42) / 0.20)
        elif v < 0.68:
            col = lerp_rgb((255, 204, 124), (255, 166, 86), (v - 0.62) / 0.06)
        else:
            t = (v - 0.68) / 0.32
            col = lerp_rgb((36, 192, 240), (14, 96, 162), t)
        for x in range(size):
            px[x, y] = col

    cx, cy = 64, 68
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - cx, y - cy)
            if y < 86 and d < 48:
                glow = ((1.0 - d / 48.0) ** 1.9) * 0.72
                r, g, b = px[x, y]
                px[x, y] = (
                    clamp_byte(lerp(r, 255, glow)),
                    clamp_byte(lerp(g, 232, glow)),
                    clamp_byte(lerp(b, 164, glow)),
                )
            elif y >= 86:
                dx = abs(x - cx)
                dy = (y - 86) / 42.0
                width = 24 * (1.0 - dy * 0.42)
                if dx < width and ((y // 2) % 2 == 0):
                    rf = ((1.0 - dx / width) ** 1.45) * (1.0 - dy * 0.55) * 0.62
                    r, g, b = px[x, y]
                    px[x, y] = (
                        clamp_byte(lerp(r, 255, rf)),
                        clamp_byte(lerp(g, 228, rf)),
                        clamp_byte(lerp(b, 162, rf)),
                    )

    draw = ImageDraw.Draw(img)
    draw.rectangle([55, 57, 73, 75], fill=(255, 252, 228))
    draw.polygon([(0, 86), (26, 62), (50, 86)], fill=(60, 112, 148))
    draw.polygon([(74, 86), (102, 56), (128, 86)], fill=(52, 102, 142))
    draw.polygon([(0, 86), (14, 72), (34, 86)], fill=(38, 80, 112))
    draw.polygon([(92, 86), (114, 68), (128, 86)], fill=(34, 74, 106))
    draw.rectangle([0, 0, size - 1, size - 1], outline=(24, 56, 86), width=2)
    img.save(PACK_ROOT / "pack_icon.png", optimize=True)


def main() -> None:
    gerar_cubemap()
    gerar_sol()
    gerar_fases_lua()
    gerar_agua_reflexiva()
    gerar_colormaps()
    gerar_pack_icon()
    print("Texturas v1.1.0 geradas com sucesso em:")
    print(f"  - {CUBEMAP_DIR} (cubemap_0.png .. cubemap_5.png)")
    print(f"  - {BASE_DIR / 'sun.png'} (512x512 com raios e bloom amplo)")
    print(f"  - {BASE_DIR / 'moon_phases.png'}")
    print(f"  - {BLOCKS_DIR / 'water_still_grey.png'} e water_flow_grey.png")
    print(f"  - {COLORMAP_DIR / 'grass.png'} e foliage.png")
    print(f"  - {PACK_ROOT / 'pack_icon.png'}")


if __name__ == "__main__":
    main()
