# Atmosfera Viva — v1.2.0 (Primeira Versão Definitiva)

Resource Pack leve no estilo **Vanilla+** para **Minecraft Bedrock (1.21+ / 1.26)**, focado em deixar céu, nuvens, sol, lua, água e biomas mais bonitos **sem alterar as texturas 16×16 originais dos blocos** e **sem usar Deferred Lighting / Vibrant Visuals** (FPS máximo no celular).

## 📥 Download direto

👉 **[Baixar `Atmosfera_Viva.mcpack` (v1.2.0 Definitiva)](https://github.com/luizmiguelap17-ctrl/Atmosfera-Viva/raw/main/Atmosfera_Viva.mcpack)**

*(Ou clique em `Atmosfera_Viva.mcpack` na lista de arquivos acima e depois em **Download raw file**.)*

## ✨ O que a v1.2.0 (Definitiva) inclui

- **Noites mais bonitas:**
  - `textures/environment/moon_phases.png` (512×256 RGB, grade 4×2) com **halo azul-prateado amplo**, raios finos suaves nas fases mais cheias, crateras sutis e anel prateado delicado na lua nova.
  - `overworld_cubemap` mais translúcido no zênite para manter as **estrelas nítidas** em um céu noturno azul-índigo profundo.
- **Céu e nuvens limpos:**
  - `textures/environment/overworld_cubemap/cubemap_0..5.png` (512×512 RGBA super leve, ~2,5 KB por face lateral) com azul mais vivo durante o dia e transparência suave que preserva o dourado/laranja nativo do amanhecer e pôr do sol.
  - `textures/environment/clouds.png` (256×256 RGBA, ~1,4 KB) com nuvens brancas arejadas, 100% contínuas (*tileable*) e com leve sombra azulada na base — funciona bem em nuvens Rápidas e Sofisticadas 3D.
- **Sol com raios que chegam ao jogador:**
  - `textures/environment/sun.png` (512×512 RGB) com bloom dourado/âmbar amplo, raios solares suaves e leve faixa horizontal no horizonte.
- **Água cristalina com reflexos cintilantes:**
  - `textures/blocks/water_still_grey.png` (16×512) e `water_flow_grey.png` (32×1024): animações em loop de 32 quadros com ondas suaves e brilhos especulares prateados que destacam de dia e sob o luar, multiplicados pelas cores cristalinas do `biomes_client.json`.
  - *(Nota: reflexo de espelho em tempo real no Bedrock exige ligar o modo nativo **Vibrant Visuals** nas configurações de vídeo, que não é ativado aqui para manter FPS máximo no celular.)*
- **Cores vibrantes sem exagerar:**
  - `textures/colormap/grass.png` e `foliage.png` com verdes vivos e naturais.
  - `fogs/` com névoa atmosférica suave para planícies (`default`), oceanos (`ocean`), florestas (`forest`), deserto (`desert`), montanhas (`mountain`) e taiga (`taiga`).
- **Validação e empacotamento automático:**
  - `empacotar.py` valida todos os JSONs, UUIDs v4, `fog_identifier`, dimensões/presença das texturas e gera o `Atmosfera_Viva.mcpack`.
  - `GUIA_AJUSTES.md` traz o passo a passo para ajustar cores, transparência e distância da névoa.

## 📱 Como instalar e testar

1. Baixe **`Atmosfera_Viva.mcpack`**.
2. Se você já tinha a versão 1.0.0 ou 1.1.0, remova a antiga em **Recursos Globais / Meus Pacotes**.
3. **Android / iOS:** abra o arquivo pelo gerenciador de arquivos e escolha **Minecraft**. *(Se salvar como `.zip`, renomeie para `.mcpack`.)*
   **Windows:** dê duplo clique em `Atmosfera_Viva.mcpack`.
4. Ative em **Configurações → Recursos Globais → Meus Pacotes → Atmosfera Viva → Ativar**.
5. Comandos úteis para testar:
   - `/time set sunrise` · `/time set day` · `/time set sunset` · `/time set night`
   - `/weather rain` · `/weather clear`
   - `/locate biome ocean` · `/locate biome forest` · `/locate biome desert` · `/locate biome taiga`

## 🛠️ Reempacotar após editar

```bash
python3 textures/environment/gerar_texturas.py   # opcional: regera os PNGs
python3 empacotar.py                             # valida JSONs e gera Atmosfera_Viva.mcpack
```
