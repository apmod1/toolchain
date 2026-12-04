# Source this: `. ~/toolchain/env.sh`. Everything lives under ~/toolchain; `rm -rf ~/toolchain` removes it all.
export JAVA_HOME="$HOME/toolchain/jdk"
export ANDROID_HOME="$HOME/toolchain/android"
export GRADLE_USER_HOME="/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/gradle-home"
export PATH="$JAVA_HOME/bin:$HOME/toolchain/gradle/gradle-9.3.1/bin:$PATH"
# Box has ~5 GB free RAM and the repo asks for -Xmx4g; cap the daemon lower.
export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m"
