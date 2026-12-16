from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "apply_omega_silent_release.py"
SPEC = importlib.util.spec_from_file_location("omega_release_patch", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load release patch module: {SCRIPT}")
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


class ReleasePatchPrimitiveTests(unittest.TestCase):
    def test_replace_once_is_idempotent(self) -> None:
        source = "alpha\nbeta\n"
        updated = PATCH.replace_once(Path("fixture.txt"), source, "beta", "gamma", "fixture")
        self.assertEqual(updated, "alpha\ngamma\n")
        self.assertEqual(PATCH.replace_once(Path("fixture.txt"), updated, "beta", "gamma", "fixture"), updated)

    def test_replace_once_rejects_missing_anchor(self) -> None:
        with self.assertRaises(PATCH.PatchError):
            PATCH.replace_once(Path("fixture.txt"), "alpha", "missing", "gamma", "fixture")

    def test_replace_once_rejects_ambiguous_anchor(self) -> None:
        with self.assertRaises(PATCH.PatchError):
            PATCH.replace_once(Path("fixture.txt"), "x x", "x", "y", "fixture")

    def test_update_does_not_rewrite_unchanged_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            path.write_text("gamma\n", encoding="utf-8")
            before = path.stat().st_mtime_ns
            PATCH.update(path, [("beta", "gamma", "already applied")])
            self.assertEqual(path.read_text(encoding="utf-8"), "gamma\n")
            self.assertEqual(path.stat().st_mtime_ns, before)

    def test_update_region_replaces_only_the_named_region(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.kt"
            path.write_text("head\nSTART\nold\nEND\ntail\n", encoding="utf-8")
            PATCH.update_region(path, "START", "END", "new\nRELEASE_MARKER\n", "RELEASE_MARKER", "fixture")
            self.assertEqual(path.read_text(encoding="utf-8"), "head\nnew\nRELEASE_MARKER\nEND\ntail\n")
            PATCH.update_region(path, "START", "END", "different\n", "RELEASE_MARKER", "fixture")
            self.assertEqual(path.read_text(encoding="utf-8"), "head\nnew\nRELEASE_MARKER\nEND\ntail\n")

    def test_add_string_is_idempotent_and_escapes_xml_metacharacters(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "strings.xml"
            path.write_text(
                '<resources>\n  <string name="anchor">Anchor</string>\n</resources>\n',
                encoding="utf-8",
            )
            PATCH.add_string(path, "new_key", "A & B < C > 'safe'", "anchor")
            once = path.read_text(encoding="utf-8")
            self.assertIn('<string name="new_key">A &amp; B &lt; C &gt; \'safe\'</string>', once)
            PATCH.add_string(path, "new_key", "different", "anchor")
            self.assertEqual(path.read_text(encoding="utf-8"), once)

    def test_emergency_code_disables_submit_before_account_deletion(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn(
            '"        allowToReact.value = false\\n        if (ciszaGuardTriggerEmergency()) {',
            source,
        )

    def test_guard_key_must_be_removed_before_android_data_clear(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("fun destroyKey(): Boolean", source)
        self.assertIn("if (!guardKeyRemoved) return false", source)
        self.assertIn("EncryptedGuardStore(context.applicationContext).destroyKey()", source)

    def test_terminal_deletion_retries_when_network_returns(self) -> None:
        auth_overlay = SCRIPT.parents[1] / "overlay/apps/multiplatform/common/src/commonMain/kotlin/chat/simplex/common/views/localauth/LocalAuthView.kt"
        source = auth_overlay.read_text(encoding="utf-8")
        self.assertIn("LaunchedEffect(authRequest)", source)
        self.assertIn("ciszaGuardIsErasePending()", source)
        self.assertIn("snapshotFlow { m.networkInfo.value.online }", source)

    def test_local_wipe_requires_confirmed_chat_shutdown(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("if (!allRemoteDeletesAccepted)", source)
        self.assertIn("val stopped = runCatching { stopChatAsync(m); true }.getOrDefault(false)", source)
        self.assertIn("if (!stopped || m.chatRunning.value == true)", source)


if __name__ == "__main__":
    unittest.main()
