#!/usr/bin/env bash
# empaquetar-skill-ahc.sh — genera dist/analisis-hipotesis-competencia.zip para
#                           subirlo a claude.ai (Ajustes > Capacidades > Skills).
#
# claude.ai solo admite en el frontmatter de SKILL.md las claves estándar
# (name, description...). Este script elimina las claves propias del repo
# (version, triggers) en la copia empaquetada; el original no se modifica.
#
# Uso:
#   ./scripts/empaquetar-skill-ahc.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL="analisis-hipotesis-competencia"
SRC="${REPO_ROOT}/skills/${SKILL}"
DIST="${REPO_ROOT}/dist"
TMP="$(mktemp -d)"
trap 'rm -rf -- "${TMP:?}"' EXIT

mkdir -p "${DIST}" "${TMP}/${SKILL}"
cp -R "${SRC}/." "${TMP}/${SKILL}/"
find "${TMP}/${SKILL}" -name '__pycache__' -type d -prune -exec rm -rf {} +

python3 - "${TMP}/${SKILL}/SKILL.md" <<'EOF'
import sys
import yaml

ruta = sys.argv[1]
texto = open(ruta, encoding="utf-8").read()
fin = texto.index("---", 3)
meta = yaml.safe_load(texto[3:fin])
limpio = {"name": meta["name"], "description": meta["description"]}
if len(limpio["description"]) > 1024:
    sys.exit("description supera 1024 caracteres")
cabecera = yaml.safe_dump(limpio, allow_unicode=True, sort_keys=False, width=10**6)
open(ruta, "w", encoding="utf-8").write("---\n" + cabecera + "---" + texto[fin + 3:])
EOF

ZIP="${DIST}/${SKILL}.zip"
rm -f -- "${ZIP}"
(cd "${TMP}" && zip -qr "${ZIP}" "${SKILL}")
echo "Generado: ${ZIP}"
