#!/bin/sh
# Installe miroir-code (ou le met à jour). Relançable sans risque.
set -eu
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
    echo "→ Installation de uv (gère Python et les dépendances)"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    PATH="$HOME/.local/bin:$PATH"
    export PATH
fi

echo "→ Installation de miroir-code"
uv tool install --quiet --force --reinstall .

bin="$(uv tool dir --bin)"
"$bin/miroir-code" --version

agent=""
for a in claude codex gemini; do
    if command -v "$a" >/dev/null 2>&1; then agent="$agent $a"; fi
done
if [ -n "$agent" ]; then
    echo "✓ Agents IA trouvés :$agent"
else
    echo "! Aucun agent IA trouvé (claude, codex ou gemini)"
fi

case ":$PATH:" in
    *":$bin:"*) ;;
    *) uv tool update-shell; echo "! Ouvre un nouveau terminal pour avoir la commande" ;;
esac
echo "✓ Prêt. Essaie : miroir-code /chemin/du/projet"
