#!/usr/bin/env bash
# Downloads Gradle 9.3.1 from services.gradle.org, verifies the sha256 against the value in TOOLCHAIN.md (the repo's own record of
# the toolchain), unpacks it and prints the path of the gradle launcher on the LAST line of stdout.
# usage: setup_gradle.sh <repo-root> <work-dir>
set -euo pipefail
repo="${1:?repo root}"; work="${2:?work dir}"
ver="9.3.1"
zip="gradle-${ver}-bin.zip"
url="https://services.gradle.org/distributions/${zip}"
# TOOLCHAIN.md: a table row that names the archive and gives "sha256 `<64 hex>`"
want="$(grep -F "gradle-${ver}-bin.zip" "$repo/TOOLCHAIN.md" | grep -o 'sha256 `[0-9a-f]\{64\}`' | head -n1 | grep -o '[0-9a-f]\{64\}' || true)"
if [ -z "$want" ]; then echo "no sha256 for $zip found in TOOLCHAIN.md" >&2; exit 1; fi
mkdir -p "$work"
curl --fail --silent --show-error --location --retry 3 --retry-delay 5 --max-time 300 --output "$work/$zip" "$url" >&2
got="$(sha256sum "$work/$zip" | cut -d' ' -f1)"
echo "expected sha256 (TOOLCHAIN.md): $want" >&2
echo "downloaded sha256             : $got" >&2
if [ "$got" != "$want" ]; then echo "CHECKSUM MISMATCH for $zip" >&2; exit 1; fi
unzip -q "$work/$zip" -d "$work/unpacked"
test -x "$work/unpacked/gradle-${ver}/bin/gradle"
echo "$work/unpacked/gradle-${ver}/bin/gradle"
