#!/usr/bin/env python3
"""
Gerador de texturas atmosféricas leves para o Resource Pack 'Atmosfera Viva' (v1.2.0 - Definitiva).
Requer apenas Pillow (pip install pillow).

Arquivos gerados:
- textures/environment/overworld_cubemap/cubemap_0..5.png (512x512 RGBA, gradiente sedoso com dithering)
- textures/environment/sun.png (512x512 RGB, raios solares suaves e bloom amplo sobre fundo preto)
- textures/environment/moon_phases.png (512x256 RGB, grid 4x2 com brilho lunar suave e crateras sutis)
- textures/environment/clouds.png (256x256 RGBA, nuvens Vanilla+ fofas, contínuas e sem costuras)
- textures/colormap/grass.png e foliage.png (256x256 RGB, verdes Vanilla+ vibrantes e naturais)
- textures/blocks/water_still_grey.png (16x512 RGBA, 32 quadros com ondas e reflexos cintilantes)
- textures/blocks/water_flow_grey.png (32x1024 RGBA, 32 quadros fluidos com reflexos luminosos)
- pack_icon.png (128x128 RGB, ícone do pacote no menu do Minecraft)
"""

from pathlib import Path
import math
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path(__file__).resolve().parent
PACK_ROOT = BASE_DIR.parent.parent
CUBEMAP_DIR = BASE_DIR / "overworld_cubemap"
COLORMAP_DIR = PACK_ROOT / "textures" / "colormap"
BLOCKS_DIR = PACK_ROOT / "textures" / "blocks"

# Ajustes fáceis (0.0 a 1.0)
CUBEMAP_SIZE = 512             # 512 com gradiente limpo pesa só alguns KB em PNG
SKY_HAZE_ALPHA = 76            # Mantém o horizonte vivo de dia e estrelas nítidas à noite
SUN_SIZE = 512
SUN_GLOW_STRENGTH = 1.0
SUN_RAYS_STRENGTH = 0.62
MOON_CELL = 128                # 512x256 total (8 fases suaves com halo prateado)
MOON_GLOW_STRENGTH = 0.92
WATER_SHIMMER_STRENGTH = 0.95  # Brilho/reflexo cintilante nas ondas da água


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
    """
    Gera as 6 faces do overworld_cubemap (512x512 RGBA) com transição sedosa
    (sem faixas visíveis) e transparência equilibrada para:
    - Céu azul-celeste rico durante o dia
    - Pôr do sol e amanhecer dourados/alaranjados nítidos
    - Noites profundas azul-índigo com estrelas bem visíveis
    """
    CUBEMAP_DIR.mkdir(parents=True, exist_ok=True)
    size = CUBEMAP_SIZE
    rng = random.Random(42)

    horizon_color = (184, 226, 255)  # Horizonte limpo e luminoso
    mid_sky_color = (88, 172, 252)   # Azul vivo intermediário
    zenith_color = (34, 96, 206)     # Azul profundo no topo (lindo de dia e escuro à noite)

    side = Image.new("RGBA", (size, size))
    side_px = side.load()
    for y in range(size):
        v = y / (size - 1)
        if v < 0.50:
            t = v / 0.50
            rgb = lerp_rgb(zenith_color, mid_sky_color, smoothstep(0.0, 1.0, t))
            alpha_f = lerp(12.0, SKY_HAZE_ALPHA * 0.52, t ** 1.35)
        elif v < 0.78:
            t = (v - 0.50) / 0.28
            rgb = lerp_rgb(mid_sky_color, horizon_color, smoothstep(0.0, 1.0, t))
            alpha_f = lerp(SKY_HAZE_ALPHA * 0.52, SKY_HAZE_ALPHA, t)
        else:
            t = (v - 0.78) / 0.22
            rgb = horizon_color
            alpha_f = lerp(SKY_HAZE_ALPHA, SKY_HAZE_ALPHA * 0.62, t)

        row_px = (clamp_byte(rgb[0]), clamp_byte(rgb[1]), clamp_byte(rgb[2]), clamp_byte(alpha_f))
        for x in range(size):
            side_px[x, y] = row_px

    for idx in range(4):
        side.save(CUBEMAP_DIR / f"cubemap_{idx}.png", optimize=True)

    # Zênite quase transparente para valorizar estrelas e lua à noite
    top = Image.new("RGBA", (size, size), (zenith_color[0], zenith_color[1], zenith_color[2], 12))
    top.save(CUBEMAP_DIR / "cubemap_4.png", optimize=True)

    bottom_alpha = clamp_byte(SKY_HAZE_ALPHA * 0.62)
    bottom = Image.new("RGBA", (size, size), (horizon_color[0], horizon_color[1], horizon_color[2], bottom_alpha))
    bottom.save(CUBEMAP_DIR / "cubemap_5.png", optimize=True)


