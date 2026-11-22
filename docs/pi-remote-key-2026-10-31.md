# Persönlicher Pi-Key für Remote LiteLLM

Dieser Nachtrag ersetzt den noch offenen Login-Schritt aus
`pi-litellm-segregation-2026-10-31.md`: Daniel hat einen persönlichen API-Key
statt Browser-Login beauftragt. Der Key ist eingerichtet und mit Pi getestet.

## Besitz und deklarative Verwaltung

- `group_vars/all/pi_litellm.yml` besitzt ausschließlich die Remote-Definition.
  Die lokale `litellm_managed_virtual_keys`-Verwaltung liest sie nicht.
- `pi-remote-key.yml` führt nur die persönliche Key-Reconciliation und den
  nativen Pi-Katalogrefresh aus. Kein allgemeines `llm-tools`-Deployment,
  kein Gateway-Neustart und kein Imagewechsel.
- Alias `pi-remote`, bestehender Daniel-Benutzer und bestehendes Team
  `hermes-baremetal`. Vor jeder Änderung wird diese Zuordnung mit Daniels
  tatsächlichem Remote-Hermes-Key verglichen. Team und OAuth-Zustand bleiben
  unverändert.
- Cloud-Chatmodelle stammen aus den bestehenden Hermes-Modellprofilen;
  lokale Sprachmodelle und Bildmodelle sind ausgenommen. Die Key-Routen
  erlauben nur Modellkatalog, Model-Info, Chat und Responses. Keine MCP- oder
  Admin-Routen. Bestehende Team-Beschränkungen bleiben bestehen.

## Geheimnis und Pi-Konfiguration

Das dedizierte 1Password-Element heißt **Pi Remote LiteLLM** im Vault `homelab`:

```text
op://homelab/Pi Remote LiteLLM/credential
```

Pi speichert in `~/.pi/agent/settings.json` nur die native Befehlsreferenz:

```json
{"apiKey": "!/usr/local/bin/op-sa read 'op://homelab/Pi Remote LiteLLM/credential'"}
```

Die Referenz gehört zum bereits vorhandenen Provider `litellm-remote`.
Es gibt keinen kopierten Schlüssel in Repository, Settings oder `auth.json`.
Pi löst ihn bei Bedarf über den bestehenden Service-Account auf AI Lab auf.
Das benötigt Netzwerkzugriff zu 1Password. Der Standard `openai-codex` und
der lokale Provider `litellm` wurden nicht geändert.

Die Provisionierung legt den Schlüssel zuerst in 1Password ab. Wiederholung
verwendet denselben Schlüssel; ein vorhandener Remote-Alias ohne passendes
Vault-Element führt zum Abbruch, nicht zu einer Rotation. Zugangsdaten bleiben
innerhalb des jeweiligen Prozesses und werden über stdin weitergereicht.
Vor Settings-Änderungen entsteht eine private `settings.before-pi-key-*.json`
Sicherung mit Modus `0600`. Vor späteren Policy-Updates wird die vorherige
Key-Metadatenkonfiguration privat im Proxy gesichert, ohne OAuth oder DB-Kopie.

## Live-Validierung

- Scoped Apply erfolgreich; zweite Ausführung `changed=0`.
- Persönlicher Key: 16 sichtbare Modelle; `/key/list` und `/mcp/` jeweils 403.
- Direkter Remote-Chatrequest: HTTP 200, `gpt-6.1-sol-cpa`, Antwort `OK`,
  fünf Completion-Tokens bei gesetztem Maximum 16.
- Pi meldete zunächst `provider_not_found`: der zusätzliche Provider hatte
  noch keinen aktiven nativen Katalog. `/litellm-refresh litellm-remote`
  aktualisierte 16 Modelle. Der Playbook-Apply führt diesen Refresh nach
  Änderungen ebenfalls aus.
- Anschließend echte Pi-Ausführung mit `--provider litellm-remote`,
  `--model gpt-6.1-sol-cpa`, `--thinking off`, `--no-session`, deaktivierten
  Tools/MCP/Skills/Kontextdateien: Exit 0, Antwort exakt `OK`.
- Zwei isolierte Tests prüfen Ablehnung eines anderen Besitzers und
  Wiederholung ohne Key-Rotation. `git diff --check` erfolgreich.

In einer schon laufenden Pi-Sitzung nach Abschluss der Antwort `/reload`,
danach `/model` und den gewünschten Cloud-Chat unter `litellm-remote` wählen.
Kein `/login` erforderlich. Bereits gespeicherte Cloud-Sitzungen unter dem
alten lokalen Provider werden nicht automatisch umgeschrieben.

Rollback: zunächst die `apiKey`-Befehlsreferenz gezielt aus dem Remote-Provider
entfernen und Pi neu laden. Der persönliche Remote-Key kann anschließend
gezielt widerrufen werden; kein anderer Key, Team oder OAuth-Grant ist betroffen.
Keine vollständige Settings-Sicherung über inzwischen geänderte Einstellungen
zurückspielen. CPA und keeper wurden nicht verändert.
