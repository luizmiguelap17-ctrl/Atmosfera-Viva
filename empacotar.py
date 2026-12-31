#!/usr/bin/env python3
"""
Validador e empacotador do Resource Pack 'Atmosfera Viva' (.mcpack).

Uso:
    python3 empacotar.py

O que ele faz:
1. Valida a sintaxe de todos os arquivos .json do pacote.
2. Verifica manifest.json (format_version: 2, UUIDs v4 reais e únicos, módulo resources).
3. Verifica todos os arquivos em fogs/ (identificadores únicos e fog_start <= fog_end).
4. Confere se os fog_identifier usados em biomes_client.json existem em fogs/.
5. Verifica se as texturas essenciais estão presentes.
6. Gera Atmosfera_Viva.mcpack com os arquivos diretamente na raiz do ZIP.
"""

from pathlib import Path
import json
import re
import sys
import uuid
import zipfile

ROOT = Path(__file__).resolve().parent
OUTPUT_MCPACK = ROOT / "Atmosfera_Viva.mcpack"

EXCLUDED_DIRS = {"__pycache__", ".git", ".vscode"}
EXCLUDED_SUFFIXES = {".py", ".pyc", ".mcpack", ".zip", ".md", ".txt"}
EXCLUDED_FILES = {".DS_Store", "Thumbs.db", ".gitignore"}

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def is_valid_uuid_v4(value: str) -> bool:
    try:
        parsed = uuid.UUID(value)
        return parsed.version == 4 and str(parsed) == value.lower()
    except (ValueError, TypeError, AttributeError):
        return False


