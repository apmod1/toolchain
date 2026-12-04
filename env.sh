# Source this: `. ~/toolchain/env.sh`. Everything lives under ~/toolchain; `rm -rf ~/toolchain` removes it all.
export JAVA_HOME="$HOME/toolchain/jdk"
export ANDROID_HOME="$HOME/toolchain/android"
export GRADLE_USER_HOME="/media/temp_storage/gradle-home"
export PATH="$JAVA_HOME/bin:$HOME/toolchain/gradle/gradle-9.3.1/bin:$PATH"
# Box has ~5 GB free RAM and the repo asks for -Xmx4g; cap the daemon lower.
export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m"
