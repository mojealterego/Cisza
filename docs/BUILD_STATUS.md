# Omega Silent Chat Ω — build status

**Kontrola:** 2026-12-16  
**Repozytorium:** `mojealterego/Cisza`, branch `main`  
**Produkt docelowy:** Omega Silent Chat Ω, Android arm64

## Potwierdzone

- Polityka trzech błędnych PIN-ów, stanu terminalnego i kodu alarmowego jest zapisana w `scripts/apply_omega_silent_release.py`.
- Poprzedni stan ochrony `enabled=false` jest migrowany do obowiązkowego limitu trzech prób.
- Zdalne żądania usunięcia są wykonywane dla profili znanych aplikacji; lokalne klucze i baza nie są czyszczone, dopóki żądania nie zostaną zaakceptowane.
- Testy czystej logiki Kotlin zostały uruchomione lokalnie: **20/20 PASS**. Nie są to testy Android SDK, instrumentacyjne ani E2E.
- Patcher ma osobny zestaw testów Pythona w `tests/test_omega_release_patch.py`; workflow uruchamia je przed importem źródeł.

## Blokada APK

Ostatnia próba Actions: [run 49747101059](https://github.com/mojealterego/Cisza/actions/runs/49747101059), job `153249265472`, commit `3d5e8b19d8599e4ea6b99427f342406b6ab8b0e2`.

Metadane joba pokazują:
- `runner_id = 0`;
- pusty `runner_name`;
- `steps = []`;
- brak logów wykonania;
- zakończenie przed pierwszym krokiem.

Takie samo zachowanie powtórzyło się na `ubuntu-24.04`, `ubuntu-latest` i `ubuntu-22.04`. Wobec braku przydzielonego runnera nie ma dowodu, że workflow doszedł do rekonstrukcji źródeł, testów Kotlin, Nix, Gradle ani kompilacji Androida. To nie jest błąd Gradle ani błąd źródła potwierdzony przez kompilator.

## Co pozostaje do zrobienia

1. Przywrócić możliwość przydzielania hosted runnerów dla repozytorium/konta albo uruchomić zatwierdzony zewnętrzny build.
2. Odtworzyć pełne źródło z przypiętego upstream i nałożyć patch Omega.
3. Uruchomić testy patchera, 20 testów polityki Kotlin, weryfikację zasobów i type-check Android.
4. Zbudować natywne biblioteki Haskell i arm64 FOSS APK.
5. Zweryfikować podpis, package ID `pl.omega.cisza`, instalację i działanie na Androidzie.
6. Wykonać E2E na dwóch urządzeniach, w tym online/offline i ponowienie usuwania po przerwanym połączeniu.

**Status wydania: BLOCKED — brak działającego przydziału runnera. APK nie został zbudowany, podpisany ani przetestowany na urządzeniu.**
