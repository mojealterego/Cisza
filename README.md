# Omega Silent Chat Ω — Android-first private messenger

**Omega Silent Chat Ω** is the target product name for the CISZA project. The first release is intentionally narrow: Android, one-to-one conversations, Polish by default, multilingual UI, and the existing SimpleX end-to-end messaging foundation.

## First release

- One-to-one text conversations and existing verified SimpleX client functionality.
- Polish as the default interface language; retain the upstream language catalog and language selection.
- Local app lock and biometric/system authentication where supported.
- Three consecutive incorrect app-PIN attempts trigger terminal protection and account-destruction handling.
- The separate emergency/destruct code is mandatory on Android, must differ from the app PIN and cannot be disabled in settings.
- No new group-chat, Mesh, local AI or advanced-memory work is planned for this first build. Existing group features inherited unchanged from SimpleX 7.0.2 may still be visible; they are not included in the first-release acceptance tests.

## Security behaviour

The release patch is applied by `scripts/apply_omega_silent_release.py` after reconstructing the pinned source tree. It arms the three-attempt guard on first initialization, requests profile and SMP-queue deletion through SimpleX `apiDeleteUser(..., delSMPQueues = true)`, then requests Android to clear this installation's private app data.

Remote queue deletion requires network connectivity. If any deletion request fails, the guard remains terminal and the app retries deletion on the next launch without verifying the PIN again; local database/password keys are not cleared until all locally known deletion requests have been accepted. Profiles whose remote deletion requires an unavailable hidden-profile password may remain. The app cannot erase copies already stored on recipients' devices, independent exports/backups, screenshots, or all remote attachment copies. Do not treat the procedure as a guarantee of worldwide data erasure.

## Source and build

- `overlay/` — original CISZA modification overlay.
- `docs/OMEGA_SILENT_CHAT_RELEASE_1.md` — accepted release scope, security policy and limitations.
- `scripts/import-full-source.sh` — reconstructs the exact pinned SimpleX source tree under `project/`.
- `scripts/apply_omega_silent_release.py` — applies the Omega Silent Chat release patch.
- `.github/workflows/android-apk.yml` — builds the arm64 FOSS APK, verifies it, signs a preview build and publishes a pre-release asset.
- `docs/BUILD_STATUS.md` — current verified build state, 20/20 JVM policy tests and the hosted-runner blocker.

The planned first automated APK is a **preview/debug-key-signed build**, not a production-signed release. A production release requires a stable private signing key held outside the repository. The Kotlin policy test suite has passed 20/20 locally. The current Actions job fails before a runner is assigned (`runner_id=0`, no steps); no APK has yet been built, signed or installed. See `docs/BUILD_STATUS.md`.
