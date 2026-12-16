#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf 'ANDROID BUILD ENVIRONMENT ERROR: %s\n' "$*" >&2
  exit 1
}

: "${ANDROID_HOME:=${ANDROID_SDK_ROOT:-}}"
: "${ANDROID_SDK_ROOT:=$ANDROID_HOME}"
[[ -n "$ANDROID_HOME" ]] || fail "ANDROID_HOME and ANDROID_SDK_ROOT are empty"
[[ "$ANDROID_HOME" == "$ANDROID_SDK_ROOT" ]] || fail "ANDROID_HOME and ANDROID_SDK_ROOT differ"
[[ -d "$ANDROID_HOME" ]] || fail "Android SDK directory not found: $ANDROID_HOME"

required_tools=(
  "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
  "$ANDROID_HOME/platform-tools/adb"
  "$ANDROID_HOME/build-tools/35.0.0/aapt"
  "$ANDROID_HOME/build-tools/35.0.0/apksigner"
)
for tool in "${required_tools[@]}"; do
  [[ -x "$tool" ]] || fail "Required Android tool is missing or not executable: $tool"
done

[[ -n "${JAVA_HOME:-}" ]] || fail "JAVA_HOME is not set"
[[ -x "$JAVA_HOME/bin/java" ]] || fail "Java executable not found under JAVA_HOME=$JAVA_HOME"
java_version="$("$JAVA_HOME/bin/java" -version 2>&1 | sed -n 's/.*version "\([0-9][0-9]*\).*/\1/p' | head -n1)"
[[ "$java_version" == "17" ]] || fail "Expected JDK 17 for the pinned Android build, found: ${java_version:-unknown}"
command -v kotlinc >/dev/null 2>&1 || fail "kotlinc is required by the security-policy JVM test"

printf 'ANDROID BUILD ENVIRONMENT PASS\n'
printf 'ANDROID_HOME=%s\n' "$ANDROID_HOME"
printf 'JAVA_HOME=%s (JDK %s)\n' "$JAVA_HOME" "$java_version"
printf 'sdkmanager=%s\n' "$("$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" --version)"
printf 'kotlinc=%s\n' "$(kotlinc -version 2>&1 | head -n1)"