def should_include(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(part in EXCLUDED_DIRS for part in rel.parts):
        return False
    if path.name in EXCLUDED_FILES:
        return False
    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    return path.is_file()


def validar_manifest(data: dict, errors: list[str]) -> None:
    if data.get("format_version") != 2:
        errors.append("manifest.json: 'format_version' deve ser 2.")

    header = data.get("header")
    if not isinstance(header, dict):
        errors.append("manifest.json: seção 'header' ausente ou inválida.")
        return

    uuids_encontrados: set[str] = set()
    header_uuid = header.get("uuid")
    if not is_valid_uuid_v4(header_uuid):
        errors.append(f"manifest.json: header.uuid inválido (não é UUID v4): {header_uuid!r}")
    else:
        uuids_encontrados.add(header_uuid.lower())

    for campo in ("name", "description", "version", "min_engine_version"):
        if campo not in header:
            errors.append(f"manifest.json: campo obrigatório 'header.{campo}' ausente.")

    modules = data.get("modules")
    if not isinstance(modules, list) or not modules:
        errors.append("manifest.json: 'modules' deve ser uma lista não vazia.")
        return

    tem_resources = False
    for idx, mod in enumerate(modules):
        mod_uuid = mod.get("uuid")
        if not is_valid_uuid_v4(mod_uuid):
            errors.append(f"manifest.json: modules[{idx}].uuid inválido (não é UUID v4): {mod_uuid!r}")
        elif mod_uuid.lower() in uuids_encontrados:
            errors.append(f"manifest.json: UUID duplicado encontrado: {mod_uuid}")
        else:
            uuids_encontrados.add(mod_uuid.lower())

        if mod.get("type") == "resources":
            tem_resources = True

    if not tem_resources:
        errors.append("manifest.json: nenhum módulo com type='resources' encontrado.")


def validar_fogs(fog_files: list[Path], parsed_json: dict[Path, dict], errors: list[str]) -> set[str]:
    fog_ids: set[str] = set()
    for path in fog_files:
        data = parsed_json[path]
        rel = path.relative_to(ROOT)

        if "format_version" not in data:
            errors.append(f"{rel}: campo 'format_version' ausente.")

        fog_settings = data.get("minecraft:fog_settings")
        if not isinstance(fog_settings, dict):
            errors.append(f"{rel}: objeto 'minecraft:fog_settings' ausente.")
            continue

        desc = fog_settings.get("description", {})
        ident = desc.get("identifier")
        if not isinstance(ident, str) or ":" not in ident:
            errors.append(f"{rel}: description.identifier inválido (precisa de namespace:nome): {ident!r}")
        elif ident in fog_ids:
            errors.append(f"{rel}: identificador de névoa duplicado: {ident}")
        else:
            fog_ids.add(ident)

        distance = fog_settings.get("distance", {})
        if isinstance(distance, dict):
            for layer_name, layer_cfg in distance.items():
                if not isinstance(layer_cfg, dict):
                    continue
                fs = layer_cfg.get("fog_start")
                fe = layer_cfg.get("fog_end")
                if fs is not None and fe is not None and fs > fe:
                    errors.append(f"{rel}: distance.{layer_name} tem fog_start ({fs}) > fog_end ({fe}).")
                rdt = layer_cfg.get("render_distance_type")
                if rdt is not None and rdt not in ("fixed", "render"):
                    errors.append(f"{rel}: distance.{layer_name}.render_distance_type inválido: {rdt!r}")
                fc = layer_cfg.get("fog_color")
                if fc is not None and not HEX_COLOR_RE.match(str(fc)):
                    errors.append(f"{rel}: distance.{layer_name}.fog_color inválido: {fc!r}")

    return fog_ids


def validar_biomes_client(data: dict, fog_ids: set[str], errors: list[str]) -> None:
    biomes = data.get("biomes")
    if not isinstance(biomes, dict) or not biomes:
        errors.append("biomes_client.json: objeto 'biomes' ausente ou vazio.")
        return

    for biome_name, cfg in biomes.items():
        if not isinstance(cfg, dict):
            errors.append(f"biomes_client.json: bioma '{biome_name}' inválido.")
            continue

        for color_field in ("water_surface_color", "water_fog_color"):
            val = cfg.get(color_field)
            if val is not None and not HEX_COLOR_RE.match(str(val)):
                errors.append(f"biomes_client.json: '{biome_name}.{color_field}' inválido: {val!r}")

        transp = cfg.get("water_surface_transparency")
        if transp is not None and not (0.0 <= float(transp) <= 1.0):
            errors.append(f"biomes_client.json: '{biome_name}.water_surface_transparency' fora de [0, 1]: {transp}")

        fog_id = cfg.get("fog_identifier")
        if isinstance(fog_id, str) and not fog_id.startswith("minecraft:") and fog_id not in fog_ids:
            errors.append(f"biomes_client.json: '{biome_name}.fog_identifier' aponta para névoa inexistente: {fog_id}")


def validar_texturas(errors: list[str]) -> None:
    obrigatorios = [
        "pack_icon.png",
        "textures/environment/sun.png",
        "textures/environment/moon_phases.png",
        "textures/environment/clouds.png",
        "textures/blocks/water_still_grey.png",
        "textures/blocks/water_flow_grey.png",
        "textures/colormap/grass.png",
        "textures/colormap/foliage.png",
        *[f"textures/environment/overworld_cubemap/cubemap_{i}.png" for i in range(6)],
    ]
    for rel in obrigatorios:
        if not (ROOT / rel).is_file():
            errors.append(f"Arquivo de textura ausente: {rel} (execute textures/environment/gerar_texturas.py)")


def main() -> int:
    errors: list[str] = []
    parsed_json: dict[Path, dict] = {}

    # 1. Valida sintaxe de todos os JSONs incluídos no pacote
    json_files = sorted(p for p in ROOT.rglob("*.json") if should_include(p))
    if not json_files:
        print("ERRO: nenhum arquivo .json encontrado na pasta do pacote.")
        return 1

    print(f"Validando {len(json_files)} arquivo(s) JSON...")
    for jf in json_files:
        rel = jf.relative_to(ROOT)
        try:
            with jf.open("r", encoding="utf-8") as f:
                parsed_json[jf] = json.load(f)
            print(f"  [OK] {rel}")
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: JSON inválido na linha {exc.lineno}, coluna {exc.colno}: {exc.msg}")
            print(f"  [ERRO] {rel} -> linha {exc.lineno}: {exc.msg}")

    # 2. Validações semânticas
    manifest_path = ROOT / "manifest.json"
    if manifest_path in parsed_json:
        validar_manifest(parsed_json[manifest_path], errors)
    else:
        errors.append("manifest.json ausente na raiz do pacote.")

    fog_files = [p for p in json_files if p.parent == ROOT / "fogs"]
    fog_ids = validar_fogs(fog_files, parsed_json, errors)

    biomes_path = ROOT / "biomes_client.json"
    if biomes_path in parsed_json:
        validar_biomes_client(parsed_json[biomes_path], fog_ids, errors)
    else:
        errors.append("biomes_client.json ausente na raiz do pacote.")

    # 3. Texturas essenciais
    validar_texturas(errors)

    if errors:
        print("\nFalha na validação! Corrija os problemas abaixo antes de empacotar:")
        for err in errors:
            print(f"  - {err}")
        return 1

    # 4. Gera o arquivo .mcpack com arquivos na raiz (sem pasta pai!)
    pack_files = sorted(p for p in ROOT.rglob("*") if should_include(p))
    with zipfile.ZipFile(OUTPUT_MCPACK, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in pack_files:
            arcname = file_path.relative_to(ROOT).as_posix()
            zf.write(file_path, arcname)

    size_kb = OUTPUT_MCPACK.stat().st_size / 1024.0
    print(f"\nPacote gerado com sucesso: {OUTPUT_MCPACK.name} ({size_kb:.1f} KB, {len(pack_files)} arquivos)")
    print("Abra o arquivo .mcpack diretamente no Minecraft Bedrock para importar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
