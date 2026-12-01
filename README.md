# agent-quest-mcp

Narzędzia do gry [Agent Quest](https://rogal12321.github.io/agent-quiz/) (Akademia Agentów):
pobieranie zadań z gry i zapis odpowiedzi do pliku Markdown. Ta sama funkcja w dwóch formach:

| Katalog | Forma | Dla kogo |
|---|---|---|
| [`mcp-server/`](mcp-server) | serwer MCP (Python, stdio) | dowolny klient MCP: Claude Code, Claude Desktop, Hermes Agent… |
| [`hermes-plugin/agent-quest/`](hermes-plugin/agent-quest) | plugin Hermes Agent | tylko Hermes: narzędzia i skill wpięte bezpośrednio |

W obu formach **odpowiedzi pisze model**, z którym rozmawiasz. Narzędzia tylko pobierają zadania
i zapisują wynik. Nic nie jest wysyłane do gry: ocenę („Sprawdź z AI”) uruchamiasz w grze sam,
własnym kluczem API.

## Jak to działa

```
model ──fetch_questions──▶ strona gry (const WORLDS) ──▶ 28 zadań: treść + 4 kryteria
model pisze odpowiedzi (zasady: prompt / skill)
model ──save_answers (po jednym dniu)──▶ Agent_Quest_odpowiedzi.md
```

## Plugin a serwer MCP

| | Plugin Hermesa | Serwer MCP |
|---|---|---|
| Pobranie zadań | narzędzie `agent_quest_fetch_questions` | narzędzie `fetch_questions` |
| Zapis odpowiedzi | narzędzie `agent_quest_save_answers` | narzędzie `save_answers` |
| Procedura i zasady pisania | skill `agent-quest:agent-quest` (`SKILL.md`) | prompt `solve_agent_quest` + instrukcje serwera |
| Gdzie działa | w procesie Hermesa | osobny proces, klient łączy się przez stdio |
| Gdzie wolno zapisać | katalog roboczy sesji, z listą zakazanych ścieżek Hermesa | tylko katalog `--output-dir` |
| Sprawdzenie adresu gry | `is_safe_url` z Hermesa | własne: https i tylko publiczne IP, także po przekierowaniu |
| Testy | `unittest` | `pytest`, także przez klienta MCP i test na żywo przez stdio |

Plik wynikowy ma ten sam format w obu formach, więc jedna może uzupełniać plik drugiej.

Kiedy co wybrać:

- **Tylko Hermes** → plugin. Skill daje modelowi procedurę, a zapis respektuje zabezpieczenia Hermesa.
- **Inny klient albo kilka klientów** → serwer MCP. Jedna instalacja, konfiguracja w każdym
  kliencie to kilka linii (przykłady w [`mcp-server/README.md`](mcp-server/README.md)).

## Czego nie ma w repozytorium

Odpowiedzi do quizu. Pliki `Agent_Quest_odpowiedzi*.md` i `*.answers.md` są w `.gitignore`.
Repozytorium zawiera narzędzia, nie rozwiązania.

## Gałęzie

- `main`: wersje wydane.
- `release/vX.Y.Z`: wersja w przygotowaniu, tu trafiają PR-y z gałęzi `feat/*` i `fix/*`.

## Licencja

MIT, szczegóły w [LICENSE](LICENSE).
