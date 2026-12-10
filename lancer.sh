#!/bin/bash
# macOS et Linux : bash lancer.sh
cd "$(dirname "$0")" || exit 1
if [ ! -d .venv ]; then
  echo "Première installation, une minute..."
  python3 -m venv .venv || { echo "Python 3 est introuvable : python.org"; exit 1; }
  .venv/bin/python -m pip install -q -r requirements.txt || exit 1
  read -r -p "Installer aussi les modèles photo, audio et OCR ? C'est long. (O/N) " ia
  case "$ia" in [oO]*) .venv/bin/python -m pip install -r requirements-ia.txt ;; esac
fi
echo "Ouvrez http://127.0.0.1:8000"
.venv/bin/python -m uvicorn backend.main:app
