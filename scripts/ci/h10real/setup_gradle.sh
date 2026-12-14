#!/usr/bin/env bash
# Downloads Gradle 9.3.1 from services.gradle.org, compares the sha256 with the value written below (the coordinator checked it against the
# file Gradle publishes), unpacks it and prints the path of the gradle launcher on the LAST line of stdout.
# usage: setup_gradle.sh <work-dir>
set -euo pipefail
work="${1:?work dir}"
ver="9.3.1"
want="b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06"
zip="gradle-${ver}-bin.zip"
url="https://services.gradle.org/distributions/${zip}"
mkdir -p "$work"
curl --fail --silent --show-error --location --retry 3 --retry-delay 5 --max-time 300 --output "$work/$zip" "$url" >&2
got="$(sha256sum "$work/$zip" | cut -d' ' -f1)"
echo "expected sha256: $want" >&2
echo "downloaded     : $got" >&2
if [ "$got" != "$want" ]; then echo "CHECKSUM MISMATCH for $zip" >&2; exit 1; fi
unzip -q "$work/$zip" -d "$work/unpacked"
test -x "$work/unpacked/gradle-${ver}/bin/gradle"
echo "$work/unpacked/gradle-${ver}/bin/gradle"
