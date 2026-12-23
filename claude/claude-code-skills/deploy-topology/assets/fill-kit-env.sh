#!/bin/sh
# Fills the first administrators into the kit's copy of the prod variables file at build time.
# deploy-topology → images.md → Hand-over, item 4. Copied into the project's scripts/ with VAR set to the schema's name.
#
#   scripts/fill-kit-env.sh <kit env file> <repo root>     (release/<version>/<project>.env.example, .)
#
# The value, first non-empty wins: the environment variable $VAR; the $VAR= line of <repo root>/.env.dev.local, with or
# without `export`. Quotes and the spaces around commas are dropped («"a, b"» → «a,b»), in the file also a comment after
# the value. Every item of the list is an address: one @, a dot in the domain, no spaces. No value: the placeholder
# stays, a warn line is printed, exit 0. An error, exit 1, the kit file untouched: an item that is empty or no address,
# | & or a backslash, the variable set twice in .env.dev.local or in the kit file (a commented line is not one).
# Only the kit copy's $VAR= line is replaced, with a comment line under it saying where the list is from
# (deploy_check.py knows both texts); deploy/prod.env.example in git is never touched. The addresses are personal data:
# the script prints how many it wrote and where they came from, never an address.
set -eu
LC_ALL=C
export LC_ALL

VAR=ADMIN_EMAILS

NOTE_DEV="# Администраторы строкой выше: список стенда dev — проверьте"
NOTE_BUILD="# Администраторы строкой выше: список задан при сборке"

kit=$1
root=$2
assignment="^[[:space:]]*(export[[:space:]]+)?$VAR[[:space:]]*="

fail() {
  echo "error: $1" >&2
  exit 1
}

normalise() {
  printf '%s\n' "$1" | sed -e "s/^[[:space:]\"']*//" -e "s/[[:space:]\"']*\$//" -e 's/[[:space:]]*,[[:space:]]*/,/g'
}

once() {
  [ "$(grep -cE "$assignment" "$1" || true)" -le 1 ] || fail "$VAR в $1 задана дважды — оставьте одну строку"
}

[ -f "$kit" ] || fail "нет файла $kit"
once "$kit"

source="$VAR"
value=$(eval "printf '%s' \"\${$VAR:-}\"")
value=$(normalise "$value")
if [ -z "$value" ] && [ -f "$root/.env.dev.local" ]; then
  source=".env.dev.local"
  once "$root/.env.dev.local"
  value=$(grep -E "$assignment" "$root/.env.dev.local" | sed -e 's/^[^=]*=//' -e 's/[[:space:]]#.*$//')
  value=$(normalise "$value")
fi

if [ -z "$value" ]; then
  echo "warn: $VAR не задана — в комплекте остаётся заглушка, адреса впишут при установке (DEPLOY.md, «Первый запуск»)"
  exit 0
fi

case "$value" in
  *'|'*|*'&'*|*'\'*) fail "в $VAR есть | & или обратная косая черта — в комплект не вписано" ;;
esac
[ "$(printf '%s\n' "$value" | wc -l | tr -d ' ')" = 1 ] || fail "в $VAR перевод строки — адреса разделяют запятой"
name="[^@[:space:]\"'<>;]"
label="[^.@[:space:]\"'<>;]"
bad=$(printf '%s\n' "$value" | tr ',' '\n' | grep -nvE "^$name+@$label+(\\.$label+)+\$" | cut -d: -f1 | tr '\n' ' ')
[ -z "$bad" ] || fail "$VAR из $source: № ${bad% } в списке — не адрес или пусто (в адресе один знак «собака» и точка в домене)"

[ "$(grep -c "^$VAR=" "$kit" || true)" = 1 ] || fail "в $kit нет строки $VAR="
note=$NOTE_BUILD
if [ "$source" = ".env.dev.local" ]; then note=$NOTE_DEV; fi
tmp="$kit.tmp"
trap 'rm -f "$tmp"' EXIT
awk -v key="$VAR=" -v line="$VAR=$value" -v note="$note" -v dev="$NOTE_DEV" -v built="$NOTE_BUILD" '
  { cr = ""; if (sub(/\r$/, "")) cr = "\r" }
  $0 == dev || $0 == built { next }
  index($0, key) == 1 { print line cr; print note cr; next }
  { print $0 cr }
' "$kit" > "$tmp"
cat "$tmp" > "$kit"   # into the same file: its mode and owner stay
echo "admins: $(printf '%s\n' "$value" | tr ',' '\n' | grep -c .) from $source"
if [ "$source" = ".env.dev.local" ]; then
  echo "это список стенда dev; для прода задайте \`$VAR=… make build-images\`"
fi
