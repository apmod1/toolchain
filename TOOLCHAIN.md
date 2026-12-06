# Toolchain pins

`android/`, `jdk/` and `gradle/` are not in git (see `.gitignore`). This file records exactly what was installed
on the original machine (x86_64 Linux, checked 2026-12-04) so it can be recreated. `setup_toolchain.sh` does it
and verifies every download against the checksums below.

| Component | Version | Archive | Checksum (published by the vendor) |
|---|---|---|---|
| JDK (Eclipse Temurin) | 21.0.13.1+2 LTS | `OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz` from https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/ | sha256 `bb8a93f9ae6e7a693b2b721e85dbeff26ae1a77447985a8d7afcdd9c7cf6222e` |
| Gradle | 9.3.1 | https://services.gradle.org/distributions/gradle-9.3.1-bin.zip | sha256 `b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06` |
| Android cmdline-tools | 23.0 (`cmdline-tools;23.0`) | https://dl.google.com/android/repository/commandlinetools-linux-16111833_latest.zip | sha1 `e025545c62a8e64c7559119566a569fb1dec5f60` |
| Android platform-tools | 37.0.3 | https://dl.google.com/android/repository/platform-tools_r37.0.3-linux.zip | sha1 `e1579b288a7ae4e9bc28dedec6a154d78b3c04ed` |
| Android build-tools | 36.0.0 | https://dl.google.com/android/repository/build-tools_r36_linux.zip | sha1 `b0b6376977657e8ad9b969bacf4093601da2c6fb` |
| Android platform | `android-36.1` (API 36.1, rev 1) | https://dl.google.com/android/repository/platform-36.1_r01.zip | sha1 `f87dc23b7ddba6934908da6cfb58fd5b258077ce` |

The Android checksums come from Google's `repository2-3.xml`; the JDK and Gradle ones from the Adoptium API and
services.gradle.org. They are not hashes of the installed files: the original archives were no longer on disk, and
the disk had been corrupting files, so local file hashes would not have been trustworthy.

## Layout expected by `env.sh`
- `~/toolchain/jdk` is the JDK, with `bin/java` directly under it (tarball extracted with `--strip-components=1`).
- `~/toolchain/gradle/gradle-9.3.1/bin/gradle`
- `~/toolchain/android/{cmdline-tools/latest,platform-tools,build-tools/36.0.0,platforms/android-36.1,licenses}`
- `GRADLE_USER_HOME` in `env.sh` is `/media/temp_storage/gradle-home-owner` (mode 700, owner only; never shared with
  `ckrunner`). The separated user's own Gradle home is `/media/temp_storage/strongbox-build/gradle-home`, set inside
  `ck-run-gradle`. Both are on a separate disk (`/dev/sdb`, ext4; 8 GB or
  more is the target, the replacement disk is 5.9 GB, and the runner's Gradle cache alone is about 1.6 GB plus about 1.6 GB for the owner's) mounted at exactly `/media/temp_storage`. Layout: the mount point is
  `vboxuser:ckbuild` mode 755 (no group write: with group write, `ckrunner` could rename `gradle-home-owner` or `owner-build` and put its own in their place); `strongbox-build/gradle-home` is `root:ckbuild` 3775 (see item A3 in `sep/docs/REVIEW_AND_STATUS.md`); `strongbox-build/{ck-run,ck-home,android-user,tmp,results,out}` are
  `ckbuild` group-writable with setgid; `strongbox-build` itself is `vboxuser:ckbuild` mode 3775 (setgid plus sticky, so `ckrunner` cannot delete or rename the root-owned `redirect-build.init.gradle` or anything else it does not own); the owner's own build outputs live in `/media/temp_storage/owner-build/{out,tmp,src}` (mode 700) and owner-run Gradle uses `~/toolchain/owner-build.init.gradle`, never `redirect-build.init.gradle`;
  `/media/temp_storage/cktools` is a symlink to `/opt/cktools` (the root-owned toolchain copy the `ck-run-gradle`
  wrapper uses). The exact sudo steps are in `~/SESSION_HANDOFF_AGENT_BUILDING.md` ("Rebuilding the build disk", section 7) and `sep/ckrunner/SETUP.md`.
  The runner's build area is `/media/temp_storage/strongbox-build`. On another machine, mount a disk there or edit
  those defaults (`env.sh`, `sb_*.sh`, `sep/runner/ck_run.py` via `CK_RUN_M`, `sep/verify_storage.py`). The Gradle
  cache is not backed up and is rebuilt on the first build.
- The Android SDK licence acceptance is the file `android/licenses/android-sdk-license` containing the single line
  `24333f8a63b6825ea9c5514f83c2829b004d1fee`. The setup script writes it. Run `sdkmanager --licenses` yourself
  if you do not want to accept the terms that way.
- The original box had about 5 GB of free RAM, hence `GRADLE_OPTS=-Dorg.gradle.jvmargs=-Xmx2560m` in `env.sh`.

## Rebuild
    ~/toolchain/setup_toolchain.sh            # everything
    ~/toolchain/setup_toolchain.sh jdk        # or any of: jdk gradle cmdline platform-tools sdk-packages
    . ~/toolchain/env.sh && java -version && gradle --version && adb version

Expected: `openjdk 21.0.13.1`, Gradle 9.3.1, `Android Debug Bridge version 1.0.41 / Version 37.0.3`.
Not covered: the Gradle cache, the libsodium build and any emulator images.
`setup_toolchain.sh` was syntax-checked but has not been run end to end.
