#!/usr/bin/env bash
# Source this file: it sets JAVA_HOME and PATH so that Gradle 9 (needs Java 17 or newer) runs on Java 21 (the version TOOLCHAIN.md names),
# or on 17 if 21 is not there. UNVERIFIED: that the ubuntu-latest image sets JAVA_HOME_21_X64 / JAVA_HOME_17_X64 (it did when this was
# written from memory of the runner-images documentation). If neither is set, the java on PATH is used when it is 17 or newer.
for v in 21 17; do
  var="JAVA_HOME_${v}_X64"
  home="${!var:-}"
  if [ -n "$home" ] && [ -x "$home/bin/java" ]; then
    export JAVA_HOME="$home"; export PATH="$JAVA_HOME/bin:$PATH"
    echo "java selected through $var: $JAVA_HOME" >&2
    break
  fi
done
# not fooled by JAVA_TOOL_OPTIONS ("Picked up ..." line): ask the JVM for its specification version ("21", or "1.8" for Java 8)
major="$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java\.specification\.version = //p' | head -n1 | sed 's/^1\.//')"
echo "java on PATH: major version ${major:-unknown}" >&2
java -version >&2
if [ -z "${major:-}" ] || [ "$major" -lt 17 ]; then echo "need Java 17 or newer for Gradle 9" >&2; return 1 2>/dev/null || exit 1; fi
