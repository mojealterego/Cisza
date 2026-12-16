# Omega Silent Chat Ω — build status

**Kontrola:** 2026-12-16  
**Repozytorium:** `mojealterego/Cisza`, branch `main`  
**Produkt docelowy:** Omega Silent Chat Ω, Android arm64

## Potwierdzone

- Polityka trzech błędnych PIN-ów, stanu terminalnego i kodu alarmowego jest zapisana w `scripts/apply_omega_silent_release.py`.
- Poprzedni stan ochrony `enabled=false` jest migrowany do obowiązkowego limitu trzech prób.
- Zdalne żądania usunięcia są wykonywane dla profili znanych aplikacji; lokalne klucze i baza nie są czyszczone, dopóki żądania nie zostaną zaakceptowane.
- Testy czystej logiki Kotlin zostały uruchomione lokalnie: **20/20 PASS**. Nie są to testy Android SDK, instrumentacyjne ani E2E.
- Patcher ma osobny zestaw testów Pythona w `tests/test_omega_release_patch.py`; oba pipeline'y uruchamiają je przed importem źródeł.

## Darmowa ścieżka budowania

- Dodano `.circleci/config.yml` na `main`. Pipeline buduje tylko gałąź `main`, odtwarza źródła upstream, nakłada patch Omega, uruchamia testy, buduje natywne biblioteki i APK arm64, podpisuje APK kluczem debug i publikuje APK oraz SHA-256 jako artefakty CircleCI.
- Konfiguracja używa obrazu Android CircleCI i klasy `large`. Nie zawiera tokenu płatniczego, klucza produkcyjnego ani automatycznego zakupu kredytów.
- Potwierdzono w oficjalnym Dockerfile obrazu `cimg/android:2026.11`, że `ANDROID_HOME=/home/circleci/android-sdk`, obecne są Android command-line tools oraz build-tools `35.0.0`, a w obrazie dostępny jest JDK 17. Dodano `scripts/verify-circleci-android-env.sh`; pipeline sprawdza SDK, `aapt`, `apksigner`, JDK 17 i `kotlinc` przed kosztowną kompilacją.
- Po rekonstrukcji i nałożeniu patcha pipeline uruchamia również `typecheck-cisza-android.sh`, który sprawdza składnię i typy adaptera Android Keystore względem lokalnych stubów API; to test statyczny, nie zastępuje Android Gradle build ani testu na urządzeniu.
- Oficjalny cennik potwierdza dostępność klasy Docker `large` w Free. Dla publicznego repozytorium open source CircleCI opisuje do 400 000 kredytów miesięcznie na buildy Linux; projekt ma pozostać publiczny i na Free.
- Do uruchomienia potrzebne jest jednorazowe połączenie publicznego repozytorium GitHub z CircleCI: https://app.circleci.com/ . Projekt musi pozostać na planie Free; nie wybierać planu Performance/Scale ani płatnego doładowania.
- Oficjalna dokumentacja CircleCI opisuje darmowy limit planu Free i dodatkową pulę dla publicznych projektów open source: https://circleci.com/docs/guides/plans-pricing/credits/ oraz https://circleci.com/pricing/.
- Samo dodanie konfiguracji nie oznacza, że build już ruszył. Pierwsze uruchomienie będzie możliwe po podłączeniu repozytorium w panelu CircleCI.

## GitHub Actions — wcześniejsza blokada

Ostatnia zarejestrowana próba Actions: [run 49747101059](https://github.com/mojealterego/Cisza/actions/runs/49747101059), job `153249265472`, commit `3d5e8b19d8599e4ea6b99427f342406b6ab8b0e2`.

Metadane joba pokazały:
- `runner_id = 0`;
- pusty `runner_name`;
- `steps = []`;
- brak logów wykonania;
- zakończenie przed pierwszym krokiem.

Takie samo zachowanie powtórzyło się na `ubuntu-24.04`, `ubuntu-latest` i `ubuntu-22.04`. Nie ma dowodu, że te uruchomienia doszły do rekonstrukcji źródeł, testów Kotlin, Nix, Gradle ani kompilacji Androida.

## Co pozostaje do zrobienia

1. Podłączyć repozytorium `mojealterego/Cisza` w CircleCI na planie Free.
2. Uruchomić pipeline i poprawić ewentualne błędy środowiska ujawnione przez rzeczywisty build.
3. Potwierdzić testy patchera, 20 testów polityki Kotlin, weryfikację zasobów i kompilację Androida.
4. Zbudować natywne biblioteki Haskell i arm64 FOSS APK.
5. Zweryfikować podpis, package ID `pl.omega.cisza`, instalację i działanie na Androidzie.
6. Wykonać E2E online/offline i ponowienie usuwania po przerwanym połączeniu.

**Status wydania: BUILD CONFIGURED — oczekuje na jednorazowe połączenie CircleCI. APK nadal nie został zbudowany, podpisany ani przetestowany na urządzeniu.**
