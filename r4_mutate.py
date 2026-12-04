import runpy
import sys

path, key = sys.argv[1], sys.argv[2]
if not key.startswith("N"):
    runpy.run_path("/home/vboxuser/toolchain/r3_mutate.py", run_name="__main__")
    raise SystemExit(0)

s = open(path).read()


def must(old, new, count=1):
    global s
    assert s.count(old) == count, (key, old[:80], s.count(old))
    s = s.replace(old, new)


def in_span(start_marker, end_marker, fn):
    global s
    a = s.index(start_marker)
    b = s.index(end_marker, a)
    s = s[:a] + fn(s[a:b]) + s[b:]


if key == "N1":
    # T10: the Success branch of publishDecryptionResultAtomically accepts every result.
    must(
        """                        val valid = expectedGeneration == requestGeneration &&
                            currentLockSeq == expectedLockSeq &&
                            currentClearEpoch == expectedClearEpoch &&
                            (!requiresLocalSession || isLocalSessionUnlocked) &&
                            !result.plaintext.isWiped
""",
        """                        val valid = true /* MUTATION N1: publication always accepted */
""",
    )
elif key == "N2":
    # Finding 2: session activation no longer compares the lock sequence or clear epoch.
    must(
        """            if (_vaultLockEventFlow.value != expectedLockSeq ||
                clearEpochSequence.get() != expectedClearEpoch
            ) {
                return null
            }
            activeEncryptionSubkey?.fill(0)""",
        """            /* MUTATION N2: lock sequence and clear epoch no longer compared at activation */
            activeEncryptionSubkey?.fill(0)""",
    )
elif key == "N3":
    # Service test (S6): the panel never reports that the peek was displayed.
    must(
        """                if (peekState.isVisible && buf != null && !buf.isWiped) {
                    onPeekDisplayed()
                }""",
        """                if (peekState.isVisible && buf != null && !buf.isWiped) {
                    // MUTATION N3: onPeekDisplayed() no longer called
                }""",
    )
elif key == "N4":
    # Decrypt milestone: both clear-epoch checks removed from recordImeDecryptPeekCompleted.
    def fn(body):
        assert "currentClearEpochSequence() != expectedClearEpoch" in body
        body = body.replace("currentClearEpochSequence() != expectedClearEpoch", "false /* MUTATION N4 */")
        body = body.replace("currentClearEpochSequence() == expectedClearEpoch", "true /* MUTATION N4 */")
        return body

    in_span("internal suspend fun recordImeDecryptPeekCompleted(", "private fun buildVaultStatusSnapshot(", fn)
else:
    raise SystemExit("unknown " + key)

open(path, "w").write(s)
