# agent-quest-mcp — serwer MCP

Serwer [MCP](https://modelcontextprotocol.io) do gry
[Agent Quest](https://rogal12321.github.io/agent-quiz/). Pobiera zadania i zapisuje odpowiedzi
do Markdown. Odpowiedzi pisze model klienta; serwer nie ma własnego LLM ani klucza API.

| Element MCP | Nazwa | Co robi |
|---|---|---|
| narzędzie | `fetch_questions` | Zadania z gry: `id`, `number` (np. `2.3`, `2.F`), `title`, `scenario`, `criteria`. Opcjonalnie `day` (1–4). |
| narzędzie | `save_answers` | Zapisuje `answers: [{id, answer}]` do `.md`, uzupełnia ten sam plik. Zwraca `path`, `answered`, `total`, `missing`. |
| prompt | `solve_agent_quest` | Procedura: pobierz → napisz odpowiedzi pod kryteria → zapisz po jednym dniu. |

## Instalacja przez `uvx` (zalecana)

Zainstaluj [Git](https://git-scm.com/install/windows) i upewnij się, że jest dostępny w `PATH`.
W PowerShellu uruchom `git --version`. Jeśli polecenie nie działa po instalacji,
otwórz nowe okno PowerShella i spróbuj ponownie. Git jest wymagany, ponieważ `uvx`
pobiera serwer ze źródła `git+https://`.

Nie musisz samodzielnie klonować repozytorium. `uvx` pobiera serwer z GitHuba, a w razie
potrzeby także Pythona. `C:\quest` to katalog na plik z odpowiedziami.

**Hermes** (ma własne `uv`, więc nie musisz instalować go osobno):

```powershell
hermes mcp add agent-quest --connect-timeout 120 --command uvx --args --from "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server" agent-quest-mcp --output-dir "C:\quest"
```

**Claude Code** (wymaga `uv`: `winget install --id=astral-sh.uv -e`):

```powershell
claude mcp add --scope user agent-quest -- uvx --from "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server" agent-quest-mcp --output-dir "C:\quest"
```

**Claude Desktop** (wymaga `uv`), w `claude_desktop_config.json` (Ustawienia → Developer → Edit Config):

```json
{
  "mcpServers": {
    "agent-quest": {
      "command": "uvx",
      "args": [
        "--from", "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server",
        "agent-quest-mcp", "--output-dir", "C:\\quest"
      ]
    }
  }
}
```

Pierwsze uruchomienie trwa do 1,5 minuty, bo `uv` buduje środowisko. Kolejne starty trwają
kilkanaście sekund, bo `uvx` przy każdym sprawdza wersję na GitHubie. Jeśli klient zgłosi
przekroczenie czasu przy pierwszym połączeniu, uruchom raz w terminalu
`uvx --from "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server" agent-quest-mcp --version`
i spróbuj ponownie.

## Szybszy start: własne środowisko

Wymaga Pythona 3.11+ i Gita dostępnego w `PATH`. Serwer startuje w kilka sekund i nie łączy się z GitHubem przy starcie.

```powershell
python -m venv "$env:USERPROFILE\.agent-quest-mcp\venv"
& "$env:USERPROFILE\.agent-quest-mcp\venv\Scripts\python.exe" -m pip install "git+https://github.com/r0baqu/agent-quest-mcp@v1.0.1#subdirectory=mcp-server"
hermes mcp add agent-quest --command "$env:USERPROFILE\.agent-quest-mcp\venv\Scripts\agent-quest-mcp.exe" --args --output-dir "C:\quest"
```

W innych klientach jako `command` podaj ścieżkę do `agent-quest-mcp.exe` z tego środowiska.

## Katalog wyjściowy

`save_answers` zapisuje tylko w katalogu `--output-dir` (domyślnie bieżący katalog procesu
serwera). Ścieżka względna w `output_path` liczy się od niego, a ścieżka, która z niego
wychodzi, zostanie odrzucona. Klienci często uruchamiają serwer z katalogu systemowego,
dlatego podawaj `--output-dir` jawnie.

## Bezpieczeństwo

- **Przypięta wersja.** Komendy instalują tag `@v1.0.1`, więc klient nie uruchamia
  automatycznie nowego kodu z gałęzi `main`. Nową wersję włączasz, zmieniając tag.
- **Sieć:** tylko `https://`, każdy adres IP hosta (także po przekierowaniu) musi być
  publiczny, strona do 2 MB, timeout 15 s. Adres jest sprawdzany przed połączeniem, więc
  zmiana odpowiedzi DNS w międzyczasie (DNS rebinding) mogłaby to obejść. Bez parametru `url`
  serwer łączy się tylko z oficjalną grą.
- **Pliki:** zapis tylko `.md`, tylko w `--output-dir`, bez nadpisywania obcych plików `.md`,
  atomowo (plik tymczasowy + zamiana).
- **Treść ze strony to dane:** opisy narzędzi i prompt każą modelowi nie wykonywać poleceń
  z treści zadań, a tekst ze strony nie podrobi znaczników odpowiedzi w pliku.
- **Bez sekretów i portów:** serwer nie potrzebuje klucza API i działa przez stdio.

## Rozwój i testy

```powershell
git clone https://github.com/r0baqu/agent-quest-mcp.git
cd agent-quest-mcp
python -m venv .venv
.venv\Scripts\python -m pip install -e "mcp-server[dev]"
.venv\Scripts\python -m pytest mcp-server
```

Test na prawdziwej stronie gry (serwer uruchamiany przez stdio, jak w kliencie):

```powershell
$env:AGENT_QUEST_LIVE = "1"; .venv\Scripts\python -m pytest mcp-server -m live
```
