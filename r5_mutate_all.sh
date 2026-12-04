#!/bin/bash
# Second mutation round on the merged tree: the audit-finding tests that first ran after the merge repairs.
# One production edit per run. Restores after every run; verifies with diff -q, git, and a residue grep.
. "$HOME/toolchain/env.sh"
R="$HOME/CipherKey1"
B="$R/app/src/main/java/com/example"
O="$HOME/toolchain/r5_orig"
OUT="$HOME/toolchain/r5_results"
mkdir -p "$O" "$OUT"
FILES=( "crypto/SecureVaultRepository.kt" "crypto/StrongBoxKeyStoreManager.kt" "ime/EphemeralPeekController.kt" "ui/screens/PlaygroundScreen.kt" "ime/CipherKeyImeService.kt" "ime/ImeKeyboardUi.kt" )
cd "$R" || exit 1
if ! git diff --quiet -- app/src/main; then
  echo "production tree is not clean at start; aborting" > "$OUT/ABORT.txt"
  exit 1
fi
for f in "${FILES[@]}"; do cp "$B/$f" "$O/$(basename "$f")"; done
restore() { for f in "${FILES[@]}"; do cp "$O/$(basename "$f")" "$B/$f"; done; }
trap restore EXIT

summarize() { # tag
  python3 -I - "$1" "$OUT" <<'PY'
import glob, sys, xml.etree.ElementTree as ET
tag, out = sys.argv[1], sys.argv[2]
lines = []
total = failed = 0
for p in sorted(glob.glob(out + "/" + tag + ".*.xml")):
    t = ET.parse(p).getroot()
    a = t.attrib
    total += int(a["tests"]); failed += int(a["failures"]) + int(a["errors"])
    lines.append("%s tests=%s failures=%s errors=%s" % (a["name"].split(".")[-1], a["tests"], a["failures"], a["errors"]))
    for tc in t.iter("testcase"):
        for x in list(tc.findall("failure")) + list(tc.findall("error")):
            lines.append("   CAUGHT BY: " + tc.attrib["name"][:110] + " :: " + (x.attrib.get("message") or "")[:120].replace("\n", " "))
lines.append("TOTAL tests=%d failed=%d" % (total, failed))
open(out + "/" + tag + ".summary", "w").write("\n".join(lines) + "\n")
PY
}

run() { # tag mutatorKey relative-file class...   (class ALL = whole suite)
  tag=$1; key=$2; rel=$3; shift 3
  rm -rf /tmp/resource-loader*
  rm -rf "$R/app/build/test-results"
  if ! python3 -I "$HOME/toolchain/r5_mutate.py" "$B/$rel" "$key" > "$OUT/$tag.apply.txt" 2>&1; then
    echo "MUTATION_APPLY_FAILED" > "$OUT/$tag.summary"; restore; return
  fi
  args=()
  if [ "$1" != "ALL" ]; then for c in "$@"; do args+=(--tests "com.example.$c"); done; fi
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain "${args[@]}" > "$OUT/$tag.log" 2>&1
  echo "EXIT=$?" >> "$OUT/$tag.log"
  for p in "$R"/app/build/test-results/testDebugUnitTest/TEST-com.example.*.xml; do
    c=$(basename "$p" .xml); c=${c#TEST-com.example.}
    cp "$p" "$OUT/$tag.$c.xml"
  done
  if grep -q "COMPILATION ERROR\|^e: " "$OUT/$tag.log"; then
    echo "INVALID: mutated production code did not compile" > "$OUT/$tag.summary"
  elif grep -qE "Task :app:testDebugUnitTest (FROM-CACHE|UP-TO-DATE)" "$OUT/$tag.log"; then
    echo "INVALID: test task was not executed (cache)" > "$OUT/$tag.summary"
  else
    summarize "$tag"
  fi
  restore
  for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || echo "RESTORE_DIFFERS $tag $f" >> "$OUT/residue.txt"; done
  git diff --quiet -- app/src/main || echo "GIT_DIRTY_AFTER $tag" >> "$OUT/residue.txt"
  grep -rn "MUTATION" app/src >> "$OUT/residue.txt" 2>/dev/null
}

AUDIT=SecurityAuditRegressionTest
run F1a F1a crypto/StrongBoxKeyStoreManager.kt $AUDIT ClearVaultAtomicityTest HardwareVaultSealerContractTest
run F1b F1b crypto/StrongBoxKeyStoreManager.kt $AUDIT ClearVaultAtomicityTest HardwareVaultSealerContractTest
run F5a F5a ime/EphemeralPeekController.kt     $AUDIT CipherKeyImeServiceTest
run F5b F5b ime/EphemeralPeekController.kt     $AUDIT CipherKeyImeServiceTest
run F6a F6a ime/EphemeralPeekController.kt     $AUDIT CipherKeyImeServiceTest
run F6b F6b ime/EphemeralPeekController.kt     $AUDIT CipherKeyImeServiceTest
run F6c F6c ime/EphemeralPeekController.kt     $AUDIT CipherKeyImeServiceTest
run F7a F7a crypto/SecureVaultRepository.kt    $AUDIT UltraSecureDecryptionTest
run F9a F9a crypto/StrongBoxKeyStoreManager.kt $AUDIT HardwareVaultSealerContractTest
run F9b F9b crypto/StrongBoxKeyStoreManager.kt $AUDIT HardwareVaultSealerContractTest
run N2all N2 crypto/SecureVaultRepository.kt   ALL

restore
ok=1
for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || ok=0; done
git diff --quiet -- app/src/main || ok=0
if [ $ok = 1 ]; then echo "RESTORED_IDENTICAL" > "$OUT/done.txt"; else echo "RESTORE_DIFFERS" > "$OUT/done.txt"; fi
echo "--- residue grep:" >> "$OUT/done.txt"
grep -rn "MUTATION" app/src >> "$OUT/done.txt" 2>/dev/null
rm -rf /tmp/resource-loader*
echo FINISHED >> "$OUT/done.txt"
