#!/bin/bash
# Sourced by the jobs/*.sh scripts. Reads the `env:` section of config.yaml (no defaults).
#   cfg KEY   -> prints the value; relative paths are resolved against the project root;
#                exits with "config.yaml: set env.KEY" if it is empty.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cfg() {
    local v
    v=$(awk -v k="$1" '
        /^env:/ {on=1; next}
        on && /^[^[:space:]#]/ {on=0}
        on {
            line=$0; sub(/#.*/, "", line)
            if (match(line, "^[[:space:]]+" k ":")) {
                val=substr(line, RLENGTH+1); gsub(/^[[:space:]]+|[[:space:]]+$/, "", val); gsub(/^["\047]|["\047]$/, "", val)
                print val; exit
            }
        }' "$ROOT/config.yaml")
    if [ -z "$v" ]; then echo "config.yaml: set env.$1 (machine-specific, no default)" >&2; exit 1; fi
    case "$1" in container_*|runai_*) ;; *) [[ "$v" = /* ]] || v="$ROOT/$v" ;; esac
    echo "$v"
}
