# Omega Silent Chat Ω — release 1.0 decision record

## Product and first-release scope

- Product name: **Omega Silent Chat Ω**.
- Android-first release, application ID remains `pl.omega.cisza` for this first build.
- Default interface language: Polish.
- Other languages: retain the existing upstream language catalog and allow language selection.
- First release: one-to-one conversations, text, existing attachment/call capabilities inherited from the pinned SimpleX client where verified.
- No new group-chat, Mesh, local AI or advanced-memory work is planned for this first build. Existing group features inherited unchanged from SimpleX 7.0.2 may still be visible; they are not part of this release's acceptance tests.

## Unauthorized-access policy

The account-protection threshold is exactly **three consecutive incorrect application-PIN attempts**. The third attempt is checked once; a correct third PIN restores the counter and never triggers deletion. A third incorrect PIN moves the guard into a durable terminal state. The user-configured emergency/destruct code invokes the same destruction flow immediately.

For a new installation, the release patch arms the three-attempt guard by default. The guard state is persisted in Android Keystore-protected AES-GCM storage. Authentication is fail-closed if the state or its key is missing, corrupt, or cannot be durably updated.

## Destruction sequence

1. Block further authentication and keep the guard terminal.
2. Collect the active profile and every profile currently known to the app, deduplicate them by host and profile ID, and call `apiDeleteUser(profile, delSMPQueues = true, viewPwd = null)` for each. The active profile is processed last.
3. Continue the best-effort loop if one profile deletion fails; do not write private profile or queue details to diagnostics.
4. Stop the active chat controller where possible.
5. Remove the app-managed password aliases and request Android to clear this installation's private application data.
6. Do not retain message bodies, PINs, emergency codes, queue addresses or server responses in diagnostics.

The account deletion request is best-effort over the network. If any profile/queue deletion call fails (for example while offline), the guard remains in an irreversible terminal state, chat access stays blocked, and startup retries the deletion flow on the next launch without checking the PIN again. Local database/password keys are not cleared until all locally known deletion requests have been accepted. A device without connectivity cannot send queue-deletion commands. The client cannot erase copies already stored on recipients' devices, independent exports/backups, screenshots, or files outside its private storage. The XFTP protocol has a separate file-deletion operation; this release flow does not claim that every remote attachment copy is erased. The release must never describe this as guaranteed worldwide deletion.

## Build and verification

The workflow reconstructs the exact pinned SimpleX 7.0.2 source tree plus the existing CISZA overlay, applies `scripts/apply_omega_silent_release.py`, builds the Android native Haskell libraries with the upstream Nix derivations, and compiles the arm64 FOSS APK.

The first automated APK is a **preview/debug-key-signed build**, not a production-signed release. Production distribution requires a stable private signing key kept outside the repository and protected release secrets. Do not distribute an unsigned APK as installable.

Required checks: deterministic three-attempt policy tests, source/resource validation, Gradle FOSS build, APK signature verification and package-ID verification. Device E2E and real-server remote-deletion confirmation remain separate release gates.