def gerar_sol() -> None:
    """
    Gera sun.png (512x512 RGB) sobre fundo preto puro (additive blending).
    Núcleo Vanilla+ luminoso, bloom dourado-âmbar amplo, raios solares suaves
    e faixa horizontal sutil no horizonte.
    """
    size = SUN_SIZE
    img = Image.new("RGB", (size, size), (0, 0, 0))
    px = img.load()
    half = (size - 1) / 2.0

    amber_outer = (255, 134, 42)
    gold_mid = (255, 206, 108)
    cream_inner = (255, 240, 192)
    core_color = (255, 253, 242)
    ray_tint = (255, 214, 132)
    core_half = 0.145

    for y in range(size):
        dy = (y - half) / half
        ay = abs(dy)
        for x in range(size):
            dx = (x - half) / half
            ax = abs(dx)
            dist = math.hypot(dx, dy)
            if dist >= 1.0:
                continue

            edge_mask = 1.0 - smoothstep(0.76, 0.99, dist)
            box_dist = max(ax, ay)
            r = g = b = 0.0

            wide_scatter = ((1.0 - dist) ** 2.1) * 0.50 * SUN_GLOW_STRENGTH * edge_mask
            sc_col = lerp_rgb(gold_mid, amber_outer, min(1.0, dist * 1.15))
            r += sc_col[0] * wide_scatter
            g += sc_col[1] * wide_scatter
            b += sc_col[2] * wide_scatter

            if dist < 0.62:
                corona = ((1.0 - dist / 0.62) ** 2.15) * 0.88 * SUN_GLOW_STRENGTH
                co_col = lerp_rgb(cream_inner, gold_mid, min(1.0, dist / 0.55))
                r += co_col[0] * corona
                g += co_col[1] * corona
                b += co_col[2] * corona

            if dist > 0.08:
                angle = math.atan2(dy, dx)
                rays_major = max(0.0, math.cos(angle * 4.0 + 0.35)) ** 9.0
                rays_minor = max(0.0, math.cos(angle * 8.0 - 0.50)) ** 12.0
                rays_diag = max(0.0, math.cos(angle * 6.0 + 1.10)) ** 10.0
                ray_pattern = rays_major * 0.70 + rays_minor * 0.34 + rays_diag * 0.24
                ray_falloff = ((1.0 - dist) ** 1.72) * smoothstep(0.09, 0.24, dist) * edge_mask
                ray_energy = ray_pattern * ray_falloff * 0.65 * SUN_RAYS_STRENGTH
                r += ray_tint[0] * ray_energy
                g += ray_tint[1] * ray_energy
                b += ray_tint[2] * ray_energy

            if ay < 0.24:
                horiz_v = (1.0 - ay / 0.24) ** 2.7
                horiz_h = ((1.0 - ax) ** 1.75) * (1.0 - smoothstep(0.75, 0.99, ax))
                flare = horiz_v * horiz_h * 0.36 * SUN_RAYS_STRENGTH
                r += cream_inner[0] * flare
                g += cream_inner[1] * flare
                b += cream_inner[2] * flare

            if box_dist <= core_half + 0.03:
                soft_core = 1.0 - smoothstep(core_half - 0.025, core_half + 0.03, box_dist)
                rad_t = min(1.0, dist / (core_half * 1.4))
                c_col = lerp_rgb(core_color, cream_inner, (rad_t ** 1.8) * 0.22)
                r = max(r, lerp(r, c_col[0], soft_core))
                g = max(g, lerp(g, c_col[1], soft_core))
                b = max(b, lerp(b, c_col[2], soft_core))

            px[x, y] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "sun.png", optimize=True)


