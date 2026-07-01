#!/usr/bin/env bash
# Converte planilha (.numbers/.csv) → data/pvs-dev.yaml
set -euo pipefail
cd "$(dirname "$0")"

INPUT="${1:-data/pvs-dev.numbers}"
OUTPUT="data/pvs-dev.yaml"
SCRIPT="roles/pv_cleanup/scripts/spreadsheet_to_yaml.py"
VENV=".venv"

if [[ ! -f "$INPUT" ]]; then
  echo "Planilha não encontrada: $INPUT"
  echo ""
  echo "Coloque o arquivo em: pv-cleanup/data/pvs-dev.numbers"
  echo "Ou: ./update-spreadsheet.sh /caminho/planilha.csv"
  exit 1
fi

if [[ ! -d "$VENV" ]]; then
  echo "Criando venv em $VENV ..."
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q pyyaml numbers-parser
fi

"$VENV/bin/python" "$SCRIPT" "$INPUT" -o "$OUTPUT"
echo ""
echo "Pronto: ${OUTPUT}"
echo ""
echo "Próximos passos:"
echo "  ansible-playbook playbook.yml --tags check-batch -e batch_number=1 -e batch_size=10"
echo "  ansible-playbook playbook.yml --tags batch -e batch_number=1 -e batch_size=10 \\"
echo "    -e confirm_batch=true -e confirm_delete=true"
