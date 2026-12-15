#!/bin/bash
# usage: run_hidden_env.sh <repo-dir> <suite path relative to <repo>/sep> [args...]
# Like run_hidden.sh (no network, fake home) plus SEP_UNDER_TEST (the repo's sep) and SEP_BASELINE (the pre-H10 export 89e7887) for the
# test_h10_* suites. The repo shows up as /home/vboxuser/toolchain, the baseline as /home/vboxuser/pre.
repo=$(realpath "$1"); suite=$2; shift 2
d=$(dirname "$suite"); n=$(basename "$suite")
case $n in *.sh) run=bash;; *) run=python3;; esac
exec timeout "${CK_SUITE_TIMEOUT:-1500}" bwrap --unshare-all --die-with-parent --new-session --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --ro-bind /etc /etc --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --dir /home/vboxuser --bind "$repo" /home/vboxuser/toolchain \
  --ro-bind /home/vboxuser/ck-h10-round3/exec/pre-h10 /home/vboxuser/pre \
  --ro-bind /home/vboxuser/CipherKey1 /home/vboxuser/CipherKey1 --ro-bind /home/vboxuser/.claude/agents /home/vboxuser/.claude/agents \
  --clearenv --setenv PATH /usr/bin:/bin --setenv HOME /home/vboxuser --setenv LANG C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 \
  --setenv SEP_UNDER_TEST /home/vboxuser/toolchain/sep --setenv SEP_BASELINE /home/vboxuser/pre/sep \
  --chdir "/home/vboxuser/toolchain/sep/$d" $run "$n" "$@"
