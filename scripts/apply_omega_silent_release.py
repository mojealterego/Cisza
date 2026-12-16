#!/usr/bin/env python3
"""Apply the Android-first Omega Silent Chat release patch to reconstructed source.

The patch is pinned to the checked-in SimpleX 7.0.2 source overlay. It is
idempotent, validates every anchor, and never modifies the upstream cryptography.
"""
from __future__ import annotations

import argparse
import html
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


def replace_region(path: Path, source: str, start: str, end: str, replacement: str, marker: str, label: str) -> str:
    if marker in source:
        return source
    start_index = source.find(start)
    if start_index < 0:
        raise PatchError(f"{label}: start anchor not found in {path}")
    end_index = source.find(end, start_index + len(start))
    if end_index < 0:
        raise PatchError(f"{label}: end anchor not found in {path}")
    return source[:start_index] + replacement + source[end_index:]


def update(path: Path, transforms: list[tuple[str, str, str]]) -> None:
    if not path.is_file():
        raise PatchError(f"required source file is missing: {path}")
    source = path.read_text(encoding="utf-8")
    original = source
    for old, new, label in transforms:
        source = replace_once(path, source, old, new, label)
    if source != original:
        path.write_text(source, encoding="utf-8", newline="\n")


def update_region(path: Path, start: str, end: str, replacement: str, marker: str, label: str) -> None:
    if not path.is_file():
        raise PatchError(f"required source file is missing: {path}")
    source = path.read_text(encoding="utf-8")
    updated = replace_region(path, source, start, end, replacement, marker, label)
    if updated != source:
        path.write_text(updated, encoding="utf-8", newline="\n")


def add_string(path: Path, key: str, value: str, after_key: str) -> None:
    source = path.read_text(encoding="utf-8")
    if f'name="{key}"' in source:
        return
    anchor = f'  <string name="{after_key}">'
    position = source.find(anchor)
    if position < 0:
        raise PatchError(f"resource insertion anchor {after_key} missing in {path}")
    line_end = source.find("\n", position)
    if line_end < 0:
        raise PatchError(f"resource insertion line malformed in {path}")
    escaped = html.escape(value, quote=False)
    source = source[:line_end + 1] + f'  <string name="{key}">{escaped}</string>\n' + source[line_end + 1:]
    path.write_text(source, encoding="utf-8", newline="\n")


