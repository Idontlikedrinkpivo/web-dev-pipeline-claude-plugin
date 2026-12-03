#!/bin/sh
# Fills the first administrators into the kit's copy of the prod variables file at build time.
# deploy-topology → images.md → Hand-over, item 4. Copied into the project's scripts/ with VAR set to the schema's name.
#
#   scripts/fill-kit-env.sh <kit env file> <repo root>     (release/<version>/<project>.env.example, .)
#
# The value, first non-empty wins: the environment variable $VAR; the $VAR= line of <repo root>/.env.dev.local.
# Quotes and the spaces around commas are dropped («"a, b"» → «a,b»). No value: the placeholder stays, a warn line is
# printed, exit 0. A value with | & or a backslash: an error, exit 1. Only the kit copy's uncommented $VAR= line is
# replaced; deploy/prod.env.example in git is never touched. The addresses are personal data: the script prints how
# many it wrote and where they came from, never an address.
set -eu

VAR=ADMIN_EMAILS

kit=$1
root=$2

normalise() {
  printf '%s\n' "$1" | sed -e "s/^[[:space:]\"']*//" -e "s/[[:space:]\"']*\$//" -e 's/[[:space:]]*,[[:space:]]*/,/g'
}

source="$VAR"
value=$(eval "printf '%s' \"\${$VAR:-}\"")
value=$(normalise "$value")
if [ -z "$value" ] && [ -f "$root/.env.dev.local" ]; then
  source=".env.dev.local"
  value=$(sed -n "/^$VAR=/{s/^$VAR=//;p;q;}" "$root/.env.dev.local")
  value=$(normalise "$value")
fi

if [ -z "$value" ]; then
  echo "warn: $VAR not set — the kit keeps the placeholder; the operators fill it in (DEPLOY.md, «Первый запуск»)"
  exit 0
fi

case "$value" in
  *'|'*|*'&'*|*'\'*)
    echo "error: $VAR contains | & or a backslash; not written into the kit" >&2
    exit 1
    ;;
esac

grep -q "^$VAR=" "$kit" || { echo "error: no $VAR= line in $kit" >&2; exit 1; }
tmp="$kit.tmp"
sed "s|^$VAR=.*|$VAR=$value|" "$kit" > "$tmp"
mv "$tmp" "$kit"
echo "admins: $(printf '%s\n' "$value" | tr ',' '\n' | grep -c .) from $source"
if [ "$source" = ".env.dev.local" ]; then
  echo "это список стенда dev; для прода задайте \`$VAR=… make build-images\`"
fi
