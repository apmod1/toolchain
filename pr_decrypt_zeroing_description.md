# fix(crypto): decrypt() makes no second plaintext copy; the UTF-8 codec wipes its input on every path

Branch `fix/decrypt-plaintext-copy-zeroing` into `main` (base `5262f1b`, 5 commits). Refs the GitHub issue about an
unzeroed plaintext copy in `LibsodiumEngine.decrypt()` (add the issue number).

## What the issue said, and what the code actually did
The issue says every successful decryption leaves an unzeroed plaintext copy on the heap. That is not what the code
did. Read from the code and checked by tests:

- On success and on malformed UTF-8, `ZeroizableUtf8Codec.decodeUtf8BytesToZeroizableChars` already wiped its input in a
  `finally`, so the `copyOfRange` copy was zeroed. `decrypt()`'s outer `finally` already wiped `decryptedBytes`.
- The codec is in `CryptoModels.kt`. There is no `ZeroizableUtf8Codec.kt`, the file the issue names.

What was real: the copy was a second plaintext array on the heap for no reason (for XChaCha20-Poly1305-IETF the plaintext
length always equals the buffer size), and the codec built its decoder *before* its `try`, so an `Error` thrown there
(for example an out-of-memory error) skipped the wipe of the input.

This PR removes the copy and closes that window. It is a reduction of exposure, not the fix of a leak on the normal
paths.

## Production changes (2 files, +13 / -4)
- `LibsodiumEngine.decrypt()`: decode `decryptedBytes` itself when libsodium reports a length equal to the buffer size;
  copy only when the length is shorter (not expected), and wipe whichever array was decoded in a `finally`.
- `ZeroizableUtf8Codec.decodeUtf8BytesToZeroizableChars`: the decoder is built inside the `try`.

## Tests (25 new)
| Class | Tests | What it pins |
| --- | --- | --- |
| `DecryptPlaintextBufferZeroingTest` | 10 | A libsodium wrapper keeps the output array and a snapshot of what libsodium wrote, so "all zero afterwards" cannot pass vacuously. CK1 and CK2 success, a large payload, NUL characters, malformed UTF-8, an empty payload, eight rounds with distinct buffers, a throw after the tag verified (`IllegalStateException` and `OutOfMemoryError`), and a shorter reported length (a faked libsodium length, not reachable with the real library). Also that the returned salt is a copy. |
| `ZeroizableUtf8CodecWipeTest` | 5 | Eight malformed shapes, exact decoding, NUL characters, empty and large input; the input is wiped in each. |
| `ZeroizableUtf8CodecDecoderFailureTest` | 5 | The `Error`-at-decoder-creation window. No production seam: ASM rewrites the compiled codec class (one call site, asserted to be exactly one) and runs the copy in an isolated class loader. Also checks the char buffer is wiped on success and on malformed input. |
| `DecryptCodecArgumentIdentityTest` | 5 | The array the codec receives is the very array libsodium wrote into (`assertSame`), and a different, wiped one on the short-length path. MockK `mockkObject` on our own `ZeroizableUtf8Codec` only; never `mockkConstructor`, no Android class mocked. |

Honest note on test design: most of the first two classes also pass on the code before this PR, because those paths
already zeroed their buffers. They are regression pins, not tests written failing-first. The ASM and identity tests are
the ones that can tell the new code from the old.

## Mutation checks
One mutant at a time, production restored and compared to HEAD after each local run.

| Mutant | Result |
| --- | --- |
| all three plaintext wipes removed | caught (13 of 15 tests of the first two classes fail) |
| outer `decryptedBytes.fill(0)` removed | caught (throw-after-verify and short-length tests) |
| codec input wipe removed | caught (3 to 4 tests) |
| length condition inverted / short branch ignores the length | caught (short-length test) |
| returned `saltBytes` aliased instead of copied | caught (3 CK2 tests) |
| decoder construction moved back outside the `try` | caught (ASM injected-Error test) |
| char-buffer wipe removed | caught (2 ASM tests) |
| old `copyOfRange` restored, no inner `finally` (mutant G) | caught on CI by exactly the 3 identity tests |
| inner `finally` wipe removed | **survives**: redundant with the outer wipe and the codec, by design |

## CI
This PR adds `.github/workflows/g-identity.yml` (job `identity`: the identity class alone, then the whole unit-test
suite with `--no-build-cache`; job `mutant-g`: applies the old behaviour on the throw-away runner checkout via
`scripts/ci/mutant_g.py` and checks that exactly the three expected tests fail). Why it exists: the author's machine has
about 100 MB of free disk and could not download and compile MockK.

- Run of `5f3c6e6`: `identity` passed (class alone and whole suite, no `LinkageError`, so MockK issue 1188 did not appear
  in that run), and `mutant-g` caught G.
- The first run failed with HTTP 429 from Maven Central fetching Robolectric's ~200 MB SDK 36 jar; `actions/cache` now
  keeps it. That the cache prevents a 429 is not proven: the cold download later succeeded.
- The mutation never reaches the branch: the workflow has no git write, `persist-credentials: false`, `contents: read`,
  and `mutant_g.py apply` refuses to run outside GitHub Actions. Artifacts are kept 7 days.

## Dependencies added (test scope only)
- `org.ow2.asm:asm:9.8`, declared explicitly (already a transitive dependency of Robolectric 4.16.1 at that version, so
  nothing that is resolved changes).
- `io.mockk:mockk:1.14.12`. Resolved and compiled on CI.

## Please decide before merging
1. The workflow has a temporary `push` trigger on this feature branch; narrow or remove it. Keep or drop the workflow
   entirely if you only want the production fix and the local tests.
2. Whether a new test dependency (MockK) is acceptable. Fallback if not: delete `DecryptCodecArgumentIdentityTest`, the
   workflow and `scripts/ci/`, and keep mutant G documented as reading-only. A production seam was deliberately not added.

## Not verified
- The whole suite locally after the identity test was added (the last local full run was 277 tests, 0 failures, before
  MockK); on CI the whole-suite step succeeded but its test counts were not read.
- The CI run of the final commit `3e5157d` (the `GITHUB_ACTIONS` guard and 7-day retention).
- `actionlint` and `zizmor` on the new workflow (the `workflow-security` job runs them on this PR).
- Android lint, a device, a release build, dependency or secret scanning, independent review. No release-readiness claim.
