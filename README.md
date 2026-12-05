# agent-quest-mcp

Serwer MCP do gry [Agent Quest](https://rogal12321.github.io/agent-quiz/): pobiera zadania z gry
i zapisuje odpowiedzi do pliku Markdown. Odpowiedzi pisze model, z którym rozmawiasz.

## Instalacja: jedna komenda

Zainstaluj [Git](https://git-scm.com/install/windows) i upewnij się, że jest dostępny w `PATH`.
W PowerShellu uruchom `git --version`. Jeśli polecenie nie działa po instalacji,
otwórz nowe okno PowerShella i spróbuj ponownie. Git jest wymagany, ponieważ `uvx`
pobiera serwer ze źródła `git+https://`.

Nie musisz samodzielnie klonować repozytorium ani instalować Pythona. Wybierz komendę
dla swojego klienta. `C:\quest` to katalog na plik z odpowiedziami; zmień go na swój.

### Hermes

```powershell
hermes mcp add agent-quest --connect-timeout 120 --command uvx --args --from "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server" agent-quest-mcp --output-dir "C:\quest"
```

- Na pytanie `Enable all 2 tools?` naciśnij Enter.
- Potem w Hermesie `/reload-mcp` albo nowa sesja.
- Pierwsze połączenie trwa do 1,5 minuty (budowa środowiska), stąd `--connect-timeout 120`.
  Hermes ma własne `uv` i sam podstawia je za `uvx`, a `uv` w razie potrzeby pobiera Pythona.

### Claude Code

Wymaga `uv` (`winget install --id=astral-sh.uv -e`).

```powershell
claude mcp add --scope user agent-quest -- uvx --from "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server" agent-quest-mcp --output-dir "C:\quest"
```

Inni klienci (Claude Desktop) i szybszy start bez `uvx`: [`mcp-server/README.md`](mcp-server/README.md).

## Użycie

Napisz do modelu: „Rozwiąż Agent Quest i zapisz odpowiedzi do pliku .md”. Możesz poprosić
o jeden dzień: „Zrób dzień 2 Agent Quest”.

Model pobiera zadania (`fetch_questions`), pisze odpowiedzi pod kryteria oceny i zapisuje je
po jednym dniu (`save_answers`) do `C:\quest\Agent_Quest_odpowiedzi.md`. Nic nie trafia do gry:
ocenę („Sprawdź z AI”) uruchamiasz w grze sam, własnym kluczem API.

## Zawartość repozytorium

| Katalog | Co to jest |
|---|---|
| [`mcp-server/`](mcp-server) | serwer MCP (Python, stdio): narzędzia `fetch_questions`, `save_answers` i prompt `solve_agent_quest` |
| [`hermes-plugin/agent-quest/`](hermes-plugin/agent-quest) | ta sama funkcja jako plugin Hermesa: narzędzia i skill zamiast serwera |

W Hermesie wybierz jedno: serwer MCP albo plugin. Oba naraz dadzą modelowi te same narzędzia
dwa razy. Plik z odpowiedziami ma w obu ten sam format.

Odpowiedzi do quizu nie są częścią repozytorium (`.gitignore`).

## Licencja

MIT, szczegóły w [LICENSE](LICENSE).
