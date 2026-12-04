import sys,re
path,key=sys.argv[1],sys.argv[2]
s=open(path).read()
def must(old,new,count=1):
    global s
    assert s.count(old)==count,(key,old[:80],s.count(old))
    s=s.replace(old,new)
def in_span(start_marker,end_marker,fn):
    global s
    a=s.index(start_marker); b=s.index(end_marker,a)
    s=s[:a]+fn(s[a:b])+s[b:]
if key=="M1":
    must('''            // Read-only, and deliberately first: a rejected call must change no state.
            if (!hasConfiguredVaultMaterial(dataStore.data.first())) {
                throw IllegalStateException("No vault is configured — there is nothing to wipe.")
            }
''','            // MUTATION M1: early no-vault rejection removed\n')
elif key=="M2":
    must('.filter { match -> runCatching { isValidEnvelope(match) }.getOrDefault(false) }','.filter { LibsodiumEngine.isEncryptedToken(it) } // MUTATION M2: format-only filter')
elif key=="M3":
    must('    private var promptClearEpoch: Long = -1L\n','    private var promptClearEpoch: Long = -1L\n\n    @Volatile\n    internal var lastSubmissionForTest: PendingPassphraseSubmission? = null // MUTATION M3\n')
elif key in("M4","M9"):
    def fn(body):
        if key=="M4":
            body=body.replace("authMutex.withLock {","run { // MUTATION M4: authMutex dropped").replace("return@withLock","return@run")
        else:
            body=body.replace("currentClearEpochSequence() != expectedClearEpoch","false /* MUTATION M9 */").replace("currentClearEpochSequence() == expectedClearEpoch","true /* MUTATION M9 */")
        return body
    in_span("internal suspend fun recordImeEncryptCompleted(","internal suspend fun recordImeDecryptPeekCompleted(",fn)
elif key=="M5":
    must('        pendingSubmission?.wipe()\n        pendingSubmission = null\n','        // MUTATION M5: gate callback no longer wipes the pending submission\n        pendingSubmission = null\n')
elif key=="M6":
    must('uiState.update { it.copy(peekState = peek) }','uiState.update { it.copy(peekState = peek.copy(promptCloseSequence = 0L)) } // MUTATION M6')
elif key=="M7":
    must('''                            currentClearEpoch == expectedClearEpoch &&
                            (!requiresLocalSession || isLocalSessionUnlocked) &&
                            !result.plaintext.isWiped''','''                            currentClearEpoch == expectedClearEpoch &&
                            /* MUTATION M7: session check removed at publication */
                            !result.plaintext.isWiped''')
elif key=="M8":
    must('enforceSessionExpiry = requiresLocalSession','enforceSessionExpiry = false /* MUTATION M8 */',2)
elif key=="M10":
    must('''                            currentClearEpoch == expectedClearEpoch &&
                            (!requiresLocalSession || isLocalSessionUnlocked) &&
                            !result.plaintext.isWiped''','''                            currentClearEpoch == expectedClearEpoch &&
                            /* MUTATION M10a: session check removed at publication */
                            !result.plaintext.isWiped''')
    must('enforceSessionExpiry = requiresLocalSession','enforceSessionExpiry = false /* MUTATION M10b */',2)
else: raise SystemExit("unknown "+key)
open(path,"w").write(s)
