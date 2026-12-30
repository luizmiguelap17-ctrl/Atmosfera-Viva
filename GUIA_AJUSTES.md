# Guia de Ajustes — Atmosfera Viva (Vanilla+ Mobile)

Os arquivos `.json` do pacote foram mantidos em **JSON estrito** (sem comentários `//`) para evitar avisos no *Content Log* do Minecraft Bedrock e garantir validação limpa no `empacotar.py`.

Use este guia sempre que quiser ajustar cores, transparência da água ou distância da névoa! Depois de editar qualquer arquivo, basta rodar:

```bash
python3 empacotar.py
```

---

## 1. Ajustar a cor e transparência da água (`biomes_client.json`)

| Campo | O que faz | Exemplos recomendados |
|---|---|---|
| `water_surface_color` | Cor da superfície da água vista de fora | `#25D0E6` (turquesa tropical), `#2A9DF4` (azul cristalino), `#146FC2` (azul profundo) |
| `water_surface_transparency` | Opacidade da água (`0.0` = quase invisível, `1.0` = opaca) | `0.36` (super cristalina), `0.48` (Vanilla+ equilibrado), `0.60` (mais densa) |
| `water_fog_color` | Cor de fallback debaixo d'água (quando não sobrescrita pelo `fog_identifier`) | `#0E5A8A` (oceano), `#1F7599` (planície/rio) |
| `water_fog_distance` | Distância de visibilidade de fallback subaquática (em blocos) | `60` a `90` |
| `fog_identifier` | Liga o bioma a um arquivo da pasta `fogs/` | `atmosfera_viva:fog_default`, `fog_ocean`, `fog_forest`, `fog_desert`, `fog_mountain`, `fog_taiga` |

---

## 2. Ajustar distância e cor da névoa (`fogs/*.json`)

Cada arquivo em `fogs/` controla um tipo de névoa (`distance.air`, `distance.weather`, `distance.water`):

- **`fog_start`** (com `render_distance_type: "render"`): fração da sua distância de renderização onde a névoa começa a aparecer.
  - `0.55` → névoa começa mais perto (mais cinematográfica / esconde melhor chunks curtos no celular).
  - `0.72` → névoa suave só lá no horizonte (padrão do pacote, ótima visibilidade).
  - `0.85` → quase sem névoa.
- **`fog_end`**: onde a névoa fecha 100%. Mantenha `1.0` para misturar suavemente com o céu e esconder o corte abrupto dos chunks.
- **`fog_color`**: cor hexadecimal da névoa.
  - Dia limpo: `#B8DCFF` (azul-celeste claro)
  - Brisa marinha: `#A6D8F5`
  - Floresta úmida: `#B4D9D2`
  - Calor de deserto: `#E8D8B8`
  - Altitude fria: `#C4DDF5`
  - Taiga alpina: `#AEC9DB`
- **Água (`distance.water`)**: usa `render_distance_type: "fixed"` (em blocos). Aumente `fog_end` (ex: `78.0` → `96.0`) para enxergar ainda mais longe debaixo d'água.

> **Nota técnica (sem Deferred Lighting / Vibrant Visuals):** no Minecraft Bedrock padrão, `fog_color` dentro de `fogs/*.json` é uma cor fixa por bioma (não muda por horário via JSON). Os tons dourados/alaranjados no amanhecer e no pôr do sol são preservados pelo céu nativo do jogo — por isso o `overworld_cubemap` foi gerado com canal alfa suave/translúcido!

---

## 3. Ajustar brilho do sol, lua, céu e verdes (`textures/environment/gerar_texturas.py`)

No topo do script você encontra constantes prontas para editar:

- `CUBEMAP_SIZE = 256` — mantenha `256` para consumo mínimo de RAM no celular (pode subir para `512` se quiser).
- `SKY_HAZE_ALPHA = 72` — intensidade do véu azul-celeste no horizonte (`0` a `255`).
- `SUN_GLOW_STRENGTH = 0.88` — intensidade do halo dourado do sol (`0.0` a `1.0`).
- `MOON_GLOW_STRENGTH = 0.65` — intensidade do halo prateado das fases da lua (`0.0` a `1.0`).
- Função `gerar_colormaps()` — controla os verdes da grama (`textures/colormap/grass.png`) e das folhagens (`textures/colormap/foliage.png`).

Depois de alterar, rode:

```bash
python3 textures/environment/gerar_texturas.py
python3 empacotar.py
```

---

## 4. Instalação no Minecraft Bedrock (1.21+ / 1.26)

1. Transfira `Atmosfera_Viva.mcpack` para o celular (ou abra direto no PC).
2. Toque/clique no arquivo `.mcpack` para importar automaticamente no Minecraft.
3. Ative em **Configurações → Recursos Globais** (ou nas configurações do seu mundo).
4. **Dica de FPS:** não é necessário ativar *Vibrant Visuals* nem *Experimental*! O pacote usa apenas JSONs nativos e texturas leves.