def gerar_fases_lua() -> None:
    """
    Gera moon_phases.png (512x256 RGB, grade 4x2 com células 128x128)
    sobre fundo preto puro (additive blending) com halo lunar azul-prateado
    amplo e raios finos suaves para noites muito mais bonitas.
    """
    cell = MOON_CELL
    cols, rows = 4, 2
    img = Image.new("RGB", (cell * cols, cell * rows), (0, 0, 0))
    px = img.load()

    outer_halo = (84, 134, 224)
    inner_halo = (176, 212, 255)
    moon_light = (240, 246, 255)
    crater_tint = (182, 200, 228)

    def crater_factor(u: float, v: float) -> float:
        spots = [
            (-0.36, -0.24, 0.24, 0.16),
            (0.28, -0.34, 0.18, 0.11),
            (0.18, 0.20, 0.28, 0.17),
            (-0.22, 0.36, 0.16, 0.10),
            (0.44, 0.02, 0.13, 0.09),
            (-0.08, -0.44, 0.12, 0.08),
        ]
        qu = round(u * 10) / 10
        qv = round(v * 10) / 10
        shade = 0.0
        for cx, cy, rad, strength in spots:
            d = math.hypot(qu - cx, qv - cy)
            if d < rad:
                shade = max(shade, strength * (1.0 - (d / rad) * 0.58))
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
    core_half = 0.225

    for idx, (vis, mode) in enumerate(phases):
        ox = (idx % cols) * cell
        oy = (idx // cols) * cell
        glow_cx = -0.14 * (1.0 - vis) if mode == "left" else (0.14 * (1.0 - vis) if mode == "right" else 0.0)
        vis_scale = 0.22 + 0.78 * vis

        for ly in range(cell):
            for lx in range(cell):
                dx = (lx - half) / half
                dy = (ly - half) / half
                gx = dx - glow_cx
                dist_glow = math.hypot(gx, dy)
                if dist_glow >= 1.0:
                    continue

                edge_mask = 1.0 - smoothstep(0.76, 0.99, dist_glow)
                box_dist = max(abs(dx), abs(dy))
                r = g = b = 0.0

                # Halo azul-prateado largo que ilumina suavemente o céu noturno
                wide = ((1.0 - dist_glow) ** 2.25) * 0.52 * MOON_GLOW_STRENGTH * vis_scale * edge_mask
                h_col = lerp_rgb(inner_halo, outer_halo, min(1.0, dist_glow * 1.25))
                r += h_col[0] * wide
                g += h_col[1] * wide
                b += h_col[2] * wide

                # Corona próxima ao disco lunar
                if dist_glow < 0.52:
                    corona = ((1.0 - dist_glow / 0.52) ** 2.2) * 0.56 * MOON_GLOW_STRENGTH * vis_scale
                    r += inner_halo[0] * corona
                    g += inner_halo[1] * corona
                    b += inner_halo[2] * corona

                # Raios finos e delicados de luar nas fases mais cheias
                if dist_glow > 0.14 and vis >= 0.50:
                    ang = math.atan2(dy, gx)
                    ray = (max(0.0, math.cos(ang * 4.0 + 0.78)) ** 12.0) * 0.55 + (
                        max(0.0, math.cos(ang * 4.0)) ** 14.0
                    ) * 0.35
                    ray_e = ray * ((1.0 - dist_glow) ** 2.0) * smoothstep(0.14, 0.30, dist_glow) * edge_mask
                    ray_e *= 0.36 * MOON_GLOW_STRENGTH * vis_scale
                    r += inner_halo[0] * ray_e
                    g += inner_halo[1] * ray_e
                    b += inner_halo[2] * ray_e

                # Disco quadrado Vanilla+ macio com crateras sutis
                if box_dist <= core_half + 0.025:
                    u = dx / core_half
                    v = dy / core_half
                    soft_edge = 1.0 - smoothstep(core_half - 0.02, core_half + 0.025, box_dist)

                    if mode == "full":
                        lit = 1.0
                    elif mode == "new":
                        # Lua nova com leve anel azulado místico (super bonito sob as estrelas)
                        lit = 0.20 if box_dist > core_half - 0.055 else 0.05
                    elif mode == "left":
                        cut = -1.0 + 2.0 * vis
                        lit = max(0.04, min(1.0, (cut - u) / 0.12 + 0.5))
                    else:
                        cut = 1.0 - 2.0 * vis
                        lit = max(0.04, min(1.0, (u - cut) / 0.12 + 0.5))

                    cr = crater_factor(u, v)
                    base_col = lerp_rgb(moon_light, crater_tint, min(1.0, cr * 4.2))
                    lit_r = base_col[0] * lit
                    lit_g = base_col[1] * lit
                    lit_b = base_col[2] * lit
                    r = max(r, lerp(r, lit_r, soft_edge)) if mode != "new" else lerp(r, lit_r, soft_edge)
                    g = max(g, lerp(g, lit_g, soft_edge)) if mode != "new" else lerp(g, lit_g, soft_edge)
                    b = max(b, lerp(b, lit_b, soft_edge)) if mode != "new" else lerp(b, lit_b, soft_edge)

                px[ox + lx, oy + ly] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    img.save(BASE_DIR / "moon_phases.png", optimize=True)


def gerar_nuvens() -> None:
    """
    Gera textures/environment/clouds.png (256x256 RGBA) 100% contínua (tileable),
    com nuvens brancas limpas e arejadas no estilo Vanilla+ (ótimas tanto em
    Nuvens Rápidas quanto em Nuvens Sofisticadas 3D no Bedrock).
    """
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Lista de aglomerados de nuvens (x, y, largura, altura, alfa) com wrap automático
    clusters = [
        (36, 44, 58, 22),
        (168, 32, 66, 24),
        (106, 98, 72, 26),
        (220, 118, 54, 20),
        (42, 162, 68, 24),
        (164, 184, 62, 22),
        (102, 226, 56, 20),
        (234, 232, 46, 18),
    ]

    def draw_puff(cx: int, cy: int, w: int, h: int, fill: tuple[int, int, int, int]) -> None:
        # Sub-puffs para silhueta fofa e orgânica (sem buracos internos)
        puffs = [
            (0, 0, w * 0.50, h * 0.44),
            (-w * 0.28, h * 0.08, w * 0.30, h * 0.34),
            (w * 0.28, h * 0.06, w * 0.30, h * 0.34),
            (-w * 0.14, -h * 0.14, w * 0.26, h * 0.32),
            (w * 0.16, -h * 0.12, w * 0.24, h * 0.30),
        ]
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                for px_off, py_off, rx, ry in puffs:
                    x0 = cx + ox + px_off - rx
                    y0 = cy + oy + py_off - ry
                    x1 = cx + ox + px_off + rx
                    y1 = cy + oy + py_off + ry
                    draw.rounded_rectangle([x0, y0, x1, y1], radius=int(min(rx, ry) * 0.65), fill=fill)

    # Camada base com leve sombra azulada-celeste
    for cx, cy, w, h in clusters:
        draw_puff(cx, cy + 2, w, h, (228, 240, 255, 222))

    # Camada principal branca pura e iluminada
    for cx, cy, w, h in clusters:
        draw_puff(cx, cy, int(w * 0.94), int(h * 0.88), (255, 255, 255, 248))

    img.save(BASE_DIR / "clouds.png", optimize=True)


def gerar_agua_reflexiva() -> None:
    """
    Gera texturas animadas de água em tons de cinza (o Minecraft Bedrock multiplica
    pela cor de cada bioma em biomes_client.json), com ondas suaves e faixas
    de reflexo cintilante que destacam tanto de dia quanto sob o luar.
    """
    BLOCKS_DIR.mkdir(parents=True, exist_ok=True)
    frames = 32
    tau = math.pi * 2.0

    # --- water_still_grey.png (16x512 RGBA) ---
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

                wave1 = math.sin(u * 1.0 + v * 1.0 + phase)
                wave2 = math.sin(u * 2.0 - v * 1.0 - phase)
                wave3 = math.cos(u * 1.0 - v * 2.0 + phase * 2.0)
                ripple = wave1 * 0.45 + wave2 * 0.35 + wave3 * 0.20

                # Crista luminosa (simula reflexo suave do céu)
                crest = max(0.0, ripple - 0.14) / 0.86
                glint = (crest ** 1.9) * 66.0 * WATER_SHIMMER_STRENGTH

                # Micro-cintilações especulares (brilho do sol e da lua na água)
                sparkle = max(0.0, math.sin(u * 2.0 + v * 2.0 + phase * 2.0) * math.cos(u - v - phase))
                sparkle_boost = (sparkle ** 3.6) * 52.0 * WATER_SHIMMER_STRENGTH

                # Tom base claro para água viva, nunca escura demais
                val = clamp_byte(202 + ripple * 16 + glint + sparkle_boost)
                alpha = clamp_byte(144 + glint * 0.62 + sparkle_boost * 0.72)

                spx[x, oy + y] = (val, val, val, alpha)

    still_img.save(BLOCKS_DIR / "water_still_grey.png", optimize=True)

    # --- water_flow_grey.png (32x1024 RGBA) ---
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

                streak = math.sin(u * 2.0 + math.sin(v - phase) * 0.75)
                flow_wave = math.sin(v * 2.0 - phase * 2.0 + u * 1.0)
                ripple = streak * 0.50 + flow_wave * 0.50

                crest = max(0.0, ripple - 0.10) / 0.90
                glint = (crest ** 1.75) * 60.0 * WATER_SHIMMER_STRENGTH

                val = clamp_byte(204 + ripple * 18 + glint)
                alpha = clamp_byte(148 + glint * 0.62)

                fpx[x, oy + y] = (val, val, val, alpha)

    flow_img.save(BLOCKS_DIR / "water_flow_grey.png", optimize=True)


def gerar_colormaps() -> None:
    """
    Gera colormaps triangulares 256x256 (grass.png e foliage.png) com cores
    vibrantes e naturais (Vanilla+ sem parecer neon).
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

    build_map(
        warm_wet=(66, 218, 52),
        warm_dry=(198, 192, 74),
        cold_wet=(96, 196, 122),
        output_name="grass.png",
    )
    build_map(
        warm_wet=(42, 198, 34),
        warm_dry=(182, 180, 48),
        cold_wet=(78, 178, 102),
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
            col = lerp_rgb((42, 120, 230), (118, 200, 255), v / 0.42)
        elif v < 0.62:
            col = lerp_rgb((118, 200, 255), (255, 204, 124), (v - 0.42) / 0.20)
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
    # Nuvens fofas sutis no ícone
    draw.rounded_rectangle([14, 22, 46, 30], radius=4, fill=(244, 249, 255))
    draw.rounded_rectangle([82, 16, 114, 24], radius=4, fill=(244, 249, 255))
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
    gerar_nuvens()
    gerar_agua_reflexiva()
    gerar_colormaps()
    gerar_pack_icon()
    print("Texturas v1.2.0 (Definitiva) geradas com sucesso!")


if __name__ == "__main__":
    main()