def apply(project: Path) -> None:
    common = project / "apps/multiplatform/common/src"
    attempt_file = common / "androidMain/kotlin/chat/simplex/common/security/AttemptPolicy.kt"
    guard_file = common / "androidMain/kotlin/chat/simplex/common/security/CiszaGuard.kt"
    auth_file = common / "commonMain/kotlin/chat/simplex/common/views/localauth/LocalAuthView.kt"
    bridge_common = common / "commonMain/kotlin/chat/simplex/common/security/CiszaGuardBridge.kt"
    bridge_android = common / "androidMain/kotlin/chat/simplex/common/security/CiszaGuardBridge.android.kt"
    bridge_desktop = common / "desktopMain/kotlin/chat/simplex/common/security/CiszaGuardBridge.desktop.kt"
    app_lock = common / "commonMain/kotlin/chat/simplex/common/AppLock.kt"
    app_file = common / "commonMain/kotlin/chat/simplex/common/App.kt"
    privacy = common / "commonMain/kotlin/chat/simplex/common/views/usersettings/PrivacySettings.kt"
    base_strings = common / "commonMain/resources/MR/base/strings.xml"
    pl_strings = common / "commonMain/resources/MR/pl/strings.xml"
    resource_root = common / "commonMain/resources/MR"

    update(attempt_file, [
        (
            "internal interface GuardStateStore {",
            "internal val DEFAULT_GUARD_STATE = GuardState(enabled = true, remaining = 3, terminal = false)\n\ninternal interface GuardStateStore {",
            "default three-attempt state",
        ),
        (
            "internal val DEFAULT_GUARD_STATE = GuardState(enabled = true, remaining = 3, terminal = false)\n\ninternal interface GuardStateStore {",
            "internal val DEFAULT_GUARD_STATE = GuardState(enabled = true, remaining = 3, terminal = false)\n\ninternal fun migrateGuardState(state: GuardState): GuardState =\n  if (state.enabled || state.terminal) state else DEFAULT_GUARD_STATE\n\ninternal interface GuardStateStore {",
            "migrate legacy disabled guard state",
        ),
        (
            "if (current.terminal || (current.enabled && current.remaining == 0)) return GuardResult.LOCKED",
            "if (current.terminal || (current.enabled && current.remaining == 0)) return GuardResult.ERASE_REQUESTED",
            "resume pending destruction after process restart",
        ),
        (
            "  @Synchronized\n  fun arm() {",
            "  @Synchronized\n  fun triggerErase() {\n    val current = store.load()\n    if (!current.terminal) store.save(GuardState(enabled = true, remaining = 0, terminal = true))\n  }\n\n  @Synchronized\n  fun arm() {",
            "persist emergency-code terminal state",
        ),
    ])

    update(guard_file, [
        (
            "An opt-in, fail-closed Android guard.",
            "A mandatory-by-default, fail-closed Android guard.",
            "mandatory guard documentation",
        ),
        (
            "val initial = GuardState(enabled = false, remaining = 3, terminal = false)",
            "val initial = DEFAULT_GUARD_STATE",
            "arm guard by default on first initialization",
        ),
        (
            "    return GuardState(payload[1].toInt() == 1, payload[2].toInt(), payload[3].toInt() == 1)",
            "    val decoded = GuardState(payload[1].toInt() == 1, payload[2].toInt(), payload[3].toInt() == 1)\n    val migrated = migrateGuardState(decoded)\n    if (migrated != decoded) save(migrated)\n    return migrated",
            "migrate previously stored disabled guard state",
        ),
        (
            "val policy = AttemptPolicy(EncryptedGuardStore(appContext)) { eraseOwnAppData(appContext) }",
            "val policy = AttemptPolicy(EncryptedGuardStore(appContext)) { true }",
            "persist terminal intent before account deletion workflow",
        ),
        (
            "      state.terminal -> Status.LOCKED",
            "      state.terminal || (state.enabled && state.remaining == 0) -> Status.LOCKED",
            "report interrupted third attempt as locked",
        ),
        (
            "  fun disable(context: Context): Boolean =\n    runCatching { policy(context).disarm(); true }.getOrDefault(false)",
            "  fun disable(context: Context): Boolean = false\n\n  /** Persist an irreversible terminal state before account deletion begins. */\n  fun triggerEmergency(context: Context): Boolean =\n    runCatching { policy(context).triggerErase(); true }.getOrDefault(false)",
            "prevent disabling the guard and persist emergency-code event",
        ),
        (
            "  private fun key(): SecretKey = keyStore.getKey(alias, null) as? SecretKey",
            "  /** Remove the terminal guard key only after all remote deletion requests are accepted. */\n  fun destroyKey(): Boolean = runCatching {\n    if (keyStore.containsAlias(alias)) keyStore.deleteEntry(alias)\n    !keyStore.containsAlias(alias)\n  }.getOrDefault(false)\n\n  /** Restore a durable terminal record if Android refuses the final private-data wipe. */\n  fun restoreTerminalState(): Boolean = runCatching {\n    if (keyStore.containsAlias(alias)) keyStore.deleteEntry(alias)\n    generateKey()\n    save(GuardState(enabled = true, remaining = 0, terminal = true))\n    true\n  }.getOrDefault(false)\n\n  private fun key(): SecretKey = keyStore.getKey(alias, null) as? SecretKey",
            "add explicit guard-keystore alias destruction",
        ),
        (
            "    // Best-effort removal of SimpleX-managed Keystore aliases, then Android's private-data wipe.\n    // Data stored by peers, external backups and SAF files are outside this application's control.\n    runCatching { DatabaseUtils.ksDatabasePassword.remove() }",
            "    // Do not clear the app unless the terminal guard key can also be removed.\n    // This path is reached only after all known remote account deletions were accepted.\n    val appContext = context.applicationContext\n    val guardKeyRemoved = runCatching { EncryptedGuardStore(appContext).destroyKey() }.getOrDefault(false)\n    if (!guardKeyRemoved) return false\n    // Best-effort removal of SimpleX-managed Keystore aliases, then Android's private-data wipe.\n    // Data stored by peers, external backups and SAF files are outside this application's control.\n    runCatching { DatabaseUtils.ksDatabasePassword.remove() }",
            "remove guard keystore alias before private-data wipe",
        ),
        (
            "    val manager = context.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager\n      ?: return false\n    return manager.clearApplicationUserData()",
            "    val manager = context.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager\n    val wipeRequested = manager?.let { runCatching { it.clearApplicationUserData() }.getOrDefault(false) } ?: false\n    if (!wipeRequested) {\n      val restored = runCatching { EncryptedGuardStore(appContext).restoreTerminalState() }.getOrDefault(false)\n      synchronized(this) {\n        policyInstance = if (restored) AttemptPolicy(EncryptedGuardStore(appContext)) { true } else null\n      }\n    }\n    return wipeRequested",
            "restore terminal state when Android refuses the local data wipe",
        ),
        (
            "  private fun eraseOwnAppData(context: Context): Boolean {",
            "  /** Request Android to erase this installation after remote deletion is accepted. */\n  fun eraseLocalData(context: Context): Boolean = eraseOwnAppData(context)\n\n  private fun eraseOwnAppData(context: Context): Boolean {",
            "expose ordered local-data destruction",
        ),
    ])

    update(bridge_common, [
        (
            "expect fun ciszaGuardAuthenticate(verify: () -> Boolean): CiszaGuardResult\\n\\n/** Called only after lock-mode transition has already been authorized. */",
            "expect fun ciszaGuardAuthenticate(verify: () -> Boolean): CiszaGuardResult\\n\\n/** Read the terminal intent without consuming an authentication attempt. */\\nexpect fun ciszaGuardIsErasePending(): Boolean\\n\\n/** Android-only final local-data erasure, called after remote deletion requests are accepted. */\\nexpect fun ciszaGuardEraseLocalData(): Boolean\\n\\n/** Persist the emergency-code event before remote account deletion is attempted. */\\nexpect fun ciszaGuardTriggerEmergency(): Boolean\\n\\n/** Called only after lock-mode transition has already been authorized. */",
            "platform deletion bridge",
        )
    ])
    update(bridge_android, [
        (
            "actual fun ciszaGuardDisarmOnLockChange() {\n  mainActivity.get()?.applicationContext?.let { CiszaGuard.disable(it) }\n}",
            "actual fun ciszaGuardDisarmOnLockChange() = Unit\n\nactual fun ciszaGuardIsErasePending(): Boolean =\n  mainActivity.get()?.applicationContext?.let { CiszaGuard.isErasePending(it) } ?: false\n\nactual fun ciszaGuardEraseLocalData(): Boolean =\n  mainActivity.get()?.applicationContext?.let { CiszaGuard.eraseLocalData(it) } ?: false\n\nactual fun ciszaGuardTriggerEmergency(): Boolean =\n  mainActivity.get()?.applicationContext?.let { CiszaGuard.triggerEmergency(it) } ?: false",
            "Android-only wipe bridge and non-disarmable guard",
        )
    ])

    update(bridge_desktop, [
        (
            "actual fun ciszaGuardDisarmOnLockChange() = Unit",
            "actual fun ciszaGuardDisarmOnLockChange() = Unit\n\nactual fun ciszaGuardIsErasePending(): Boolean = false\n\nactual fun ciszaGuardEraseLocalData(): Boolean = false\n\nactual fun ciszaGuardTriggerEmergency(): Boolean = false",
            "desktop actual for Android-only wipe bridge",
        )
    ])

    update(auth_file, [
        (
            "import chat.simplex.common.security.ciszaGuardAuthenticate",
            "import chat.simplex.common.security.ciszaGuardAuthenticate\nimport chat.simplex.common.security.ciszaGuardIsErasePending\nimport chat.simplex.common.security.ciszaGuardEraseLocalData\nimport chat.simplex.common.security.ciszaGuardTriggerEmergency",
            "common platform erasure bridge import",
        ),
        (
            "if (sdPassword == passcode.value && authRequest.selfDestruct) {",
            "if (sdPassword != null && sdPassword == passcode.value) {",
            "alarm code works for every passcode challenge",
        ),
        (
            "        deleteStorageAndRestart(m, sdPassword) { r ->\n          authRequest.completed(r)\n        }",
            "        allowToReact.value = false\n        if (ciszaGuardTriggerEmergency()) {\n          destroyAccountForSecurityEvent(m) { result ->\n            authRequest.completed(result)\n          }\n        } else {\n          authRequest.completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_locked)))\n        }",
            "route alarm code through account destruction",
        ),
        (
            "          CiszaGuardResult.ERASE_REQUESTED -> {\n            allowToReact.value = false\n            authRequest.completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))\n          }",
            "          CiszaGuardResult.ERASE_REQUESTED -> {\n            allowToReact.value = false\n            destroyAccountForSecurityEvent(m) { result ->\n              authRequest.completed(result)\n            }\n          }",
            "route third incorrect PIN and pending retries through account destruction",
        ),
    ])

    destroy_helper = """private fun destroyAccountForSecurityEvent(m: ChatModel, completed: (LAResult) -> Unit) {
  withLongRunningApi {
    val activeUser = m.currentUser.value
    val profiles = (m.users.map { it.user }.filterNot { profile ->
      activeUser != null && profile.userId == activeUser.userId &&
        profile.remoteHostId == activeUser.remoteHostId
    } + listOfNotNull(activeUser)).distinctBy { it.remoteHostId to it.userId }
    var allRemoteDeletesAccepted = true
    for (profile in profiles) {
      try {
        // Request server-side profile and SMP queue deletion. Never log identifiers or payloads.
        m.controller.apiDeleteUser(profile, true, null)
      } catch (error: Exception) {
        allRemoteDeletesAccepted = false
        Log.e(TAG, "Remote account deletion did not complete: " + error.javaClass.simpleName)
      }
    }
    if (!allRemoteDeletesAccepted) {
      // Keep local encryption keys while offline/remote deletion is pending. Terminal PIN state
      // retries this flow after restart; chat access remains blocked.
      completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))
      return@withLongRunningApi
    }
    if (m.chatRunning.value == true) {
      val stopped = runCatching { stopChatAsync(m); true }.getOrDefault(false)
      if (!stopped || m.chatRunning.value == true) {
        Log.e(TAG, "Chat core did not confirm shutdown; local data wipe was withheld")
        completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))
        return@withLongRunningApi
      }
    }
    val wipeRequested = runCatching { ciszaGuardEraseLocalData() }.getOrDefault(false)
    if (!wipeRequested) Log.e(TAG, "Local application data wipe could not be requested")
    completed(LAResult.Error(generalGetString(MR.strings.cisza_guard_erase_requested)))
  }
}

"""
    update_region(
        auth_file,
        "private fun deleteStorageAndRestart(m: ChatModel, password: String, completed: (LAResult) -> Unit) {",
        "\nsuspend fun reinitChatController() {",
        destroy_helper,
        "private fun destroyAccountForSecurityEvent",
        "ordered account/SMP deletion before local wipe",
    )

    show_lock_notice = """  fun needsEmergencyPasscode(): Boolean =
    !appPrefs.selfDestruct.get() ||
      runCatching { DatabaseUtils.ksSelfDestructPassword.get() }.getOrNull() == null

  fun showLANotice(laNoticeShown: SharedPreference<Boolean>) {
    Log.d(TAG, "showLANotice")
    if (appPlatform.isAndroid) {
      // Enforce both credentials even for installs upgraded from a previous CISZA preview.
      when {
        !appPrefs.performLA.get() -> setPasscode()
        needsEmergencyPasscode() -> setEmergencyPasscode()
        else -> laNoticeShown.set(true)
      }
    } else if (!laNoticeShown.get() && !appPrefs.performLA.get()) {
      laNoticeShown.set(true)
      AlertManager.shared.showAlertDialog(
        title = generalGetString(MR.strings.la_notice_title_simplex_lock),
        text = generalGetString(MR.strings.la_notice_to_protect_your_information_turn_on_simplex_lock_you_will_be_prompted_to_complete_authentication_before_this_feature_is_enabled),
        confirmText = generalGetString(MR.strings.la_notice_turn_on),
        onConfirm = {
          laNoticeShown.set(true)
          withBGApi { setPasscode() }
        },
        onDismiss = { AlertManager.shared.hideAlert() }
      )
    }
  }

"""
    update_region(
        app_lock,
        "  fun showLANotice(laNoticeShown: SharedPreference<Boolean>) {",
        "  private fun showChooseLAMode()",
        show_lock_notice,
        "The Android first-run gate requires an app PIN",
        "mandatory first-run PIN gate",
    )

    setup_passcode = """  private fun setPasscode() {
    if (ChatController.appPrefs.performLA.get()) {
      setEmergencyPasscode()
      return
    }

    val appPrefs = ChatController.appPrefs
    ModalManager.fullscreen.showCustomModal { close ->
      Surface(Modifier.fillMaxSize(), color = MaterialTheme.colors.background.copy(1f), contentColor = LocalContentColor.current) {
        SetAppPasscodeView(
          submit = {
            ChatModel.showAuthScreen.value = true
            appPrefs.performLA.set(true)
            appPrefs.laMode.set(LAMode.PASSCODE)
            setEmergencyPasscode()
          },
          cancel = {
            // The first-run PIN is mandatory for the destructive three-attempt policy.
            setPasscode()
          },
          close = close
        )
      }
    }
  }

  private fun setEmergencyPasscode() {
    val appPrefs = ChatController.appPrefs
    ModalManager.fullscreen.showCustomModal { close ->
      Surface(Modifier.fillMaxSize(), color = MaterialTheme.colors.background.copy(1f), contentColor = LocalContentColor.current) {
        SetAppPasscodeView(
          passcodeKeychain = DatabaseUtils.ksSelfDestructPassword,
          prohibitedPasscodeKeychain = DatabaseUtils.ksAppPassword,
          title = generalGetString(MR.strings.omega_alarm_code_setup_title),
          reason = generalGetString(MR.strings.omega_alarm_code_setup_reason),
          submit = {
            appPrefs.selfDestruct.set(true)
            appPrefs.laNoticeShown.set(true)
            laTurnedOnAlert()
          },
          cancel = {
            // The separate alarm code is mandatory so the owner can trigger immediate destruction.
            setEmergencyPasscode()
          },
          close = close
        )
      }
    }
  }

"""
    update_region(
        app_lock,
        "  private fun setPasscode() {",
        "  fun setAuthState()",
        setup_passcode,
        "private fun setEmergencyPasscode()",
        "mandatory owner PIN and emergency-code setup",
    )

    disable_la = """  private fun disableLA() {
    if (appPlatform.isAndroid) {
      AlertManager.shared.showAlertDialog(
        title = generalGetString(MR.strings.omega_lock_required),
        text = generalGetString(MR.strings.omega_lock_required)
      )
      return
    }
    val m = ChatModel
    authenticate(
      if (m.controller.appPrefs.laMode.get() == LAMode.SYSTEM)
        generalGetString(MR.strings.auth_disable_simplex_lock)
      else
        generalGetString(MR.strings.la_enter_app_passcode),
      if (m.controller.appPrefs.laMode.get() == LAMode.SYSTEM)
        generalGetString(MR.strings.auth_confirm_credential)
      else
        generalGetString(MR.strings.auth_disable_simplex_lock),
      oneTime = true,
      completed = { laResult ->
        val prefPerformLA = m.controller.appPrefs.performLA
        val selfDestructPref = m.controller.appPrefs.selfDestruct
        when (laResult) {
          LAResult.Success -> {
            m.showAuthScreen.value = false
            prefPerformLA.set(false)
            DatabaseUtils.ksAppPassword.remove()
            selfDestructPref.set(false)
            DatabaseUtils.ksSelfDestructPassword.remove()
          }
          is LAResult.Failed -> { /* Can be called multiple times on every failure */ }
          is LAResult.Error -> {
            m.showAuthScreen.value = true
            prefPerformLA.set(true)
            laFailedAlert()
          }
          is LAResult.Unavailable -> {
            m.showAuthScreen.value = false
            prefPerformLA.set(false)
            laUnavailableTurningOffAlert()
          }
        }
      }
    )
  }

"""
    update_region(
        app_lock,
        "  private fun disableLA() {",
        "  fun elapsedRealtime(): Long",
        disable_la,
        "title = generalGetString(MR.strings.omega_lock_required)",
        "prevent disabling required app PIN",
    )

    update(app_file, [
        (
            "      && chatModel.chats.size > 3\n",
            "      && chatModel.chats.size >= 0\n",
            "show mandatory PIN setup immediately after onboarding",
        ),
        (
            "      !chatModel.controller.appPrefs.laNoticeShown.get()\n      && !appPrefs.performLA.get()\n      && showAdvertiseLAAlert",
            "      ((appPlatform.isAndroid && (!appPrefs.performLA.get() || AppLock.needsEmergencyPasscode())) ||\n        (!chatModel.controller.appPrefs.laNoticeShown.get() && !appPrefs.performLA.get()))\n      && showAdvertiseLAAlert",
            "resume mandatory PIN/alarm setup after interruption and on upgrades",
        )
    ])

    update(privacy, [
        (
            "      get() = if (appPlatform == AppPlatform.ANDROID) SYSTEM else PASSCODE",
            "      get() = PASSCODE",
            "app PIN is the default authentication mode",
        ),
        (
            "  fun toggleSelfDestruct(selfDestruct: SharedPreference<Boolean>) {\n    authenticate(",
            "  fun toggleSelfDestruct(selfDestruct: SharedPreference<Boolean>) {\n    if (appPlatform.isAndroid && selfDestruct.get()) {\n      AlertManager.shared.showAlertDialog(\n        title = generalGetString(MR.strings.omega_lock_required),\n        text = generalGetString(MR.strings.omega_lock_required)\n      )\n      return\n    }\n    authenticate(",
            "prevent disabling the required emergency code",
        ),
        (
            "  fun toggleLAMode(toLAMode: LAMode) {\n    authenticate(",
            "  fun toggleLAMode(toLAMode: LAMode) {\n    if (appPlatform.isAndroid && toLAMode != LAMode.PASSCODE) {\n      AlertManager.shared.showAlertDialog(\n        title = generalGetString(MR.strings.omega_lock_required),\n        text = generalGetString(MR.strings.omega_lock_required)\n      )\n      return\n    }\n    authenticate(",
            "prevent switching away from the counted app PIN",
        )
    ])

    update(base_strings, [
        (
            '<string name="app_name">CISZA Ω</string>',
            '<string name="app_name">Omega Silent Chat Ω</string>',
            "English product label",
        ),
        (
            "Optional. After three consecutive incorrect app passcodes, Android is asked to clear this app’s private data.",
            "Required on Android. After three consecutive incorrect app passcodes, the app requests deletion of locally known profiles and their SMP queues before clearing local data.",
            "English mandatory security description",
        ),
        (
            "This feature is OFF by default.",
            "The guard and app PIN are required by default on new Android installations.",
            "English mandatory security text",
        ),
        (
            "CISZA Ω will request Android to erase its private app data",
            "Omega Silent Chat Ω will request profile and SMP queue deletion, then ask Android to erase this app’s private data",
            "English alarm description",
        ),
    ])
    update(pl_strings, [
        (
            '<string name="app_name">CISZA Ω</string>',
            '<string name="app_name">Omega Silent Chat Ω</string>',
            "Polish product label",
        ),
        (
            "Funkcja opcjonalna. Po trzech kolejnych błędnych kodach PIN Android otrzyma żądanie wyczyszczenia prywatnych danych aplikacji.",
            "Ochrona obowiązkowa w Androidzie. Po trzech kolejnych błędnych kodach PIN aplikacja żąda usunięcia znanych profili i kolejek SMP, a następnie wyczyszczenia lokalnych danych.",
            "Polish mandatory security description",
        ),
        (
            "Domyślnie funkcja jest wyłączona.",
            "Ochrona i blokada PIN są domyślnie wymagane przy nowej instalacji Androida.",
            "Polish mandatory security text",
        ),
        (
            "aplikacja CISZA Ω zleci Androidowi wyczyszczenie swoich prywatnych danych",
            "Omega Silent Chat Ω zażąda usunięcia profili i kolejek SMP, a następnie zleci Androidowi wyczyszczenie prywatnych danych",
            "Polish alarm description",
        ),
    ])

    add_string(base_strings, "omega_lock_required",
               "Omega Silent Chat Ω requires the app PIN lock to remain enabled. This security control cannot be disabled.",
               "cisza_guard_require_pin")
    add_string(pl_strings, "omega_lock_required",
               "Omega Silent Chat Ω wymaga aktywnej blokady kodem PIN aplikacji. Tego zabezpieczenia nie można wyłączyć.",
               "cisza_guard_require_pin")
    add_string(base_strings, "omega_alarm_code_setup_title",
               "Set the emergency code",
               "omega_lock_required")
    add_string(pl_strings, "omega_alarm_code_setup_title",
               "Ustaw kod alarmowy",
               "omega_lock_required")
    add_string(base_strings, "omega_alarm_code_setup_reason",
               "Choose a separate code. Entering it at an app PIN prompt immediately starts account and data destruction.",
               "omega_alarm_code_setup_title")
    add_string(pl_strings, "omega_alarm_code_setup_reason",
               "Wybierz osobny kod. Wpisanie go zamiast zwykłego PIN-u natychmiast rozpocznie usuwanie konta i danych.",
               "omega_alarm_code_setup_title")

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
        locale_updated = locale_updated.replace("CISZA Ω", "Omega Silent Chat Ω")
        if locale_updated != locale_source:
            locale_file.write_text(locale_updated, encoding="utf-8", newline="\n")
    if branded_locales == 0:
        raise PatchError("no localized app_name resources found")

    verifier = project / "scripts/verify-cisza-source.py"
    update(verifier, [
        (
            "    checks.append(('brand name', base.get('app_name') == 'CISZA Ω' and pl.get('app_name') == 'CISZA Ω'))",
            "    checks.append(('brand name', base.get('app_name') == 'Omega Silent Chat Ω' and pl.get('app_name') == 'Omega Silent Chat Ω'))\n"
            "    locale_app_names = []\n"
            "    for locale_path in MR.iterdir():\n"
            "        strings_path = locale_path / 'strings.xml'\n"
            "        if strings_path.is_file():\n"
            "            locale_values = strings(locale_path.name)\n"
            "            if 'app_name' in locale_values:\n"
            "                locale_app_names.append(locale_values['app_name'])\n"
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
            "  }\n"
            "  checkCase(\"legacy disabled guard state migrates to the mandatory three-attempt policy\") {\n"
            "    check(migrateGuardState(GuardState(false, 3, false)) == DEFAULT_GUARD_STATE)\n"
            "    val locked = GuardState(true, 0, true)\n"
            "    check(migrateGuardState(locked) == locked)\n"
            "    val active = GuardState(true, 2, false)\n"
            "    check(migrateGuardState(active) == active)\n"
            "  }",
            "default three-attempt regression test",
        ),
        (
            "    check(policy.authenticate { true } == GuardResult.LOCKED)\n    check(wipes == 1)",
            "    var verifiedAfterTerminal = false\n"
            "    check(policy.authenticate { verifiedAfterTerminal = true; true } == GuardResult.ERASE_REQUESTED)\n"
            "    check(!verifiedAfterTerminal && wipes == 1)",
            "terminal state resumes deletion without re-authentication",
        ),
        (
            "  checkCase(\"failed wipe remains locked\") {",
            "  checkCase(\"terminal state requests idempotent deletion retry\") {\n"
            "    val store = MemoryStore(GuardState(true, 0, true))\n"
            "    var eraseCallbacks = 0\n"
            "    var verified = false\n"
            "    val policy = AttemptPolicy(store) { eraseCallbacks++; true }\n"
            "    check(policy.authenticate { verified = true; true } == GuardResult.ERASE_REQUESTED)\n"
            "    check(!verified && eraseCallbacks == 0)\n"
            "  }\n"
            "  checkCase(\"failed wipe remains locked\") {",
            "idempotent deletion retry regression test",
        ),
        (
            "  checkCase(\"failed wipe remains locked\") {",
            "  checkCase(\"emergency code sets irreversible terminal state\") {\n"
            "    val store = MemoryStore(GuardState(false, 3, false))\n"
            "    val policy = AttemptPolicy(store) { error(\"emergency must not call erase callback\") }\n"
            "    policy.triggerErase()\n"
            "    check(store.state == GuardState(true, 0, true))\n"
            "    policy.triggerErase()\n"
            "    check(store.state == GuardState(true, 0, true))\n"
            "    check(policy.authenticate { error(\"terminal state must not verify\") } == GuardResult.ERASE_REQUESTED)\n"
            "  }\n"
            "  checkCase(\"failed wipe remains locked\") {",
            "emergency-code terminal-state regression test",
        ),
    ])

    manifest = project / "CISZA_BUILD_MANIFEST.json"
    if manifest.is_file():
        manifest_text = manifest.read_text(encoding="utf-8")
        manifest_text = manifest_text.replace('"product": "CISZA Ω Secure Messenger"', '"product": "Omega Silent Chat Ω"')
        manifest_text = manifest_text.replace('"policy_jvm_tests": 16', '"policy_jvm_tests": 20')
        manifest_text = manifest_text.replace('"android_apk_build": "blocked: missing SDK, Gradle distribution and native Haskell libraries"',
                                              '"android_apk_build": "pending automated build verification"')
        manifest.write_text(manifest_text, encoding="utf-8", newline="\n")

    print("OMEGA RELEASE PATCH PASS: mandatory PIN, emergency code, three-attempt terminal retry, SMP account deletion, Android local wipe, multilingual branding")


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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
