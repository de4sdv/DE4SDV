#!/usr/bin/env bash
# render_scenes.sh <worktree> <out dir> <width>x<height> <case set>: one render run on the test host.
#
# Checks that the worktree is clean, renders every case of the set through Gradle and Robolectric (RenderRunTest)
# into <out dir>, collects the tool versions there (tools/) and writes one manifest per image and index.json
# (host_render_manifest.py). The last line is always "RENDER_DONE rc=<n>".
#
# Environment: DE4SDV_GRADLE (the Gradle launcher, required), DE4SDV_JDK (the JDK; else JAVA_HOME),
# DE4SDV_GRADLE_OFFLINE=1 (adds --offline), DE4SDV_RENDER_WORK (build and cache folder; default a new folder under
# TMPDIR), DE4SDV_RENDER_SIZE_SOURCE (where the area size comes from; required for any size but the placeholder
# 800x720), DE4SDV_PYTHON (default python3).
# An input outside the repository, for previews only (case set scene-file): DE4SDV_RENDER_SCENE_FILE (its absolute
# path), DE4SDV_RENDER_INPUT_PRODUCER (what made it; required with it). DE4SDV_RENDER_LOOKS (a comma list of
# sceneLook settings) and DE4SDV_RENDER_PALETTES (a comma list of scenePalette settings) filter any case set.
set -uo pipefail
RC=2
trap 'echo "RENDER_DONE rc=$RC"' EXIT
die() { echo "ERROR: $*" >&2; RC=2; exit 2; }

[ $# -eq 4 ] || die "usage: render_scenes.sh <worktree> <out dir> <width>x<height> <case set>"
WT=$1; OUT=$2; SIZE=$3; CASES=$4
HERE=$(cd "$(dirname "$0")/.." && pwd)
[[ $SIZE =~ ^([0-9]+)x([0-9]+)$ ]] || die "the size must read <width>x<height>: $SIZE"
WIDTH=${BASH_REMATCH[1]}; HEIGHT=${BASH_REMATCH[2]}
[[ $CASES =~ ^[a-z][a-z0-9-]*$ ]] || die "the case set must be a plain name: $CASES"

DIRTY=$(git -C "$WT" status --porcelain --untracked-files=all) || die "not a git worktree: $WT"
[ -z "$DIRTY" ] || die "the worktree is not clean; commit first:
$DIRTY"

INPUT_PROPS=(); PRODUCER_ARGS=()
if [ -n "${DE4SDV_RENDER_SCENE_FILE:-}" ]; then
  [[ $DE4SDV_RENDER_SCENE_FILE == /* ]] && [ -f "$DE4SDV_RENDER_SCENE_FILE" ] \
    || die "DE4SDV_RENDER_SCENE_FILE must be the absolute path of a file: $DE4SDV_RENDER_SCENE_FILE"
  [ -n "${DE4SDV_RENDER_INPUT_PRODUCER:-}" ] \
    || die "DE4SDV_RENDER_SCENE_FILE needs DE4SDV_RENDER_INPUT_PRODUCER: what made the scene file"
  INPUT_PROPS+=("-Dde4sdv.render.sceneFile=$DE4SDV_RENDER_SCENE_FILE")
fi
[ -n "${DE4SDV_RENDER_INPUT_PRODUCER:-}" ] && PRODUCER_ARGS=(--input-producer "$DE4SDV_RENDER_INPUT_PRODUCER")
[ -n "${DE4SDV_RENDER_LOOKS+set}" ] && INPUT_PROPS+=("-Dde4sdv.render.looks=$DE4SDV_RENDER_LOOKS")
[ -n "${DE4SDV_RENDER_PALETTES+set}" ] && INPUT_PROPS+=("-Dde4sdv.render.palettes=$DE4SDV_RENDER_PALETTES")

PLACEHOLDER="placeholder: the middle of the renderer's demo plane in the probe session's grab (1920 x 720), not a \
scene area that the model sets"
if [ -n "${DE4SDV_RENDER_SIZE_SOURCE:-}" ]; then
  SIZE_SOURCE=$DE4SDV_RENDER_SIZE_SOURCE
elif [ "$SIZE" = "800x720" ]; then
  SIZE_SOURCE=$PLACEHOLDER
else
  die "no size source named for $SIZE (set DE4SDV_RENDER_SIZE_SOURCE)"
fi

[ -n "${DE4SDV_GRADLE:-}" ] && [ -x "$DE4SDV_GRADLE" ] || die "DE4SDV_GRADLE is not an executable Gradle launcher"
export JAVA_HOME=${DE4SDV_JDK:-${JAVA_HOME:-}}
[ -x "$JAVA_HOME/bin/java" ] || die "no JDK (set DE4SDV_JDK)"
COMMIT=$(git -C "$WT" rev-parse HEAD)
WORK=${DE4SDV_RENDER_WORK:-$(mktemp -d "${TMPDIR:-/tmp}/render-scenes.XXXXXX")}
mkdir -p "$OUT/tools" "$WORK"
[ -z "$(ls -A "$OUT" | grep -v '^tools$')" ] || die "the out dir is not empty: $OUT"

OFFLINE=()
[ "${DE4SDV_GRADLE_OFFLINE:-}" = 1 ] && OFFLINE=(--offline)
PROJECT=$WT/${HERE#"$(git -C "$HERE" rev-parse --show-toplevel)/"}
echo "render $CASES at $COMMIT, ${WIDTH}x${HEIGHT}, into $OUT"
DE4SDV_RENDER_BUILD_DIR=$WORK/build "$DE4SDV_GRADLE" --no-daemon --console=plain \
  --project-cache-dir "$WORK/project-cache" -p "$PROJECT" "${OFFLINE[@]}" \
  "-Dde4sdv.render.out=$OUT" "-Dde4sdv.render.cases=$CASES" "-Dde4sdv.render.widthPx=$WIDTH" \
  "-Dde4sdv.render.heightPx=$HEIGHT" "-Dde4sdv.render.codeCommit=$COMMIT" "${INPUT_PROPS[@]}" \
  writeRenderTools test --tests org.de4sdv.hmidisplay.render.RenderRunTest > "$OUT/tools/gradle-render.log" 2>&1
G=$?
tail -n 20 "$OUT/tools/gradle-render.log"
[ $G -eq 0 ] || { echo "ERROR: the Gradle render failed (rc=$G)" >&2; RC=1; exit 1; }

"$JAVA_HOME/bin/java" -version 2> "$OUT/tools/java-version.txt"
"$DE4SDV_GRADLE" --version --no-daemon > "$OUT/tools/gradle-version.txt" 2>&1
cp /etc/os-release "$OUT/tools/os-release.txt"
uname -sr > "$OUT/tools/uname.txt"
cp "$WORK/build/render-tools.json" "$OUT/tools/render-tools.json"

"${DE4SDV_PYTHON:-python3}" "$PROJECT/host_render_manifest.py" --repo "$WT" --commit "$COMMIT" --render-dir "$OUT" \
  --tools-json "$OUT/tools/render-tools.json" --java-version "$OUT/tools/java-version.txt" \
  --gradle-version "$OUT/tools/gradle-version.txt" --os-release "$OUT/tools/os-release.txt" \
  --kernel "$(cat "$OUT/tools/uname.txt")" --host "$(hostname)" --size-source "$SIZE_SOURCE" "${PRODUCER_ARGS[@]}"
RC=$?
exit $RC
