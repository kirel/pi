# Pi: getrennte LiteLLM-Provider, Stand 2026-10-31

`pi-litellm.yml` verwaltet ausschließlich den zusätzlichen Provider
`litellm-remote` in Daniels globaler Pi-Konfiguration auf AI Lab.
Der Provider `litellm` bleibt lokal; `openai-codex` bleibt der Standard.

Die installierte Erweiterung `pi-provider-litellm` bietet OAuth bei zusätzlichen
Providern standardmäßig nicht an. Der Remote-Provider erhält deshalb jetzt
`enableOAuth: true`. Prüfung der tatsächlichen Implementierung:
`~/.pi/agent/npm/node_modules/pi-provider-litellm/src/index.ts:2156`
registriert den SSO-Login nur mit dieser Einstellung.

Die Erweiterung bindet Modell-URLs an den Ursprung des jeweiligen Credentials
(`src/provider.ts:145-215`). Einzelne Cloudmodelle innerhalb des lokalen
Providers transparent auf remote umzubiegen wird deshalb nicht unterstützt.
Getrennte Provider sind der native Weg; lokale OAuth-Grants werden nicht kopiert.

## Live-Ergebnis

- Syntaxprüfung erfolgreich; Check-Mode vor Apply: genau eine Änderung.
- Apply auf `ailab-ubuntu`: `ok=1 changed=1 failed=0`.
- Private Sicherung: `~/.pi/agent/settings.before-litellm-remote-m_e_8tfh.json`,
  Modus `0600`.
- Strukturvergleich mit der Sicherung bestätigt: ausschließlich
  `litellm.providers.litellm-remote.enableOAuth` wurde auf `true` gesetzt.
- Wiederholter Check-Mode: `ok=1 changed=0 failed=0`.
- `auth.json` enthält weiterhin nur den lokalen LiteLLM-OAuth-Zugang;
  kein Credential für `litellm-remote`. Keine Credentials geändert.

## Noch erforderlicher interaktiver Schritt

In Pi nach Abschluss einer laufenden Antwort:

```text
/reload
/login litellm-remote
```

Dabei **Sign in with LiteLLM SSO** auswählen. Anschließend:

```text
/litellm-refresh litellm-remote
/litellm-refresh litellm
/model
```

Cloudmodelle im Modellwähler unter `litellm-remote` auswählen, lokale Modelle
unter `litellm`. Bestehende wiederaufgenommene Cloud-Sitzungen benötigen diese
explizite Modellauswahl ebenfalls. Die Erweiterung implementiert den gezielten
Refresh in `src/index.ts:2834`; `/reload` lädt Erweiterungen neu, ohne T3 oder
Gateways neu zu starten.

Der gespeicherte lokale Modellkatalog enthält noch frühere Cloudmodelle.
Er wird bewusst durch den nativen Refresh aktualisiert, nicht durch direktes
Umschreiben der von Pi verwalteten Cache- oder Gesprächsdateien. Die alte
Datei `litellm-models.json` wird laut aktueller Erweiterungsimplementierung
`src/models-store.ts` nicht mehr als aktive Cachequelle verwendet.

Eine echte Remote-Modellantwort mit dem Pi-Credential ist bis zum interaktiven
Login nicht nachgewiesen. Lokale Modellrouten wurden nicht geändert oder neu
getestet. CPA und keeper bleiben erhalten; diese Änderung beweist keine
vollständige Schließung aller direkten CPA-Verbraucher.

Rollback: ausschließlich `enableOAuth` aus dem Remote-Provider entfernen
(sofern dort nicht inzwischen anderweitig geändert) und denselben Wert im
Playbook zurücknehmen. Keine Rückspielung von `auth.json` oder Sitzungsdaten.
