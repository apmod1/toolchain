/*
 * ck_grants.h - DEFAULT grant table for ck-testjvm (O3 spec rev. 4, 2.2a, 2.3).
 *
 * *** EVERY PATH BELOW IS A PLACEHOLDER. ***
 * The production grant table is NOT approved (spec status block). Runner
 * paths are not final, rows D and P are unreconciled, the readlink -f check
 * on the runner layout has not been done, and the Gradle dist hash is unknown.
 * Nothing here is a decision. Review is required before installation.
 *
 * Contract (2.2a): CK_JAVA_PATH (string), CK_MIN_ABI (number), and the brace
 * initializers CK_RX, CK_RO, CK_RW, CK_NEVER_C, CK_NEVER_S, each a list of
 * string literals ended by 0. An empty list is { 0 }.
 */
#ifndef CK_GRANTS_H
#define CK_GRANTS_H

#define CK_BUILD  "/media/temp_storage/strongbox-build"
#define CK_GHOME  CK_BUILD "/gradle-home"
#define CK_OUT    CK_BUILD "/out/app"
#define CK_JDK    "/opt/cktools/jdk"

#define CK_MIN_ABI 6 /* production value; review item */

#define CK_JAVA_PATH CK_JDK "/bin/java"

/* Execute + read. CK_JAVA_PATH must be covered by one of these. */
#define CK_RX { \
    CK_JDK "/lib", CK_JDK "/conf", CK_JDK "/bin", CK_JDK "/release", \
    "/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2", \
    "/usr/lib/x86_64-linux-gnu/libc.so.6", \
    "/usr/lib/x86_64-linux-gnu/libdl.so.2", \
    "/usr/lib/x86_64-linux-gnu/libgcc_s.so.1", \
    "/usr/lib/x86_64-linux-gnu/libm.so.6", \
    "/usr/lib/x86_64-linux-gnu/libpthread.so.0", \
    "/usr/lib/x86_64-linux-gnu/librt.so.1", \
    "/usr/lib/x86_64-linux-gnu/libstdc++.so.6.0.35", \
    "/usr/sbin/ldconfig", \
    0 }

/* Read only. */
#define CK_RO { \
    /* S: single system files */ \
    "/etc/ld.so.cache", "/etc/nsswitch.conf", "/etc/passwd", \
    "/usr/share/zoneinfo/Etc/UTC", "/usr/lib/locale/locale-archive", \
    /* D: devices, read only by default (row D unreconciled) */ \
    "/dev/random", "/dev/urandom", \
    /* P: named proc/sys files (row P unreconciled) */ \
    "/proc/cpuinfo", "/proc/meminfo", "/proc/stat", "/proc/net/if_inet6", \
    "/proc/sys/kernel/random/boot_id", "/proc/sys/vm/overcommit_memory", \
    "/sys/devices/system/cpu/online", "/sys/devices/system/cpu/possible", \
    "/sys/kernel/mm/hugepages", \
    "/sys/kernel/mm/transparent_hugepage/enabled", \
    "/sys/kernel/mm/transparent_hugepage/hpage_pmd_size", \
    "/sys/fs/cgroup/cgroup.controllers", \
    /* G: gradle caches (G-trf/G-wm/G-dist component 9.3.1 changes on upgrade) */ \
    CK_GHOME "/caches/modules-2/files-2.1", \
    CK_GHOME "/caches/9.3.1/transforms", \
    CK_GHOME "/caches/9.3.1/workerMain", \
    CK_GHOME "/wrapper/dists/gradle-9.3.1-bin/HASH_NOT_YET_READ/gradle-9.3.1", \
    CK_GHOME "/.tmp", \
    /* C: compiled classes etc. */ \
    CK_OUT "/intermediates/built_in_kotlinc/debugUnitTest/compileDebugUnitTestKotlin/classes", \
    CK_OUT "/intermediates/compile_and_runtime_r_class_jar/debug/processDebugResources", \
    CK_OUT "/intermediates/runtime_app_classes_jar/debug/bundleDebugClassesToRuntimeJar", \
    CK_OUT "/intermediates/apk_for_local_test/debugUnitTest/packageDebugUnitTestForUnitTest", \
    CK_OUT "/intermediates/unit_test_config_directory/debugUnitTest/generateDebugUnitTestConfig/out/com/android/tools", \
    CK_OUT "/intermediates/packaged_manifests/debugUnitTest/processDebugUnitTestManifest", \
    /* R: Robolectric offline inputs */ \
    "/opt/ck-robolectric", \
    0 }

/* Read + write: the worker's java.io.tmpdir only (T-rw, proposed subfolder). */
#define CK_RW { CK_BUILD "/tmp/worker", 0 }

/* J13 (a): containers. "/" is also hard-wired in the launcher. */
#define CK_NEVER_C { \
    "/", "/media", "/media/temp_storage", CK_BUILD, CK_BUILD "/tmp", \
    CK_GHOME, CK_OUT, "/proc", "/etc", "/home", "/tmp", "/var", 0 }

/* J13 (b): subtrees. The sbx/logs location is a GUESS (spec gives no prefix). */
#define CK_NEVER_S { \
    CK_BUILD "/ck-run", CK_BUILD "/results", "/media/temp_storage/sbx/logs", \
    CK_OUT "/reports", CK_OUT "/test-results", \
    CK_GHOME "/daemon", CK_GHOME "/native", CK_GHOME "/kotlin-profile", \
    CK_BUILD "/ck-home", 0 }

#endif
