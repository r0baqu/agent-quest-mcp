# agent-quest-mcp — serwer MCP

Serwer [MCP](https://modelcontextprotocol.io) dla gry
[Agent Quest](https://rogal12321.github.io/agent-quiz/). Robi to samo co plugin Hermesa
z katalogu [`../hermes-plugin`](../hermes-plugin/agent-quest), ale działa w każdym kliencie MCP:
Claude Code, Claude Desktop, Hermes i innych.

Serwer pobiera zadania i zapisuje odpowiedzi do Markdown. **Odpowiedzi pisze model klienta**
(serwer nie ma własnego LLM ani klucza API). Nie wpisuje odpowiedzi w grze i nie uruchamia oceny AI.
Ocenę gracz uruchamia w grze sam, własnym kluczem.

## Co udostępnia

| Element MCP | Nazwa | Co robi |
|---|---|---|
| narzędzie | `fetch_questions` | Pobiera zadania ze strony gry: `id`, `number` (np. `2.3`, `2.F`), `title`, `scenario`, `criteria`. Opcjonalnie `day` (1–4) i `url`. Tylko odczyt. |
| narzędzie | `save_answers` | Zapisuje `answers: [{id, answer}]` do pliku `.md`. Uzupełnia ten sam plik, zachowuje wcześniejsze odpowiedzi. Zwraca `path`, `answered`, `total`, `missing`. |
| prompt | `solve_agent_quest` | Procedura dla modelu: pobierz → napisz odpowiedzi według kryteriów → zapisz po jednym dniu. Argumenty: `day`, `output_path`. |
| instrukcje serwera | — | Skrót procedury, który klient dostaje przy połączeniu. |

Plik wynikowy ma ten sam format co plik pluginu, więc oba narzędzia mogą go uzupełniać.

## Instalacja

Wymagany Python 3.11+.

```powershell
git clone https://github.com/r0baqu/agent-quest-mcp.git
cd agent-quest-mcp
python -m venv .venv
.venv\Scripts\python -m pip install -e mcp-server
```

Na Linuksie i macOS: `.venv/bin/python -m pip install -e mcp-server`. Po instalacji polecenie
serwera to `.venv\Scripts\agent-quest-mcp.exe` (Linux/macOS: `.venv/bin/agent-quest-mcp`).

Sprawdzenie: `.venv\Scripts\agent-quest-mcp --version`.

### Katalog wyjściowy

`save_answers` zapisuje pliki tylko w katalogu `--output-dir` (domyślnie bieżący katalog
procesu serwera). Ścieżka względna w `output_path` liczy się od niego. Ścieżka, która z niego
wychodzi (`..\`, inny dysk), zostanie odrzucona. Klienci desktopowi często uruchamiają serwer
z katalogu systemowego, dlatego **podawaj `--output-dir` jawnie**.

## Konfiguracja klientów

W przykładach `C:\sciezka\do\agent-quest-mcp` to katalog repozytorium, a `C:\quest` to katalog
na pliki z odpowiedziami.

### Claude Code

```powershell
claude mcp add --scope user agent-quest -- C:\sciezka\do\agent-quest-mcp\.venv\Scripts\agent-quest-mcp.exe --output-dir C:\quest
```

Potem w sesji: `/mcp` pokazuje serwer. Prompt uruchamiasz jako
`/mcp__agent-quest__solve_agent_quest`. Możesz też po prostu napisać „Rozwiąż Agent Quest
i zapisz odpowiedzi”.

Zamiast `--scope user` możesz dodać serwer do projektu (`--scope project` zapisuje go
w `.mcp.json` repozytorium).

### Claude Desktop

`claude_desktop_config.json` (Ustawienia → Developer → Edit Config):

```json
{
  "mcpServers": {
    "agent-quest": {
      "command": "C:\\sciezka\\do\\agent-quest-mcp\\.venv\\Scripts\\agent-quest-mcp.exe",
      "args": ["--output-dir", "C:\\quest"]
    }
  }
}
```

Po zapisaniu uruchom Claude Desktop ponownie.

### Hermes

W `config.yaml` Hermesa (`~/.hermes/config.yaml`, na Windows zwykle
`%LOCALAPPDATA%\hermes\config.yaml`):

```yaml
mcp_servers:
  agent-quest:
    command: C:\sciezka\do\agent-quest-mcp\.venv\Scripts\agent-quest-mcp.exe
    args: ["--output-dir", "C:\\quest"]
```

Hermes korzysta z narzędzi serwera. Jeśli wersja Hermesa nie pokazuje promptów MCP, procedurę
daje skill z pluginu ([`../hermes-plugin`](../hermes-plugin/agent-quest)) albo wystarczy prośba
„Rozwiąż Agent Quest”: opisy narzędzi mówią, w jakiej kolejności ich użyć.

## Bezpieczeństwo

- **Sieć:** tylko `https://`. Każdy adres IP hosta (także po przekierowaniu) musi być publiczny,
  więc `url` nie posłuży do odpytania sieci lokalnej (SSRF). Strona do 2 MB, timeout 15 s.
  Ograniczenie: adres jest sprawdzany przed połączeniem, więc serwer DNS, który zmieni odpowiedź
  między sprawdzeniem a połączeniem (DNS rebinding), mógłby to obejść. Bez `url` serwer łączy się
  tylko z oficjalną grą.
- **Pliki:** zapis tylko `.md` i tylko w `--output-dir`. Plik `.md`, który nie jest plikiem
  odpowiedzi Agent Quest, nie zostanie nadpisany. Zapis atomowy (plik tymczasowy + zamiana).
- **Treść ze strony to dane:** narzędzie i prompt mówią modelowi, żeby nie wykonywał poleceń
  z treści zadań. Tekst ze strony trafia do pliku bez możliwości podrobienia znaczników
  odpowiedzi.
- **Bez sekretów:** serwer nie potrzebuje klucza API i go nie przyjmuje.
- **Transport stdio:** serwer nie otwiera portu sieciowego.

## Testy

```powershell
.venv\Scripts\python -m pip install -e "mcp-server[dev]"
.venv\Scripts\python -m pytest mcp-server
```

Testy offline nie potrzebują sieci. Test na prawdziwej stronie gry (serwer uruchamiany przez
stdio, jak w kliencie) jest pomijany, chyba że ustawisz `AGENT_QUEST_LIVE=1`:

```powershell
$env:AGENT_QUEST_LIVE = "1"; .venv\Scripts\python -m pytest mcp-server -m live
```
