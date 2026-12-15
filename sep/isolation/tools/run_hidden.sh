#!/bin/bash
# usage: run_hidden.sh <repo-dir> <suite path relative to <repo>/sep> [args...]   runs one suite with no network and a fake home
# (the repo shows up as /home/vboxuser/toolchain, CipherKey1 read only, nothing else of the real home).
repo=$(realpath "$1"); suite=$2; shift 2
d=$(dirname "$suite"); n=$(basename "$suite")
case $n in *.sh) run=bash;; *) run=python3;; esac
exec timeout "${CK_SUITE_TIMEOUT:-1500}" bwrap --unshare-all --die-with-parent --new-session --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --ro-bind /etc /etc --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --dir /home/vboxuser --bind "$repo" /home/vboxuser/toolchain \
  --ro-bind /home/vboxuser/CipherKey1 /home/vboxuser/CipherKey1 --ro-bind /home/vboxuser/.claude/agents /home/vboxuser/.claude/agents \
  --clearenv --setenv PATH /usr/bin:/bin --setenv HOME /home/vboxuser --setenv LANG C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 \
  --chdir "/home/vboxuser/toolchain/sep/$d" $run "$n" "$@"
