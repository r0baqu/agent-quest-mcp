"""Serwer MCP przez prawdziwy klient MCP (w procesie, bez sieci)."""

import pytest
from mcp import Client
from mcp.shared.exceptions import MCPError

from agent_quest_mcp import quest
from agent_quest_mcp.server import create_server
from conftest import page

pytestmark = pytest.mark.anyio

ANSWER = "Agent działa w pętli: planuje, woła narzędzia i sprawdza wynik."


@pytest.fixture
def offline(monkeypatch):
    calls = []

    def load_days(url):
        calls.append(url)
        return quest.parse_days(page())

    monkeypatch.setattr(quest, "load_days", load_days)
    return calls


async def test_lists_tools_and_prompt(tmp_path):
    async with Client(create_server(tmp_path)) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
        prompts = (await client.list_prompts()).prompts

    assert set(tools) == {"fetch_questions", "save_answers"}
    assert tools["fetch_questions"].annotations.read_only_hint is True
    assert tools["save_answers"].annotations.destructive_hint is False
    assert tools["save_answers"].input_schema["required"] == ["answers"]
    assert tools["save_answers"].output_schema["required"] == [
        "path", "saved", "answered", "total", "missing", "not_in_game"
    ]
    assert [(p.name, [a.name for a in p.arguments]) for p in prompts] == [
        ("solve_agent_quest", ["day", "output_path"])
    ]


async def test_fetch_questions_returns_structured_tasks(tmp_path, offline):
    async with Client(create_server(tmp_path)) as client:
        everything = await client.call_tool("fetch_questions", {})
        day_two = await client.call_tool("fetch_questions", {"day": 2})

    assert not everything.is_error
    assert everything.structured_content["tasks"] == 4
    assert everything.structured_content["source"] == quest.GAME_URL
    assert everything.structured_content["note"] == quest.UNTRUSTED_NOTE
    assert [d["day"] for d in day_two.structured_content["days"]] == [2]
    assert offline == [quest.GAME_URL, quest.GAME_URL]


async def test_save_answers_writes_into_output_dir(tmp_path, offline):
    async with Client(create_server(tmp_path)) as client:
        result = await client.call_tool(
            "save_answers", {"answers": [{"id": "open-1-1", "answer": ANSWER}], "output_path": "wyniki/quest.md"}
        )

    assert not result.is_error
    data = result.structured_content
    assert data["path"] == str((tmp_path / "wyniki" / "quest.md").resolve())
    assert (data["answered"], data["total"], data["saved"]) == (1, 4, ["open-1-1"])
    assert quest.parse_answers((tmp_path / "wyniki" / "quest.md").read_text(encoding="utf-8")) == {
        "open-1-1": ANSWER
    }


@pytest.mark.parametrize(
    "arguments, message",
    [
        ({"answers": [{"id": "open-1-1", "answer": ANSWER}], "output_path": "../poza.md"}, "katalogu wyjściowym"),
        ({"answers": [{"id": "open-1-1", "answer": "krótko"}]}, "wymagane 20"),
        ({"answers": [{"id": "open-1-1", "answer": ANSWER}], "url": "http://gra.example/"}, "https://"),
    ],
)
async def test_save_answers_errors_are_tool_errors(tmp_path, offline, arguments, message):
    async with Client(create_server(tmp_path / "out")) as client:
        result = await client.call_tool("save_answers", arguments)

    assert result.is_error
    assert message in result.content[0].text
    assert not (tmp_path / "poza.md").exists()


async def test_fetch_questions_rejects_day_zero(tmp_path, offline):
    async with Client(create_server(tmp_path)) as client:
        result = await client.call_tool("fetch_questions", {"day": 0})

    assert result.is_error
    assert offline == []


async def test_prompt_fills_scope_and_output(tmp_path):
    async with Client(create_server(tmp_path)) as client:
        default = await client.get_prompt("solve_agent_quest", {})
        one_day = await client.get_prompt("solve_agent_quest", {"day": "3", "output_path": "dzien3.md"})

    default_text = default.messages[0].content.text
    one_day_text = one_day.messages[0].content.text
    assert "Dni: wszystkie" in default_text
    assert quest.DEFAULT_OUTPUT in default_text
    assert "tylko dzień 3" in one_day_text
    assert "`fetch_questions` z `day=3`" in one_day_text
    assert 'output_path="dzien3.md"' in one_day_text


async def test_prompt_rejects_non_numeric_day(tmp_path):
    async with Client(create_server(tmp_path)) as client:
        for day in ["wszystkie", "0", "²"]:
            with pytest.raises(MCPError, match="numerem dnia"):
                await client.get_prompt("solve_agent_quest", {"day": day})
