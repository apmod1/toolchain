#!/bin/bash
# Mutation round against the MERGED tree. One production edit per run, one test class set per run.
# Restores after every run; verifies with diff -q against saved copies, with git, and with a residue grep.
. "$HOME/toolchain/env.sh"
R="$HOME/CipherKey1"
B="$R/app/src/main/java/com/example"
O="$HOME/toolchain/r4_orig"
OUT="$HOME/toolchain/r4_results"
mkdir -p "$O" "$OUT"
FILES=( "crypto/SecureVaultRepository.kt" "ime/EphemeralPeekController.kt" "ui/screens/PlaygroundScreen.kt" "ime/CipherKeyImeService.kt" "ime/ImeKeyboardUi.kt" )
cd "$R" || exit 1
if ! git diff --quiet -- app/src/main; then
  echo "production tree is not clean at start; aborting" > "$OUT/ABORT.txt"
  exit 1
fi
for f in "${FILES[@]}"; do cp "$B/$f" "$O/$(basename "$f")"; done
restore() { for f in "${FILES[@]}"; do cp "$O/$(basename "$f")" "$B/$f"; done; }
trap restore EXIT

summarize() { # key
  python3 -I - "$1" "$OUT" <<'PY'
import glob, sys, xml.etree.ElementTree as ET
key, out = sys.argv[1], sys.argv[2]
lines = []
for p in sorted(glob.glob(out + "/" + key + ".*.xml")):
    t = ET.parse(p).getroot()
    a = t.attrib
    lines.append("%s tests=%s failures=%s errors=%s" % (a["name"].split(".")[-1], a["tests"], a["failures"], a["errors"]))
    for tc in t.iter("testcase"):
        for x in list(tc.findall("failure")) + list(tc.findall("error")):
            lines.append("   CAUGHT BY: " + tc.attrib["name"][:110] + " :: " + (x.attrib.get("message") or "")[:120].replace("\n", " "))
open(out + "/" + key + ".summary", "w").write("\n".join(lines) + "\n")
PY
}

run() { # key relative-file class...
  key=$1; rel=$2; shift 2
  rm -rf /tmp/resource-loader*
  if ! python3 -I "$HOME/toolchain/r4_mutate.py" "$B/$rel" "$key" > "$OUT/$key.apply.txt" 2>&1; then
    echo "MUTATION_APPLY_FAILED" > "$OUT/$key.summary"; restore; return
  fi
  args=()
  for c in "$@"; do args+=(--tests "com.example.$c"); done
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain "${args[@]}" > "$OUT/$key.log" 2>&1
  echo "EXIT=$?" >> "$OUT/$key.log"
  for c in "$@"; do cp "$R/app/build/test-results/testDebugUnitTest/TEST-com.example.$c.xml" "$OUT/$key.$c.xml" 2>/dev/null; done
  if grep -q "COMPILATION ERROR\|^e: " "$OUT/$key.log"; then
    echo "INVALID: mutated production code did not compile" > "$OUT/$key.summary"
  else
    summarize "$key"
  fi
  restore
  # residue check after every single mutation
  for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || echo "RESTORE_DIFFERS $key $f" >> "$OUT/residue.txt"; done
  git diff --quiet -- app/src/main || echo "GIT_DIRTY_AFTER $key" >> "$OUT/residue.txt"
  grep -rn "MUTATION" app/src >> "$OUT/residue.txt" 2>/dev/null
}

run M1  crypto/SecureVaultRepository.kt   ClearVaultAtomicityTest
run M2  ui/screens/PlaygroundScreen.kt    PlaygroundClipboardTest
run M3  ime/EphemeralPeekController.kt    ProductionSourceHygieneTest
run M4  crypto/SecureVaultRepository.kt   InFlightInvalidationTest
run M5  ime/EphemeralPeekController.kt    InFlightInvalidationTest
run M6  ime/CipherKeyImeService.kt        CipherKeyImeServiceTest
run M7  ime/EphemeralPeekController.kt    InFlightInvalidationTest
run M8  ime/EphemeralPeekController.kt    InFlightInvalidationTest
run M9  crypto/SecureVaultRepository.kt   InFlightInvalidationTest
run M10 ime/EphemeralPeekController.kt    InFlightInvalidationTest
run N1  ime/EphemeralPeekController.kt    SecurityAuditRegressionTest
run N2  crypto/SecureVaultRepository.kt   SecurityAuditRegressionTest
run N3  ime/ImeKeyboardUi.kt              CipherKeyImeServiceTest
run N4  crypto/SecureVaultRepository.kt   SecurityAuditRegressionTest InFlightInvalidationTest CipherKeyImeServiceTest

restore
ok=1
for f in "${FILES[@]}"; do diff -q "$O/$(basename "$f")" "$B/$f" >/dev/null || ok=0; done
git diff --quiet -- app/src/main || ok=0
if [ $ok = 1 ]; then echo "RESTORED_IDENTICAL" > "$OUT/done.txt"; else echo "RESTORE_DIFFERS" > "$OUT/done.txt"; fi
echo "--- residue grep:" >> "$OUT/done.txt"
grep -rn "MUTATION" app/src >> "$OUT/done.txt" 2>/dev/null
rm -rf /tmp/resource-loader*
echo FINISHED >> "$OUT/done.txt"
