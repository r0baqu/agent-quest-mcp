"""Logika bez MCP i bez sieci."""

import json
import socket

import pytest

from agent_quest_mcp import quest
from conftest import WORLDS, page

ANSWER = "Agent działa w pętli: planuje, woła narzędzia i sprawdza wynik."
TOOL_JSON = '{"name": "search_docs", "description": "Szuka w dokumentacji."}'
SKILL = "---\nname: demo\ndescription: Przykładowy skill do testu.\n---\n\n# Demo\n\nKrok `jeden`."


def test_parse_days_numbers_tasks_and_final(days):
    assert [d["day"] for d in days] == [1, 2]
    first = days[0]["tasks"]
    assert [(t["number"], t["kind"]) for t in first] == [("1.1", "stacja"), ("1.2", "stacja"), ("1.F", "finał")]
    assert first[0]["criteria"] == ["pętla", "narzędzia", "cel", "ograniczenia"]


@pytest.mark.parametrize(
    "html, message",
    [
        ("<html>brak gry</html>", "Nie znaleziono listy zadań"),
        ("const WORLDS = [{oops}];\n", "nie jest poprawnym JSON"),
        ("const WORLDS = [];\n", "pusta"),
        (page([{**WORLDS[0], "tasks": [WORLDS[0]["tasks"][0]] * 2}]), "powtórzony identyfikator"),
        (page([{**WORLDS[0], "id": "1"}]), "Nieznany format dnia"),
    ],
)
def test_parse_days_rejects_broken_pages(html, message):
    with pytest.raises(quest.QuestError, match=message):
        quest.parse_days(html)


def test_select_day(days):
    assert [d["day"] for d in quest.select_day(days, 2)] == [2]
    with pytest.raises(quest.QuestError, match="Dostępne dni: 1, 2"):
        quest.select_day(days, 7)


def test_save_creates_file_and_merges_next_calls(days, tmp_path):
    first = quest.save_answers(days, [("open-1-1", ANSWER)], None, tmp_path, quest.GAME_URL)
    assert first["path"] == str(tmp_path / quest.DEFAULT_OUTPUT)
    assert (first["answered"], first["total"]) == (1, 4)

    second = quest.save_answers(days, [("open-1-2", SKILL), ("open-2-1", TOOL_JSON)],
                                None, tmp_path, quest.GAME_URL)
    assert second["saved"] == ["open-1-2", "open-2-1"]
    assert second["missing"] == ["open-1-boss"]

    text = (tmp_path / quest.DEFAULT_OUTPUT).read_text(encoding="utf-8")
    assert text.startswith(quest.FILE_MARK)
    assert "### 1.F Próba finałowa: Projekt agenta `open-1-boss`" in text
    assert "_Brak odpowiedzi._" in text
    assert "```markdown\n---\nname: demo" in text
    assert "```json\n" + TOOL_JSON + "\n```" in text
    assert quest.parse_answers(text) == {
        "open-1-1": ANSWER,
        "open-1-2": SKILL,
        "open-2-1": TOOL_JSON,
    }


def test_save_replaces_answer_for_same_id(days, tmp_path):
    quest.save_answers(days, [("open-1-1", ANSWER)], "q.md", tmp_path, quest.GAME_URL)
    quest.save_answers(days, [("open-1-1", ANSWER + " Poprawione.")], "q.md", tmp_path, quest.GAME_URL)
    answers = quest.parse_answers((tmp_path / "q.md").read_text(encoding="utf-8"))
    assert answers == {"open-1-1": ANSWER + " Poprawione."}


def test_page_text_cannot_forge_answer_markers(days, tmp_path):
    quest.save_answers(days, [("open-2-1", ANSWER)], None, tmp_path, quest.GAME_URL)
    text = (tmp_path / quest.DEFAULT_OUTPUT).read_text(encoding="utf-8")
    assert "&lt;!-- answer:open-1-1 -->" in text
    assert quest.parse_answers(text) == {"open-2-1": ANSWER}


