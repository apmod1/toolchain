/*
 * Production grant table for the O3 launcher, RUNNER layout (Phase B, 2026-12-16).
 * APPROVED by the owner as a whole, 2026-12-17 (H11_DECISIONS.md decisions 46 and 47).
 * Source tags: [rec] recording in the owner layout, mapped to the runner layout; [elf] readelf on this machine;
 * [spec] named by O3_SPEC.md. Paths were checked with check_table.py (exists, no link in any component).
 */
#ifndef CK_GRANTS_H
#define CK_GRANTS_H

#define CK_JAVA_PATH "/opt/cktools/jdk/bin/java"
#define CK_MIN_ABI 6

#define CK_B "/media/temp_storage/strongbox-build"
#define CK_G CK_B "/gradle-home"
#define CK_I CK_B "/out/app/intermediates"
#define CK_LIB "/usr/lib/x86_64-linux-gnu"

/* Row X: read, list, execute. */
#define CK_RX { \
    "/opt/cktools/jdk/bin",                     /* [rec] java, covers CK_JAVA_PATH */ \
    "/opt/cktools/jdk/lib",                     /* [rec] jspawnhelper, libjvm, modules */ \
    "/opt/cktools/jdk/conf",                    /* [rec] */ \
    "/opt/cktools/jdk/release",                 /* [rec] single file */ \
    CK_LIB "/ld-linux-x86-64.so.2",             /* [elf] interpreter, real file behind /lib64 */ \
    CK_LIB "/libc.so.6",                        /* [rec][elf] */ \
    CK_LIB "/libdl.so.2",                       /* [rec][elf] */ \
    CK_LIB "/libgcc_s.so.1",                    /* [rec] */ \
    CK_LIB "/libm.so.6",                        /* [rec][elf] */ \
    CK_LIB "/libpthread.so.0",                  /* [rec][elf] */ \
    CK_LIB "/librt.so.1",                       /* [rec][elf] */ \
    CK_LIB "/libstdc++.so.6.0.35",              /* [rec] versioned real file; changes with an OS update */ \
    "/usr/sbin/ldconfig",                       /* [rec] JNA lookup */ \
    0 }

/* Rows S, D, P, G, C, R: read and list. */
#define CK_RO { \
    "/etc/ld.so.cache", "/etc/nsswitch.conf", "/etc/passwd",                    /* S [rec] */ \
    "/usr/share/zoneinfo/Etc/UTC",                                              /* S [rec] real file behind /etc/localtime */ \
    "/usr/lib/locale/locale-archive",                                           /* S [rec] */ \
    "/dev/random", "/dev/urandom",                                              /* D [rec]; /dev/null not granted */ \
    "/proc/cpuinfo", "/proc/meminfo", "/proc/stat",                             /* P [rec] */ \
    "/proc/sys/kernel/random/boot_id", "/proc/sys/vm/overcommit_memory",        /* P [rec] */ \
    "/sys/devices/system/cpu/online", "/sys/devices/system/cpu/possible",       /* P [rec] */ \
    "/sys/kernel/mm/hugepages",                                                 /* P [rec] */ \
    "/sys/kernel/mm/transparent_hugepage/enabled",                              /* P [rec] */ \
    "/sys/kernel/mm/transparent_hugepage/hpage_pmd_size",                       /* P [rec] */ \
    "/sys/fs/cgroup/cgroup.controllers",                                        /* P [rec] */ \
    CK_G "/caches/modules-2/files-2.1",                                         /* G-dep [rec] */ \
    CK_G "/caches/9.3.1/transforms",                                            /* G-trf [rec]; changes with a Gradle upgrade */ \
    CK_G "/caches/9.3.1/workerMain",                                            /* G-wm [rec] */ \
    CK_G "/wrapper/dists/gradle-9.3.1-bin/23ovyewtku6u96viwx3xl3oks/gradle-9.3.1", /* G-dist [rec]; hash read on this machine */ \
    CK_G "/.tmp",                                                               /* G-tmp [spec J10] */ \
    CK_I "/built_in_kotlinc/debugUnitTest/compileDebugUnitTestKotlin/classes",  /* C [rec] */ \
    CK_I "/compile_and_runtime_r_class_jar/debug/processDebugResources",        /* C [rec] */ \
    CK_I "/runtime_app_classes_jar/debug/bundleDebugClassesToRuntimeJar",       /* C [rec] */ \
    CK_I "/apk_for_local_test/debugUnitTest/packageDebugUnitTestForUnitTest",   /* C [rec] */ \
    CK_I "/unit_test_config_directory/debugUnitTest/generateDebugUnitTestConfig/out/com/android/tools", /* C [rec] */ \
    CK_I "/packaged_manifests/debugUnitTest/processDebugUnitTestManifest",      /* C [rec] */ \
    CK_I "/assets/debug/mergeDebugAssets",                                      /* C [spec] named in test_config, not opened in the recording */ \
    "/opt/ck-robolectric",                                                      /* R [spec] */ \
    0 }

/* Row T-rw: the worker temp folder only. sb_build.sh creates it; the wrapper empties it in place before each test run. */
#define CK_RW { CK_B "/tmp/worker", 0 }

/* J13 (a): a grant equal to or above one of these is refused. */
#define CK_NEVER_C { \
    "/", "/media", "/media/temp_storage", CK_B, CK_B "/tmp", CK_G, CK_B "/out/app", \
    "/proc", "/etc", "/home", "/tmp", "/var", 0 }

/* J13 (b): a grant equal to, above or below one of these is refused. */
#define CK_NEVER_S { \
    CK_B "/ck-run", CK_B "/results", "/media/temp_storage/sbx/logs", \
    CK_B "/out/app/reports", CK_B "/out/app/test-results", \
    CK_G "/daemon", CK_G "/native", CK_G "/kotlin-profile", \
    CK_B "/ck-home",                            /* approved, packet section 7 row 13 */ \
    0 }

#endif
