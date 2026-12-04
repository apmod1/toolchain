import re
obs = {
'ReadOnlyKeyInspectionTest.kt': [
 ("A1 - with no key the getters report", "the three getters' return values, generateKeyCalls, the commit and apply counts, the stored content (both views) and the KeyStore aliases, with no wrapping key"),
 ("A1 - with no key the getters over the real", "the stored content of the real metadata preferences and the getters' return values, with no wrapping key"),
 ("A2 - after deleteKeysExcept", "the same manager's getter return values after the key was deleted, and the counters and stored content around the reads"),
 ("A2 - after discardUnadoptedWrappingKey", "the same manager's getter return values after the key was discarded, and the counters and stored content around the reads"),
 ("A3 - a StrongBox key", "the getters' return values for a present StrongBox key, and that reading changes no counter, stored content or alias"),
 ("A3 - a TEE key", "the getters' return values for a present TEE key, and that reading changes no counter, stored content or alias"),
 ("A3 - a software key", "the getters' return values for a present software key, and that reading changes no counter, stored content or alias"),
 ("A3 - a key whose KeyInfo", "the getters' return values for a present key whose KeyInfo cannot be read, and that reading changes nothing"),
 ("A3 - the stored boolean", "the getters' return values equal the stored boolean and warning, and reading changes nothing"),
 ("A3 - the level is read", "getHardwareBackingLevel follows the level the KeyStore reports at the time of each call"),
 ("A3 - a key without stored metadata", "isUnlockedDeviceRequired is false and the warning is non-null for a key without stored metadata, and nothing is written back"),
 ("A4 - a planted legacy v1 key stays in place after every getter call when there is no current key", "whether the legacy alias is still in the KeyStore after each getter call, and that no current key was generated"),
 ("A4 - a planted legacy v1 key stays in place after every getter call when the current key exists", "whether the legacy alias and the current key are still in the KeyStore after each getter call, and that no key was generated"),
 ("A5 - same process", "the getters' return values in the process that failed to clear the metadata, after the key was discarded"),
 ("A5 - after a restart", "the getters' return values in a restarted process that reads the old metadata from disk, and that reading commits nothing"),
 ("T-fallback", "the warning text of one manager for a key without stored metadata, read with the lock screen on, off and on again"),
 ("T-twomanagers", "the getter return values of one manager right after another manager over the same Context created and deleted the key"),
],
'AdoptionAfterFailedCommitTest.kt': [
 ("G1 - same process", "the commit count and the disk view of the marker after a retry in the process that saw the adoption commit fail"),
 ("G1b - same process", "the commit count and the disk view of the marker after a second manager seals following the first manager's failed adoption commit"),
 ("G2 - after a restart", "whether a restarted process reads the marker as unadopted and whether discard then removes the key that sealed nothing"),
 ("G3 - same process", "whether the key that sealed something survives discard and still unseals, in the same process"),
 ("G3 - after a restart", "whether the key that sealed something survives discard and still unseals, after a restart"),
 ("G5 - same process and after a restart", "the process view (memory cleared) and the disk view (old marker and flag) after a failed clear in discard"),
 ("T-stale-flag 1", "the commit and apply counts of a seal under a key with no marker entry, after a failed adoption commit and a clear in the same process"),
 ("T-stale-flag 2", "the commit and apply counts of a seal under a key with no marker entry, run right after the previous test left a failed adoption behind"),
],
'DiscardNeverForConfiguredVaultTest.kt': [
 ("G4 - unlock, failed unlock", "the number of discardUnadoptedWrappingKey calls that reached the sealer during unlock, failed unlock, rotation and configure on a configured vault"),
 ("G4 - a configured vault whose wrapping key later reads as software", "the same discard-call count when the wrapping key reads as software"),
 ("G4 - a configured vault whose wrapping key later reads as unverifiable", "the same discard-call count when the wrapping key reads as unverifiable"),
],
'RateLimitLastStepGuardTest.kt': [
 ("T-step4 - same process and after a restart - a rate-limit key made", "the commit and apply counts and the stored status preferences when a rate-limit key is made by the last fallback step"),
 ("T-step4 - same process and after a restart - a rate-limit key whose last step", "the failure of prepareRateLimitKey, the absence of any key, and the commit and apply counts and stored preferences"),
],
'KeyInspectionConcurrencyTest.kt': [
 ("B5 - a getter with no wrapping key", "the getter completes with UNKNOWN while a rate-limit key generation is parked"),
 ("B5 - a rate-limit operation does not wait", "prepareRateLimitKey completes and its key exists while a wrapping-key generation is parked"),
 ("T-order - deleteKeysExcept started while a rate-limit", "all three threads finish within the bound (no deadlock) after the gate opens, with deleteKeysExcept started behind a parked rate-limit generation"),
 ("T-order - deleteKeysExcept started while a wrapping-key", "all three threads finish within the bound (no deadlock) after the gate opens, with deleteKeysExcept started behind a parked wrapping-key generation"),
 ("T-order - rate-limit and wrapping-key operations started while", "all three threads finish within the bound (no deadlock) after the gate opens, with the other operations started behind a parked deleteKeysExcept"),
 ("T-order - repeated", "every thread of every round finishes within the bound (no deadlock)"),
],
}
for fn, items in obs.items():
    s=open(fn).read()
    for prefix, text in items:
        pat = re.compile(r'(\n)(    )(@Test\n    fun `' + re.escape(prefix) + r')')
        assert len(pat.findall(s))==1,(fn,prefix,len(pat.findall(s)))
        s = pat.sub(lambda mm: mm.group(1)+"    // Observable: "+text+"\n"+mm.group(2)+mm.group(3), s)
    open(fn,'w').write(s)