def test_answers_for_removed_tasks_are_kept(days, tmp_path):
    quest.save_answers(days, [("open-1-1", ANSWER)], None, tmp_path, quest.GAME_URL)
    smaller = quest.parse_days(page(WORLDS[1:]))
    result = quest.save_answers(smaller, [("open-2-1", ANSWER)], None, tmp_path, quest.GAME_URL)
    assert result["not_in_game"] == ["open-1-1"]
    assert "## Odpowiedzi do zadań, których nie ma już w grze" in (tmp_path / quest.DEFAULT_OUTPUT).read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize(
    "items, message",
    [
        ([], "nie może być pusta"),
        ([("open-9-9", ANSWER)], "Nieznane zadanie"),
        ([("open-1-1", ANSWER), ("open-1-1", ANSWER)], "dwa razy"),
        ([("open-1-1", "za krótko")], "wymagane 20"),
        ([("open-1-1", "x" * (quest.MAX_ANSWER_CHARS + 1))], "wymagane 20"),
        ([("open-1-1", ANSWER + "\n<!-- /answer -->")], "znaczniki"),
    ],
)
def test_invalid_answers_are_rejected_before_writing(days, tmp_path, items, message):
    with pytest.raises(quest.QuestError, match=message):
        quest.save_answers(days, items, None, tmp_path, quest.GAME_URL)
    assert not any(tmp_path.iterdir())


@pytest.mark.parametrize("value", ["../poza.md", "sub/../../poza.md"])
def test_output_must_stay_in_output_dir(tmp_path, value):
    base = tmp_path / "out"
    with pytest.raises(quest.QuestError, match="katalogu wyjściowym"):
        quest.resolve_output(value, base)


def test_output_absolute_path_outside_is_rejected(tmp_path):
    with pytest.raises(quest.QuestError, match="katalogu wyjściowym"):
        quest.resolve_output(str(tmp_path.parent / "x.md"), tmp_path)


def test_output_inside_and_md_only(tmp_path):
    assert quest.resolve_output("dzien/1.md", tmp_path) == (tmp_path / "dzien" / "1.md").resolve()
    for value in ["notes.txt", "x.md.py", "   "]:
        with pytest.raises(quest.QuestError):
            quest.resolve_output(value, tmp_path)


def test_foreign_markdown_is_not_overwritten(days, tmp_path):
    notes = tmp_path / "notatki.md"
    notes.write_text("# Moje notatki\n", encoding="utf-8")
    with pytest.raises(quest.QuestError, match="Nie nadpisuję"):
        quest.save_answers(days, [("open-1-1", ANSWER)], "notatki.md", tmp_path, quest.GAME_URL)
    assert notes.read_text(encoding="utf-8") == "# Moje notatki\n"


def test_fence_survives_backticks_and_round_trips():
    text = SKILL + "\n\n```bash\nls\n```"
    fenced = quest.fence(text)
    assert fenced.startswith("````markdown\n") and fenced.endswith("\n````")
    assert quest.strip_fence(fenced) == text
    assert quest.fence(ANSWER) == ANSWER
    assert quest.fence("[nie json") == "[nie json"


def _fake_dns(*ips):
    def getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in ips]

    return getaddrinfo


@pytest.mark.parametrize(
    "url, ips, expected",
    [
        ("https://gra.example/", ["185.199.108.153"], True),
        ("http://gra.example/", ["185.199.108.153"], False),
        ("https://user:pass@gra.example/", ["185.199.108.153"], False),
        ("https://gra.example/", ["127.0.0.1"], False),
        ("https://gra.example/", ["185.199.108.153", "10.0.0.5"], False),
        ("https://gra.example/", ["169.254.169.254"], False),
        ("file:///etc/passwd", ["185.199.108.153"], False),
    ],
)
def test_is_public_https(monkeypatch, url, ips, expected):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_dns(*ips))
    assert quest.is_public_https(url) is expected


def test_game_url(monkeypatch):
    assert quest.game_url(None) == quest.GAME_URL
    monkeypatch.setattr(socket, "getaddrinfo", _fake_dns("192.168.1.10"))
    with pytest.raises(quest.QuestError, match="publiczne adresy"):
        quest.game_url("https://router.local/")
    with pytest.raises(quest.QuestError, match="pusty|puste"):
        quest.game_url("  ")


def test_load_days_uses_cache(monkeypatch):
    calls = []
    monkeypatch.setattr(quest, "_cache", {})
    monkeypatch.setattr(quest, "download", lambda url: calls.append(url) or page())
    quest.load_days("https://gra.example/")
    quest.load_days("https://gra.example/")
    assert calls == ["https://gra.example/"]


def test_json_payload_matches_game_structure(days):
    assert json.loads(json.dumps(days))[0]["tasks"][2]["id"] == "open-1-boss"
