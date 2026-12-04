import runpy
import sys

path, key = sys.argv[1], sys.argv[2]
if not key.startswith("F"):
    runpy.run_path("/home/vboxuser/toolchain/r4_mutate.py", run_name="__main__")
    raise SystemExit(0)

s = open(path).read()


def in_span(start_marker, end_marker, old, new, count=1):
    """Replace old with new, but only inside the span [start_marker, end_marker)."""
    global s
    a = s.index(start_marker)
    b = s.index(end_marker, a + len(start_marker))
    body = s[a:b]
    assert body.count(old) == count, (key, old[:80], body.count(old))
    s = s[:a] + body.replace(old, new) + s[b:]


if key == "F1a":
    # Finding 1: verified deletion no longer checks that the alias is really gone.
    in_span(
        "private fun deleteAliasVerified(", "override fun getHardwareBackingLevel(",
        """        if (keyStore.containsAlias(alias)) {
            throw IllegalStateException("KeyStore alias '$alias' remained present after deleteEntry()")
        }
""",
        "        // MUTATION F1a: post-delete absence check removed\n",
    )
elif key == "F1b":
    # Finding 1: deleteRateLimitBucketKeys swallows deletion failures again.
    a = s.index("override fun deleteRateLimitBucketKeys(")
    b = s.index("\n    override fun ", a + 10)
    body = s[a:b]
    assert body.count("if (failures.isNotEmpty()) {") == 1, (key, body.count("if (failures.isNotEmpty()) {"))
    s = s[:a] + body.replace("if (failures.isNotEmpty()) {", "if (false /* MUTATION F1b */) {") + s[b:]
elif key == "F5a":
    # Finding 5: a failed decrypt-milestone write is no longer reported through onError.
    in_span(
        "fun onPeekPanelDisplayed(", "private fun publishDecryptionResultAtomically(",
        "                onError?.invoke(msg)\n",
        "                // MUTATION F5a: onError no longer invoked\n",
    )
elif key == "F5b":
    # Finding 5: a failed decrypt-milestone write no longer sets the error banner.
    in_span(
        "fun onPeekPanelDisplayed(", "private fun publishDecryptionResultAtomically(",
        "                        _state.update { it.copy(errorBanner = msg) }\n",
        "                        // MUTATION F5b: banner no longer set\n",
    )
elif key in ("F6a", "F6b", "F6c"):
    start = "    fun onKeyCommit(\n        text: String,\n        onBufferLimitExceeded"
    end = "    fun onKeyCommit(text: String, fallbackCommitToHost"
    if key in ("F6a", "F6c"):
        # stale-prompt validation (lock sequence and clear epoch) removed
        in_span(start, end,
                "} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {",
                "} else if (false /* MUTATION F6a */) {")
    if key in ("F6b", "F6c"):
        # the "prompt is no longer active, send the key to the host" branch removed
        in_span(start, end,
                "if (!current.isPassphrasePromptActive) {",
                "if (false /* MUTATION F6b */) {")
elif key == "F7a":
    # Finding 7: the boot-ID comparison never reports a changed boot.
    in_span(
        "private fun computeRemainingLockoutMillis(", "private fun hasConfiguredVaultMaterial(",
        "state.lockoutBootId != activeBoot", "false /* MUTATION F7a */",
    )
elif key == "F9a":
    # Finding 9: no software-backed warning is ever produced.
    in_span(
        "override fun getKeyProtectionWarning(", "override fun seal(",
        "return if (level == HardwareBackingLevel.SOFTWARE) {",
        "return if (false /* MUTATION F9a */) {",
    )
elif key == "F9b":
    # Finding 9: the backing level inspection never reports SOFTWARE.
    a = s.index("private fun inspectKeyBackingLevel(")
    b = s.index("private fun deleteAliasVerified(", a)
    body = s[a:b]
    n = body.count("HardwareBackingLevel.SOFTWARE")
    assert n >= 2, (key, n)
    s = s[:a] + body.replace("HardwareBackingLevel.SOFTWARE", "HardwareBackingLevel.TRUSTED_ENVIRONMENT /* MUTATION F9b */") + s[b:]
else:
    raise SystemExit("unknown " + key)

open(path, "w").write(s)
