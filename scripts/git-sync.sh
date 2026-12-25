#!/usr/bin/env bash
set -euo pipefail

# Sincroniza cambios de la lección/acción al remoto (commit + pull --rebase + push).
# Uso:
#   bash scripts/git-sync.sh "mensaje de commit" <archivo1> [archivo2 ...]
#
# Importante:
# - Añade SOLO los archivos indicados (no usa `git add .`).
# - Si falla, NO borra trabajo: revisa el error y ejecuta `git status`.

if [ "$#" -lt 2 ]; then
  echo "Uso: bash scripts/git-sync.sh \"mensaje de commit\" <archivo1> [archivo2 ...]" >&2
  exit 2
fi

MSG="$1"
shift

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$REPO_ROOT" ]; then
  echo "Error: no estás dentro de un repositorio git." >&2
  exit 1
fi
cd "$REPO_ROOT"

echo "==> Estado antes"
git status --short || true

echo "==> Agregando archivos indicados"
for f in "$@"; do
  if [ ! -e "$f" ]; then
    echo "Advertencia: no existe: $f" >&2
  fi
  git add -- "$f"
done

if git diff --cached --quiet; then
  echo "No hay cambios staged para commitear. Nada que hacer."
  echo "==> Estado final"
  git status --short || true
  exit 0
fi

echo "==> Commit"
git commit -m "$MSG"

echo "==> Pull --rebase origin main"
git pull --rebase origin main

echo "==> Push"
if git rev-parse --abbrev-ref --symbolic-full-name @{u} >/dev/null 2>&1; then
  git push
else
  git push -u origin main
fi

echo "==> Sincronizado. Estado final:"
git status --short || true
