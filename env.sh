# Source this: `. ~/toolchain/env.sh`. Everything lives under ~/toolchain; `rm -rf ~/toolchain` removes it all.
export JAVA_HOME="$HOME/toolchain/jdk"
export ANDROID_HOME="$HOME/toolchain/android"
# Owner-only (mode 700): ckrunner and the ckbuild group cannot read or write it, so test code cannot plant init scripts or cache entries.
# ckrunner builds use their own home, /media/temp_storage/strongbox-build/gradle-home, set inside ck-run-gradle.
export GRADLE_USER_HOME="/media/temp_storage/gradle-home-owner"
export PATH="$JAVA_HOME/bin:$HOME/toolchain/gradle/gradle-9.3.1/bin:$PATH"
# Box has ~5 GB free RAM and the repo asks for -Xmx4g; cap the daemon lower.
export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m"
