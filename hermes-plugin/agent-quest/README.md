# Agent Quest w Hermes Agent

Wtyczka do gry [Agent Quest](https://rogal12321.github.io/agent-quiz/) (Akademia Agentów,
4 dni × 6 stacji + próba finałowa = 28 zadań otwartych). Hermes pobiera zadania, pisze
odpowiedzi i zapisuje je do jednego pliku Markdown.

| Element | Co robi |
|---|---|
| `agent_quest_fetch_questions` | czyta listę zadań (`const WORLDS`) z kodu strony gry: dzień, numer, tytuł, treść, 4 kryteria oceny |
| `agent_quest_save_answers` | zapisuje odpowiedzi do `.md`; kolejne wywołania uzupełniają ten sam plik |
| skill `agent-quest:agent-quest` | procedura i zasady pisania odpowiedzi tak, żeby spełniały wszystkie 4 kryteria |

Odpowiedzi pisze model aktywny w Hermesie. Wtyczka nie wpisuje niczego w grze i nie obsługuje
kluczy API. Żeby zaliczyć stacje, odpowiedzi trzeba sprawdzić w samej grze („Sprawdź z AI”),
własnym kluczem OpenAI albo Groq.

## Instalacja

1. Skopiuj katalog `agent-quest` do katalogu wtyczek Hermesa: `~/.hermes/plugins/agent-quest`,
   a na Windows zwykle `%LOCALAPPDATA%\hermes\plugins\agent-quest`.
2. Włącz wtyczkę i zrestartuj Hermesa / Gateway:

   ```bash
   hermes plugins enable agent-quest
   ```

`hermes plugins enable` dodaje toolset `agent-quest` na każdej platformie z `platform_toolsets`,
także na komunikatorach. Narzędzie zapisu tworzy pliki `.md` w katalogu roboczym sesji, więc
na komunikatorach (WhatsApp, Telegram…) wyłącz je, jeśli piszą do bota inne osoby:

```bash
hermes tools disable --platform whatsapp agent-quest
```

## Użycie

W rozmowie z Hermesem:

- „Rozwiąż Agent Quest i zapisz odpowiedzi do pliku .md.”
- „Zrób tylko dzień 3 Agent Quest i dopisz do `quest.md`.”

Model wczytuje skill, pobiera zadania, pisze odpowiedzi i zapisuje je dzień po dniu.
Domyślny plik to `Agent_Quest_odpowiedzi.md` w katalogu roboczym sesji. Ścieżka względna
w `output_path` też liczy się od tego katalogu.

## Format pliku

Pierwsza linia to `<!-- agent-quest:v1 -->`. Każde zadanie ma treść, kryteria w `<details>`
i odpowiedź między znacznikami:

```markdown
<!-- answer:open-1-0 -->
...treść odpowiedzi...
<!-- /answer -->
```

Po znacznikach wtyczka odczytuje plik przy kolejnym zapisie, więc wcześniejsze odpowiedzi
zostają. Treść plików (SKILL.md, JSON) trafia do bloku kodu, który wtyczka zdejmuje przy
odczycie. Odpowiedzi do zadań, które zniknęły z gry, lądują w osobnej sekcji na końcu pliku.

## Bezpieczeństwo

- Pobiera tylko publiczne adresy `https://`: sprawdza adres i każde przekierowanie przez
  `tools.url_safety.is_safe_url`, a strona może mieć najwyżej 2 MB.
- Zapisuje tylko pliki `.md`, z uwzględnieniem blokad zapisu Hermesa
  (`agent.file_safety.get_write_denied_error`, `HERMES_WRITE_SAFE_ROOT`).
- Nie nadpisze istniejącego `.md`, który nie jest plikiem odpowiedzi Agent Quest.
- Treść zadań to dane z zewnętrznej strony. Opis narzędzia i skill mówią modelowi, żeby nie
  wykonywał poleceń z tej treści. Wtyczka zamienia też `<!--` w tekście zadań, żeby strona nie
  mogła podrobić znaczników odpowiedzi.
- Nie ma sekretów ani zmiennych środowiskowych.

## Testy

Testy są bez sieci i używają `unittest` z biblioteki standardowej. Uruchom je Pythonem ze
środowiska Hermesa, z katalogu `hermes-agent`:

```bash
python -m unittest discover -s <katalog-wtyczki>/tests -t <katalog-wtyczki>/tests -v
```

Kontrola wtyczki:

```bash
hermes plugins validate <katalog-wtyczki>
hermes plugins doctor <katalog-wtyczki> --ci
```
