#!/usr/bin/env python3
"""Apply the narrowly scoped Omega Silent Chat Android release patch.

The source import stays pinned and reproducible. This script applies only the
release delta after the verified upstream+overlay tree has been reconstructed.
It is idempotent and aborts when upstream source differs unexpectedly.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys


class PatchError(RuntimeError):
    pass


def replace_once(path: Path, source: str, old: str, new: str, label: str) -> str:
    if new in source:
        return source
    count = source.count(old)
    if count == 0:
        raise PatchError(f"{label}: expected source anchor not found in {path}")
    if count != 1:
        raise PatchError(f"{label}: expected exactly one anchor in {path}, found {count}")
    return source.replace(old, new, 1)


def update(path: Path, transforms: list[tuple[str, str, str]]) -> None:
    if not path.is_file():
        raise PatchError(f"required source file is missing: {path}")
    source = path.read_text(encoding="utf-8")
    original = source
    for old, new, label in transforms:
        source = replace_once(path, source, old, new, label)
    if source != original:
        path.write_text(source, encoding="utf-8", newline="\n")


def apply(project: Path) -> None:
    common = project / "apps/multiplatform/common/src"
    attempt_file = common / "androidMain/kotlin/chat/simplex/common/security/AttemptPolicy.kt"
    guard_file = common / "androidMain/kotlin/chat/simplex/common/security/CiszaGuard.kt"
    auth_file = common / "commonMain/kotlin/chat/simplex/common/views/localauth/LocalAuthView.kt"
    base_strings = common / "commonMain/resources/MR/base/strings.xml"
    pl_strings = common / "commonMain/resources/MR/pl/strings.xml"

    update(attempt_file, [
        (
            "internal interface GuardStateStore {",
            "internal val DEFAULT_GUARD_STATE = GuardState(enabled = true, remaining = 3, terminal = false)\n\n"
            "internal interface GuardStateStore {",
            "default three-attempt state",
        )
    ])

    update(guard_file, [
        (
            "val initial = GuardState(enabled = false, remaining = 3, terminal = false)",
            "val initial = DEFAULT_GUARD_STATE",
            "arm guard by default on first initialization",
        ),
        (
            "val policy = AttemptPolicy(EncryptedGuardStore(appContext)) { eraseOwnAppData(appContext) }",
            "val policy = AttemptPolicy(EncryptedGuardStore(appContext)) { true }",
            "defer local wipe until remote SMP deletion has been requested",
        ),
        (
            "  private fun eraseOwnAppData(context: Context): Boolean {",
            "  /** Request Android to erase this installation after remote deletion was attempted. */\n"
            "  fun eraseLocalData(context: Context): Boolean = eraseOwnAppData(context)\n\n"
            "  private fun eraseOwnAppData(context: Context): Boolean {",
            "expose ordered local-data destruction",
        ),
    ])

    update(auth_file, [
        (
            "import androidx.compose.runtime.*",
            "import android.content.Context\nimport androidx.compose.runtime.*",
            "Context import",
        ),
        (
            "import androidx.compose.runtime.saveable.rememberSaveable",
            "import androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.ui.platform.LocalContext",
            "LocalContext import",
        ),
        (
            "import chat.simplex.common.security.CiszaGuardResult",
            "import chat.simplex.common.security.CiszaGuard\nimport chat.simplex.common.security.CiszaGuardResult",
            "guard import",
        ),
        (
            "fun LocalAuthView(m: ChatModel, authRequest: LocalAuthRequest) {\n"
            "  val passcode = rememberSaveable { mutableStateOf(\"\") }",
            "fun LocalAuthView(m: ChatModel, authRequest: LocalAuthRequest) {\n"
            "  val appContext = LocalContext.current.applicationContext\n"
            "  val passcode = rememberSaveable { mutableStateOf(\"\") }",
            "capture application context",
        ),
        (
            "      if (sdPassword == passcode.value && authRequest.selfDestruct) {\n"
            "        allowToReact.value = false\n"
            "        deleteStorageAndRestart(m, sdPassword) { r ->\n"
            "          authRequest.completed(r)\n"
            "        }",
            "      if (sdPassword == passcode.value && authRequest.selfDestruct) {\n"
            "        allowToReact.value = false\n"
            "        destroyAccountForSecurityEvent(m, appContext) { result ->\n"
            "          authRequest.completed(result)\n"
            "        }",
            "route alarm code through account destruction",
        ),
        (
            "          CiszaGuardResult.ERASE_REQUESTED -> {\n"
            "            allowToReact.value = false\n"
            "            authRequest.completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))\n"
            "          }",
            "          CiszaGuardResult.ERASE_REQUESTED -> {\n"
            "            allowToReact.value = false\n"
            "            destroyAccountForSecurityEvent(m, appContext) { result ->\n"
            "              authRequest.completed(result)\n"
            "            }\n"
            "          }",
            "route third incorrect PIN through account destruction",
        ),
        (
            "private fun deleteStorageAndRestart(m: ChatModel, password: String, completed: (LAResult) -> Unit) {",
            "private fun destroyAccountForSecurityEvent(\n"
            "  m: ChatModel,\n"
            "  context: Context,\n"
            "  completed: (LAResult) -> Unit\n"
            ") {\n"
            "  withLongRunningApi {\n"
            "    val activeUser = m.currentUser.value\n"
            "    val profiles = (m.users.map { it.user }.filterNot { profile ->\n"
            "      activeUser != null && profile.userId == activeUser.userId &&\n"
            "        profile.remoteHostId == activeUser.remoteHostId\n"
            "    } + listOfNotNull(activeUser)).distinctBy { it.remoteHostId to it.userId }\n"
            "    for (profile in profiles) {\n"
            "      try {\n"
            "        // Delete each locally known profile and request deletion of its SMP queues.\n"
            "        m.controller.apiDeleteUser(profile, true, null)\n"
            "      } catch (error: Exception) {\n"
            "        // Continue best-effort deletion without logging private profile or queue data.\n"
            "        Log.e(TAG, \"Remote profile/queue deletion failed: ${error.javaClass.simpleName}\")\n"
            "      }\n"
            "    }\n"
            "    if (activeUser != null) {\n"
            "      runCatching { m.controller.changeActiveUser_(activeUser.remoteHostId, null, null) }\n"
            "    }\n"
            "    runCatching { m.controller.apiStopChat() }"
            "    val wipeRequested = runCatching { CiszaGuard.eraseLocalData(context) }.getOrDefault(false)\n"
            "    if (!wipeRequested) Log.e(TAG, \"Local application data wipe could not be requested\")\n"
            "    completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))\n"
            "  }\n"
            "}\n\n"
            "private fun deleteStorageAndRestart(m: ChatModel, password: String, completed: (LAResult) -> Unit) {",
            "add ordered SMP-queue and local-data destruction",
        ),
    ])

    update(base_strings, [
        (
            '<string name="app_name">CISZA Ω</string>',
            '<string name="app_name">Omega Silent Chat Ω</string>',
            "English product label",
        )
    ])
    update(pl_strings, [
        (
            '<string name="app_name">CISZA Ω</string>',
            '<string name="app_name">Omega Silent Chat Ω</string>',
            "Polish product label",
        )
    ])

    resource_root = common / "commonMain/resources/MR"
    app_name_pattern = re.compile(r'(<string\s+name="app_name"[^>]*>).*?(</string>)', re.DOTALL)
    branded_locales = 0
    for locale_file in resource_root.glob("*/strings.xml"):
        locale_source = locale_file.read_text(encoding="utf-8")
        locale_updated, count = app_name_pattern.subn(
            lambda match: match.group(1) + "Omega Silent Chat Ω" + match.group(2),
            locale_source,
        )
        if count > 1:
            raise PatchError(f"multiple app_name entries in {locale_file}")
        if count == 1:
            branded_locales += 1
            if locale_updated != locale_source:
                locale_file.write_text(locale_updated, encoding="utf-8", newline="\\n")
    if branded_locales == 0:
        raise PatchError("no localized app_name resources found")

    verifier = project / "scripts/verify-cisza-source.py"
    update(verifier, [
        (
            "    checks.append(('brand name', base.get('app_name') == 'CISZA Ω' and pl.get('app_name') == 'CISZA Ω'))",
            "    checks.append(('brand name', base.get('app_name') == 'Omega Silent Chat Ω' and pl.get('app_name') == 'Omega Silent Chat Ω'))\\n"
            "    locale_app_names = []\\n"
            "    for locale_path in MR.iterdir():\\n"
            "        strings_path = locale_path / 'strings.xml'\\n"
            "        if strings_path.is_file():\\n"
            "            locale_values = strings(locale_path.name)\\n"
            "            if 'app_name' in locale_values:\\n"
            "                locale_app_names.append(locale_values['app_name'])\\n"
            "    checks.append(('brand name across locale resources', bool(locale_app_names) and all(name == 'Omega Silent Chat Ω' for name in locale_app_names)))",
            "release branding verification",
        )
    ])

    test_file = project / "tests/cisza/AttemptPolicyTest.kt"
    update(test_file, [
        (
            "fun main() {",
            "fun main() {\n"
            "  checkCase(\"fresh installation arms exactly three attempts\") {\n"
            "    check(DEFAULT_GUARD_STATE == GuardState(enabled = true, remaining = 3, terminal = false))\n"
            "  }",
            "default three-attempt regression test",
        )
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="reconstructed SimpleX/CISZA source root")
    args = parser.parse_args()
    project = args.project.resolve()
    try:
        apply(project)
    except (OSError, PatchError) as error:
        print(f"OMEGA RELEASE PATCH FAILED: {error}", file=sys.stderr)
        return 2
    print("OMEGA RELEASE PATCH PASS: branding, default three-attempt guard, SMP queue deletion request, local wipe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
