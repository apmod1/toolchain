import re
import runpy
import sys

path, key = sys.argv[1], sys.argv[2]
if key in ("F6a",) or not key.startswith("F"):
    runpy.run_path("/home/vboxuser/toolchain/r5_mutate.py", run_name="__main__")
    raise SystemExit(0)
if key in ("F1a", "F1b", "F5a", "F5b", "F6b", "F6c", "F7a", "F9a", "F9b"):
    runpy.run_path("/home/vboxuser/toolchain/r5_mutate.py", run_name="__main__")
    raise SystemExit(0)

s = open(path).read()


def span(start_marker, end_marker):
    a = s.index(start_marker)
    b = s.index(end_marker, a + len(start_marker))
    return a, b


def replace_in_span(start_marker, end_marker, old, new, count=1):
    global s
    a, b = span(start_marker, end_marker)
    body = s[a:b]
    assert body.count(old) == count, (key, old[:70], body.count(old))
    s = s[:a] + body.replace(old, new) + s[b:]


ON_KEY_START = "    fun onKeyCommit(\n        text: String,\n        onBufferLimitExceeded"
ON_KEY_END = "    fun onKeyCommit(text: String, fallbackCommitToHost"

if key in ("F6d", "F6e"):
    # Finding 6: "is a prompt active" is decided before the gate and used inside it.
    replace_in_span(
        ON_KEY_START, ON_KEY_END,
        "        var limitReached = false\n        val jobsToCancel = vaultRepository.withSecurityGate(",
        "        var limitReached = false\n        val promptWasActive = _state.value.isPassphrasePromptActive /* MUTATION F6d */\n"
        "        val jobsToCancel = vaultRepository.withSecurityGate(",
    )
    replace_in_span(ON_KEY_START, ON_KEY_END, "if (!current.isPassphrasePromptActive) {", "if (!promptWasActive) {")
    if key == "F6e":
        # ... and the stale-prompt validation is gone as well.
        replace_in_span(
            ON_KEY_START, ON_KEY_END,
            "} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {",
            "} else if (false /* MUTATION F6e */) {",
        )
elif key == "F8a":
    # Finding 8: the session is checked from a snapshot taken before the gate and not re-checked inside it.
    assert s.count("authorizeAndInvalidateForClearInGate(") == 2, (key, s.count("authorizeAndInvalidateForClearInGate("))
    old_call = "            if (!authorizeAndInvalidateForClearInGate()) {"
    assert s.count(old_call) == 1, (key, "call site", s.count(old_call))
    s = s.replace(
        old_call,
        "            val unlockedBeforeGate = sessionStateFlow.value.isUnlocked /* MUTATION F8a */\n"
        "            if (!authorizeAndInvalidateForClearInGate(unlockedBeforeGate)) {",
    )
    old_sig = "    private fun authorizeAndInvalidateForClearInGate(): Boolean {"
    assert s.count(old_sig) == 1, (key, "signature", s.count(old_sig))
    s = s.replace(old_sig, "    private fun authorizeAndInvalidateForClearInGate(preGateCheck: Boolean): Boolean {")
    replace_in_span(
        "private fun authorizeAndInvalidateForClearInGate(", "private fun isLocalSessionUnlockedPureLocked(",
        "            val (unlockedNow, expiryJobs) = checkLocalSessionUnlockedAndExpireLocked()\n"
        "            jobsToCancel.addAll(expiryJobs)\n"
        "            if (!unlockedNow) return@synchronized false\n",
        "            val unlockedNow = preGateCheck /* MUTATION F8a */\n"
        "            if (!unlockedNow) return@synchronized false\n",
    )
elif key == "F8b":
    # Finding 8: no session check at the gate transition at all.
    replace_in_span(
        "private fun authorizeAndInvalidateForClearInGate(", "private fun isLocalSessionUnlockedPureLocked(",
        "            if (!unlockedNow) return@synchronized false\n",
        "            /* MUTATION F8b: no session check at the transition */\n",
    )
elif key == "F10a":
    # Finding 10: a lock no longer wipes or releases the registered temporary leases.
    old = ("        for (tempLease in activeTemporaryByteLeases) {\n"
           "            tempLease.fill(0)\n"
           "        }\n"
           "        activeTemporaryByteLeases.clear()\n")
    assert s.count(old) == 1, (key, s.count(old))
    s = s.replace(old, "        // MUTATION F10a: registered leases no longer wiped by the lock\n")
elif key == "F10b":
    # Finding 10: encryptText no longer registers its session-key copy as a lease.
    replace_in_span(
        "suspend fun encryptText(", "suspend fun decryptText(",
        "        registerTemporaryByteLease(subkeyCopy)\n",
        "        // MUTATION F10b: session-key copy not registered\n",
    )
elif key == "F10c":
    # Finding 10: decryptWithPassphrase no longer registers the derived keys as leases.
    a, b = span("suspend fun decryptWithPassphrase(", "suspend fun inspectEnvelopeAsync(")
    body = s[a:b]
    body, n = re.subn(
        r"registerTemporaryByteLease\(it\.(masterKey|encryptionSubkey|vaultWrapSubkey)\)",
        "Unit /* MUTATION F10c */",
        body,
    )
    assert n >= 3, (key, n)
    s = s[:a] + body + s[b:]
elif key == "F10d":
    # Finding 10: decryptText leaves its session-key copy behind when it finishes.
    replace_in_span(
        "suspend fun decryptText(", "suspend fun decryptWithPassphrase(",
        "            unregisterAndWipeTemporaryByteLease(subkeyCopy)\n",
        "            // MUTATION F10d: session-key copy not released\n",
    )
elif key == "F10e":
    # Finding 10: releasing a lease no longer zeroes it.
    old = "            bytes.fill(0)\n            val iterator = activeTemporaryByteLeases.iterator()"
    assert s.count(old) == 1, (key, s.count(old))
    s = s.replace(old, "            // MUTATION F10e: lease no longer zeroed on release\n            val iterator = activeTemporaryByteLeases.iterator()")
else:
    raise SystemExit("unknown " + key)

open(path, "w").write(s)
