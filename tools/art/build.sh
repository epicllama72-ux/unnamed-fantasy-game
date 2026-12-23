#!/bin/bash
# Rebuild the generated art. Everything, or just the parts you name:
#   tools/art/build.sh                      all of it, in parallel
#   tools/art/build.sh terrain castle       only those
#   tools/art/build.sh village:barn,well    only those village models
# Parts: textures font sky terrain castle village trees hands
set -uo pipefail
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
PYTHON="$(ls "$(dirname "$BLENDER")"/../Resources/*/python/bin/python3.* | head -1)"
LOGS="$(mktemp -d)"
trap 'rm -rf "$LOGS"' EXIT

blend() { # script, then model names
	local script="$1"; shift
	"$BLENDER" --background --factory-startup --python-exit-code 1 --python "tools/art/$script.py" -- "$@"
}

names=() pids=()
start() {
	local label="$1"; shift
	"$@" >"$LOGS/$label" 2>&1 &
	names+=("$label") pids+=($!)
}

[ $# -eq 0 ] && set -- textures font sky terrain castle village trees hands
for part in "$@"; do
	only="${part#*:}"
	case "$part" in
		textures) start textures "$PYTHON" tools/art/textures.py ;;
		font) start font "$PYTHON" tools/art/font.py ;;
		terrain) start terrain "$PYTHON" tools/art/terrain.py ;;
		sky) start sky "$PYTHON" tools/art/sky.py ;;
		castle) start castle blend castle ;;
		village)
			start cottages blend village cottage_a cottage_b cottage_c house_a
			start houses blend village house_b farmhouse barn
			start props blend village abbey bridge fence field_wall haystack well ;;
		trees) start trees blend trees ;;
		hands) start hands blend hands ;;
		village:*|trees:*|hands:*) start "${part%%:*}-$only" blend "${part%%:*}" ${only//,/ } ;;
		*) echo "unknown part: $part" >&2; exit 2 ;;
	esac
done

failed=0
for i in "${!pids[@]}"; do
	if wait "${pids[$i]}"; then
		grep -E "^(built|painted|road)" "$LOGS/${names[$i]}"
	else
		failed=1
		echo "FAILED ${names[$i]}:" >&2
		grep -vE "^$|INFO" "$LOGS/${names[$i]}" | tail -15 >&2
	fi
done
exit $failed
