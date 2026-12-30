# Atmosfera Viva — Resource Pack Vanilla+ (Minecraft Bedrock 1.21+ / 1.26)

Resource Pack leve focado em deixar o Minecraft Bedrock mais bonito no estilo **Vanilla+**, **sem alterar as texturas 16×16 originais dos blocos** e **sem usar Deferred Lighting / Vibrant Visuals** (FPS máximo no celular).

## 📥 Download direto

👉 **[Baixar `Atmosfera_Viva.mcpack`](https://github.com/luizmiguelap17-ctrl/Atmosfera-Viva/raw/main/Atmosfera_Viva.mcpack)**

*(Ou clique em `Atmosfera_Viva.mcpack` na lista de arquivos acima e depois em **Download raw file**.)*

## ✨ O que o pacote inclui

- **`manifest.json`** (`format_version: 2`, `min_engine_version: [1, 21, 0]`, UUIDs v4 reais e únicos).
- **`biomes_client.json`** com água cristalina/azulada, transparência ajustada e `fog_identifier` para os principais biomas (planícies, florestas, deserto, oceanos, montanhas e taiga).
- **`fogs/`** com névoa atmosférica suave no horizonte (`default`, `ocean`, `forest`, `desert`, `mountain`, `taiga`) que disfarça o corte de renderização sem atrapalhar a visão.
- **`textures/environment/`**:
  - `overworld_cubemap/cubemap_0..5.png` (256×256 RGBA leve, sem costuras e translúcido para preservar o amanhecer/pôr do sol nativo).
  - `sun.png` (128×128 RGB com halo dourado suave).
  - `moon_phases.png` (256×128 RGB com as 8 fases da lua e brilho prateado).
  - `gerar_texturas.py` (script Python/Pillow para regerar as texturas).
- **`textures/colormap/`**: `grass.png` e `foliage.png` com verdes ligeiramente mais vibrantes.
- **`empacotar.py`**: valida a sintaxe de todos os JSONs e gera o `Atmosfera_Viva.mcpack`.
- **`GUIA_AJUSTES.md`**: guia rápido para ajustar distância da névoa, transparência e cores.

## 📱 Como instalar e testar

1. Baixe **`Atmosfera_Viva.mcpack`**.
2. **Android / iOS:** abra o arquivo pelo gerenciador de arquivos e escolha **Minecraft**. *(Se salvar como `.zip`, renomeie para `.mcpack`.)*
   **Windows:** dê duplo clique em `Atmosfera_Viva.mcpack`.
3. No jogo, vá em **Configurações → Recursos Globais → Meus Pacotes → Atmosfera Viva → Ativar** (ou ative apenas no seu mundo).
4. Comandos úteis para testar:
   - `/time set sunrise` · `/time set day` · `/time set sunset` · `/time set night`
   - `/weather rain` · `/weather clear`
   - `/locate biome ocean` · `/locate biome forest` · `/locate biome desert` · `/locate biome taiga`

## 🛠️ Reempacotar após editar

```bash
python3 textures/environment/gerar_texturas.py   # opcional: regera os PNGs
python3 empacotar.py                             # valida JSONs e gera Atmosfera_Viva.mcpack
```
