# Einkaufsliste: Regeln, Hintergrund-Sortierer und Assist

Ergänzt [das n8n-Shopping-Deployment](n8n-shopping-deployment-2026-09-28.md).
Eingerichtet am 09.12.2026.

## Aufbau

- **Regeln** liegen in der n8n-Datentabelle „Einkaufsliste Hinweise“ (Spalte
  `Hinweis`). Sie sind die einzige Quelle für haushaltsspezifische Regeln; der
  Skill `einkaufsliste` enthält nur allgemeine Regeln. Pflege per Agent über
  `shopping_rules` (`list`, `add`, `remove`) oder direkt in der n8n-Oberfläche.
- **Snapshot mit Regeln:** `shopping_snapshot` liefert zusätzlich `rules` und
  eine Übersicht `by_section`. Apply nutzt weiterhin den rohen Snapshot.
- **Sortierer** („Shopping: Sortieren“) startet über den Webhook
  `shopping-sort`: aus HA, sobald `todo.einkaufsliste` mehr Artikel zählt
  (Automation `automation.einkaufsliste_neue_artikel_einsortieren`, 30 s
  Bündelung, `rest_command.shopping_sort` in der manuell gepflegten
  `configuration.yaml`), per `shopping_sort_now` und stündlich als Rückfallebene.
  Er nimmt offene Artikel ohne Sektion, die
  er noch nicht bewertet hat, lässt `home-shopping` mit Regeln, Sektionen und
  Beispielen eine Sektion wählen und verschiebt über den bestehenden
  Apply-Workflow (Sperre, Konfliktprüfung, Readback). Bewertete Artikel merkt er
  sich in den statischen Workflow-Daten (ID → Titel); ein umbenannter Artikel
  wird neu bewertet. Ein leerer Rückgabewert lässt den Artikel laut Regel ohne
  Sektion (z. B. Eier). Ohne neue Artikel läuft kein Modellaufruf.
- **Modell:** Alias `home-shopping` → `Inkling-2-Mini-vLLM-high` (gleicher
  vLLM-Prozess wie `home-hermes`, `reasoning_effort: high`), siehe
  `group_vars/all/llms.yml`. n8n nutzt den verwalteten Key `n8n-shopping`
  (`group_vars/all/n8n_shopping.yml`, Playbook `n8n-shopping.yml`), der nur dieses
  Modell darf; als n8n-Credential „LiteLLM n8n-shopping (home-shopping)“.

## Zugänge

| Client | Weg | Tools |
| --- | --- | --- |
| Bare-Metal-Hermes, Hausfee | LiteLLM `shopping` + `todoist` (Capability `shopping`) | 4 n8n-Tools, 7 Todoist-Tools |
| Local Hermes | LiteLLM `shopping` (Capability `shopping_lists`) | 4 n8n-Tools |
| HA Assist | n8n `/mcp/shopping-assist` ohne Auth, HA-MCP-Integration | `shopping_snapshot`, `shopping_rules`, `shopping_sort_now` |
| Sabine, Docker-Familie | – | – |

Der Assist-Endpunkt ist bewusst ohne Authentifizierung: HAs MCP-Client kann
kein festes Bearer-Token senden, n8n ist nur über das Tailnet erreichbar, und der
Endpunkt kann keine Artikel schreiben (nur Regeln ändern und sortieren lassen).
Assist trägt Artikel weiter nativ über `todo.einkaufsliste` ein.

## Deployment

```bash
python3 scripts/shopping/deploy_rules_sorter.py           # Regeln, Wrapper, Sortierer, Assist-MCP
python3 scripts/shopping/deploy_rules_sorter.py --hermes  # zusätzlich Hermes-MCP-Tools aktualisieren
uv run ansible-playbook n8n-shopping.yml                  # Key/Team des Sortierers
uv run ansible-playbook access-policy.yml --check         # Rechte prüfen
```

Workflow-IDs stehen in `scripts/shopping/rules_sorter_workflows.json`; der
Publisher aktualisiert diese Workflows in place und hält Node- und Webhook-IDs
stabil.

Prompt, Antwortschema und Batchgröße (`MAX_ITEMS = 4` Artikel pro Lauf; der Rest
folgt beim nächsten Lauf) stehen in `scripts/shopping/sort_prompt.py`. Das Schema
erzwingt genau eine Zuordnung pro Artikel. Nach einer Änderung dort muss der
Publisher neu laufen, und `scripts/benchmark_shopping_sort.py` misst die
Sortierqualität neu (Baseline:
`experiments/shopping-sort/2026-12-09/REPORT.md`).

## Hinweise zum Rechteabgleich

- `team_explicit_servers` muss für `hermes-docker` und `hermes-ailab` existieren
  (leere Liste), weil die Docker-Hermes-Rollen den Schlüssel direkt lesen.
- Eine leer deklarierte Server- oder Tool-Freigabe gilt beim Abgleich als
  Entzug. Vorher blieben entzogene `mcp_servers`/`mcp_tool_permissions` live
  stehen; LiteLLM gab Todoist über eine verbliebene Tool-Freigabe weiterhin frei.
- LiteLLM prüft Key-Updates gegen einen gecachten Team-Stand. Wenn ein Lauf
  einem Team eine neue Gruppe gibt und im selben Lauf den Key, kann der Key mit
  403 abgewiesen werden. Dann zuerst die Gruppe am Team ergänzen, den Cache
  ablaufen lassen (etwa 2 Minuten) und erneut abgleichen.

## Verifikation (09.12.2026)

- Sortierer mit drei markierten Testartikeln, eingetragen über HA wie bei Assist:
  Hafermilch → Konserven, Windeln → DM (Drogerie), Eier → ohne Sektion; danach
  gelöscht.
- Assist: „Was brauchen wir im Baumarkt?“, Regel-Abfrage, Regel merken und
  löschen über die Conversation-API.
- MCP-Sichtbarkeit mit echten Keys: Local Hermes 4 Shopping-Tools, kein
  Todoist; Hausfee 4 + 7 Todoist-Tools; Sabine und Anna keine. Bare Metal nicht
  direkt getestet (Key über 1Password), Rechte über denselben Abgleich.

## Aufgeräumte Vorgänger (09.12.2026)

- HA: `rest_command.trigger_grocery_list_cleanup`, `script.einkaufsliste`
  (alter `todoist.new_task`-Wrapper, war für Assist freigegeben) und die
  deaktivierte Weiterleitung an Local Hermes entfernt. Backups auf dem NUC:
  `configuration.yaml.bak-*` im HA-Konfigurationsordner, `/root/scripts.yaml.bak-einkaufsliste-*`,
  `/root/automations.yaml.bak-forwarder-*`.
- n8n: Workflows „Einkaufsliste“, „Einkaufsliste aufräumen“, „Einkaufsliste
  Cleanup Manager“, „Einkaufsliste Sektionen“ und „Einkaufsliste Übersicht“
  gelöscht (die API kennt kein Archivieren); JSON-Export unter
  `/opt/n8n/backups/shopping-legacy-workflows-20261209.tgz` auf dashserv.
  Datentabellen „Einkaufsliste“ und „Einkaufsliste_Status“ gelöscht.
- Local Hermes: Skill `einkaufsliste-patches` und die Gedächtnisregel zum
  Laden beider Skills entfernt; Backup unter
  `/root/hermes-local-shopping-cleanup-20261209` auf ailab-ubuntu.
