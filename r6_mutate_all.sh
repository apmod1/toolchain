#!/bin/bash
# Mutation round for the three new test classes. One production edit per mutation, repeated N times (build cache off),
# then restored and verified (diff -q, git diff, residue grep). A BASE entry first runs the unmutated tree 3 times.
. "$HOME/toolchain/env.sh"
R="$HOME/CipherKey1"
B="$R/app/src/main/java/com/example"
O="$HOME/toolchain/r6_orig"
OUT="$HOME/toolchain/r6_results"
mkdir -p "$O" "$OUT"
FILES=( "crypto/SecureVaultRepository.kt" "ime/EphemeralPeekController.kt" )
cd "$R" || exit 1
if ! git diff --quiet -- app/src/main; then echo "production tree is not clean at start; aborting" > "$OUT/ABORT.txt"; exit 1; fi
for f in "${FILES[@]}"; do cp "$B/$f" "$O/$(basename "$f")"; done
restore() { for f in "${FILES[@]}"; do cp "$O/$(basename "$f")" "$B/$f"; done; }
trap restore EXIT

CLASSES=(StalePromptKeyCommitTest ClearAuthorizationRaceTest TemporaryLeaseScrubTest)

one_run() { # tag
  tag=$1
  rm -rf /tmp/resource-loader* "$R/app/build/test-results"
  args=(); for c in "${CLASSES[@]}"; do args+=(--tests "com.example.$c"); done
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain "${args[@]}" > "$OUT/$tag.log" 2>&1
  echo "EXIT=$?" >> "$OUT/$tag.log"
  mkdir -p "$OUT/$tag.xml"; cp "$R"/app/build/test-results/testDebugUnitTest/TEST-com.example.*.xml "$OUT/$tag.xml/" 2>/dev/null
}

summarize_run() { # tag
  python3 -I - "$1" "$OUT" <<'PY'
import glob, sys, xml.etree.ElementTree as ET
tag, out = sys.argv[1], sys.argv[2]
log = open(out + "/" + tag + ".log").read()
if "COMPILATION ERROR" in log or "\ne: " in log:
    print("INVALID(compile)"); sys.exit()
if "Task :app:testDebugUnitTest FROM-CACHE" in log or "Task :app:testDebugUnitTest UP-TO-DATE" in log:
    print("INVALID(not executed)"); sys.exit()
tot = failed = 0; names = []
for p in sorted(glob.glob(out + "/" + tag + ".xml/*.xml")):
    t = ET.parse(p).getroot()
    tot += int(t.attrib["tests"])
    for tc in t.iter("testcase"):
        if list(tc.findall("failure")) + list(tc.findall("error")):
            failed += 1; names.append(tc.attrib["name"][:70])
print("tests=%d caught_by=%d %s" % (tot, failed, "; ".join(names)))
PY
}

run_key() { # key repeats
  key=$1; n=$2
  : > "$OUT/$key.summary"
  if [ "$key" != "BASE" ]; then
    if ! python3 -I "$HOME/toolchain/r6_mutate.py" "$B/$3" "$key" > "$OUT/$key.apply.txt" 2>&1; then
      echo "MUTATION_APPLY_FAILED" > "$OUT/$key.summary"; restore; return
    fi
  fi
  for i in $(seq 1 "$n"); do
    one_run "${key}_r$i"
    echo "run $i: $(summarize_run "${key}_r$i")" >> "$OUT/$key.summary"
  done
  restore
  for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || echo "RESTORE_DIFFERS $key $f" >> "$OUT/residue.txt"; done
  git diff --quiet -- app/src/main || echo "GIT_DIRTY_AFTER $key" >> "$OUT/residue.txt"
  grep -rn "MUTATION" app/src >> "$OUT/residue.txt" 2>/dev/null
  echo "DONE" >> "$OUT/$key.summary"
}

run_key BASE 3
run_key F6a  2 ime/EphemeralPeekController.kt
run_key F6d  4 ime/EphemeralPeekController.kt
run_key F6e  4 ime/EphemeralPeekController.kt
run_key F8a  4 crypto/SecureVaultRepository.kt
run_key F8b  3 crypto/SecureVaultRepository.kt
run_key F10a 4 crypto/SecureVaultRepository.kt
run_key F10b 4 crypto/SecureVaultRepository.kt
run_key F10c 4 crypto/SecureVaultRepository.kt
run_key F10d 2 crypto/SecureVaultRepository.kt
run_key F10e 2 crypto/SecureVaultRepository.kt

restore
ok=1
for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || ok=0; done
git diff --quiet -- app/src/main || ok=0
if [ $ok = 1 ]; then echo "RESTORED_IDENTICAL" > "$OUT/done.txt"; else echo "RESTORE_DIFFERS" > "$OUT/done.txt"; fi
echo "--- residue grep:" >> "$OUT/done.txt"
grep -rn "MUTATION" app/src >> "$OUT/done.txt" 2>/dev/null
rm -rf /tmp/resource-loader*
echo FINISHED >> "$OUT/done.txt"
