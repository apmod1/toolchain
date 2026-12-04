#!/usr/bin/env bash
# Recreate ~/toolchain/{jdk,gradle,android} from the pins in TOOLCHAIN.md. Every download is checked against
# its published checksum before use.
# Usage: setup_toolchain.sh [jdk|gradle|cmdline|platform-tools|sdk-packages ...]   (no argument = all, in order)
# Override the target root with TOOLCHAIN_DIR=/some/dir (default: the directory this script is in).
set -euo pipefail
T="${TOOLCHAIN_DIR:-$(cd "$(dirname "$0")" && pwd)}"
DL="${TMPDIR:-/tmp}/toolchain-dl.$$"; mkdir -p "$DL"; trap 'rm -rf "$DL"' EXIT
A="https://dl.google.com/android/repository"

fetch() { # url file algo(sha1|sha256) expected
  curl -fsSL --retry 3 -o "$DL/$2" "$1"
  local got; got=$("${3}sum" "$DL/$2" | cut -d' ' -f1)
  [ "$got" = "$4" ] || { echo "CHECKSUM MISMATCH for $2: got $got expected $4" >&2; exit 1; }
  echo "verified $2"
}
do_jdk() {
  fetch "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz" jdk.tgz sha256 bb8a93f9ae6e7a693b2b721e85dbeff26ae1a77447985a8d7afcdd9c7cf6222e
  mkdir -p "$T/jdk"; tar -xzf "$DL/jdk.tgz" -C "$T/jdk" --strip-components=1
}
do_gradle() {
  fetch "https://services.gradle.org/distributions/gradle-9.3.1-bin.zip" gradle.zip sha256 b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06
  mkdir -p "$T/gradle"; unzip -q -o "$DL/gradle.zip" -d "$T/gradle"
}
do_cmdline() {
  fetch "$A/commandlinetools-linux-16111833_latest.zip" cmdline.zip sha1 e025545c62a8e64c7559119566a569fb1dec5f60
  mkdir -p "$T/android/cmdline-tools"; unzip -q -o "$DL/cmdline.zip" -d "$DL/cmd"
  rm -rf "$T/android/cmdline-tools/latest"; mv "$DL/cmd/cmdline-tools" "$T/android/cmdline-tools/latest"
}
do_platform_tools() {
  fetch "$A/platform-tools_r37.0.3-linux.zip" pt.zip sha1 e1579b288a7ae4e9bc28dedec6a154d78b3c04ed
  mkdir -p "$T/android"; unzip -q -o "$DL/pt.zip" -d "$T/android"
}
do_sdk_packages() { # needs jdk and cmdline first; sdkmanager verifies these downloads itself
  mkdir -p "$T/android/licenses"
  echo 24333f8a63b6825ea9c5514f83c2829b004d1fee > "$T/android/licenses/android-sdk-license"
  JAVA_HOME="$T/jdk" "$T/android/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$T/android" "build-tools;36.0.0" "platforms;android-36.1"
}
steps=("$@"); [ ${#steps[@]} -gt 0 ] || steps=(jdk gradle cmdline platform-tools sdk-packages)
for s in "${steps[@]}"; do case "$s" in
  jdk) do_jdk;; gradle) do_gradle;; cmdline) do_cmdline;; platform-tools) do_platform_tools;; sdk-packages) do_sdk_packages;;
  *) echo "unknown step $s" >&2; exit 2;; esac; done
echo "done: $T"
