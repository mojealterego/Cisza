# Omega Silent Chat Ω — Android-first private messenger

**Omega Silent Chat Ω** is the target product name for the CISZA project. The first release is intentionally narrow: Android, one-to-one conversations, Polish by default, multilingual UI, and the existing SimpleX end-to-end messaging foundation.

## First release

- One-to-one text conversations and existing verified SimpleX client functionality.
- Polish as the default interface language; retain the upstream language catalog and language selection.
- Local app lock and biometric/system authentication where supported.
- Three consecutive incorrect app-PIN attempts trigger terminal protection and account-destruction handling.
- The emergency/destruct code uses the same destruction flow immediately.
- Group conversations, Mesh, local AI and advanced memory are deferred to later updates.

## Security behaviour

The release patch is applied by `scripts/apply_omega_silent_release.py` after reconstructing the pinned source tree. It arms the three-attempt guard on first initialization, requests profile and SMP-queue deletion through SimpleX `apiDeleteUser(..., delSMPQueues = true)`, then requests Android to clear this installation's private app data.

Remote queue deletion requires network connectivity. Profiles whose remote deletion requires an unavailable hidden-profile password may remain. The app cannot erase copies already stored on recipients' devices, independent exports/backups, screenshots, or all remote attachment copies. Do not treat the procedure as a guarantee of worldwide data erasure.

## Source and build

- `overlay/` — original CISZA modification overlay.
- `docs/OMEGA_SILENT_CHAT_RELEASE_1.md` — accepted release scope, security policy and limitations.
- `scripts/import-full-source.sh` — reconstructs the exact pinned SimpleX source tree under `project/`.
- `scripts/apply_omega_silent_release.py` — applies the Omega Silent Chat release patch.
- `.github/workflows/android-apk.yml` — builds the arm64 FOSS APK, verifies it, signs a preview build and publishes a pre-release asset.

The first automated APK is a **preview/debug-key-signed build**, not a production-signed release. A production release requires a stable private signing key held outside the repository. No APK is considered delivered until the Actions build succeeds and the resulting APK is verified and installable.
