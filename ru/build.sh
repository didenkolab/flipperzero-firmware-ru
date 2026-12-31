#!/usr/bin/env bash
# Run only against an expendable, clean checkout of a published upstream tag.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
source_tree=$(cd "${1:?upstream directory required}" && pwd -P)
tag=${2:?release tag required}
mkdir -p "${3:?output directory required}"
out=$(cd "$3" && pwd -P)
[[ "$tag" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$source_tree" != "$(dirname "$here")" && "$out" != "$source_tree" ]]
revision=$(git -C "$here" rev-parse HEAD)
cd "$source_tree"
commit=$(git rev-parse HEAD)
[[ "$commit" == "$(git rev-parse --verify "refs/tags/$tag^{commit}")" ]]
[[ -z "$(git status --porcelain)" ]] || { echo "Use a clean upstream checkout." >&2; exit 1; }
git submodule status --recursive > "$out/submodules.txt"
if grep -qE '^[-+U]' "$out/submodules.txt"; then
    echo "Missing or unexpected submodule revision." >&2
    exit 1
fi

export FBT_NO_SYNC=1 DIST_SUFFIX="$tag-ru" WORKFLOW_BRANCH_OR_TAG="$tag-ru"
export PYTHONDONTWRITEBYTECODE=1
python3 "$here/test_catalog.py"
python3 "$here/localize.py" --report "$out/translation.json"
python3 "$here/fonts/test_fonts.py"
python3 "$here/labels.py"
git diff --check
./fbt -j"${FBT_JOBS:-4}" TARGET_HW=7 DEBUG=0 COMPACT=1 updater_package

# The linker counts the Core2 radio region as free. Use the vendor's measurement.
(
    set +u
    set --
    # shellcheck source=/dev/null
    source scripts/toolchain/fbtenv.sh
    GITHUB_OUTPUT="$out/size.txt" python3 scripts/fwsize.py free build/f7-firmware-C/firmware.elf
)
free=$(sed -n 's/^free_flash=//p' "$out/size.txt")
if ! [[ "$free" =~ ^[0-9]+$ ]] || (( free < 8192 )); then
    echo "Insufficient flash: $free" >&2
    exit 1
fi

package="flipper-z-f7-update-$DIST_SUFFIX.tgz"
python3 "$here/verify.py" "dist/f7-C/$package" --version "$tag-ru" --built
printf 'flipperdevices/flipperzero-firmware %s %s\ndidenkolab/flipperzero-firmware-ru %s\n' \
    "$tag" "$commit" "$revision" > "$out/source.txt"
cp "dist/f7-C/$package" "$out/"
(cd "$out" && shasum -a 256 "$package" > SHA256SUMS && shasum -a 256 -c SHA256SUMS)
