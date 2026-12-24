#!/bin/bash
# Regenerates the fixtures with the SHIPPED listener (../ckrunner/ck-structured-failures.init.gradle, passed with -I, no rewritten copy)
# on a real JUnit 4 project (gen/) with failing tests and invented exceptions:
#   listener-output.json + listener-output-xml/     the ordinary cases (task `test`)
#   budget/failure/, budget/task/                   ck-failures.json.gz + TEST-*.xml.gz of the two budget tasks (large, so gzipped)
# Needs: the toolchain at /opt/cktools (JDK + Gradle 9.3.1), no network, and JUNIT_JARS=<folder with junit-4.13.2.jar and hamcrest-core-1.3.jar>
# (not in the repository: copy them from a Gradle cache). Scratch folder under /tmp; nothing else is touched.
set -e
: "${JUNIT_JARS:?set JUNIT_JARS to a folder with junit-4.13.2.jar and hamcrest-core-1.3.jar}"
here=$(cd "$(dirname "$0")" && pwd); w=$(mktemp -d /tmp/ck_sf_gen.XXXXXX)
cp -r "$here/gen" "$w/gen"
(cd "$w/gen" && JUNIT_JARS="$JUNIT_JARS" JAVA_HOME=/opt/cktools/jdk GRADLE_USER_HOME="$w/gh" /opt/cktools/gradle/gradle-9.3.1/bin/gradle --offline --no-daemon -q --continue \
   -I "$here/../ckrunner/ck-structured-failures.init.gradle" test testBudgetFailure testBudgetTask) || true
r="$w/gen/build/test-results"
python3 -c "import json,sys; d=json.load(open(sys.argv[1])); json.dump(d, open(sys.argv[2],'w'), indent=None, sort_keys=True)" "$r/test/ck-failures.json" "$here/listener-output.json"
mkdir -p "$here/listener-output-xml"; rm -f "$here/listener-output-xml"/*; cp "$r/test"/TEST-*.xml "$here/listener-output-xml/"
for t in failure:testBudgetFailure task:testBudgetTask; do
  d="$here/budget/${t%%:*}"; mkdir -p "$d"; rm -f "$d"/*
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); json.dump(d, sys.stdout, indent=None, sort_keys=True)" "$r/${t##*:}/ck-failures.json" | gzip -9n > "$d/ck-failures.json.gz"
  for x in "$r/${t##*:}"/TEST-*.xml; do gzip -9n < "$x" > "$d/$(basename "$x").gz"; done
done
rm -rf "$w"; echo "wrote $here/listener-output.json, listener-output-xml/ and budget/"
