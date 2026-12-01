"""Prawdziwa strona gry i prawdziwy transport stdio. Uruchamiany tylko z AGENT_QUEST_LIVE=1."""

import os
import sys

import pytest
from mcp import Client, StdioServerParameters

from agent_quest_mcp import quest

pytestmark = [
    pytest.mark.live,
    pytest.mark.anyio,
    pytest.mark.skipif(os.environ.get("AGENT_QUEST_LIVE") != "1", reason="ustaw AGENT_QUEST_LIVE=1"),
]


async def test_stdio_server_against_real_game(tmp_path):
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "agent_quest_mcp", "--output-dir", str(tmp_path)]
    )
    async with Client(params) as client:
        fetched = await client.call_tool("fetch_questions", {})
        days = fetched.structured_content["days"]
        first_day = days[0]["tasks"]
        answers = [
            {"id": t["id"], "answer": f"Odpowiedź testowa do zadania {t['number']}: {t['title']}."}
            for t in first_day
        ]
        saved = await client.call_tool("save_answers", {"answers": answers})

    assert not fetched.is_error, fetched.content
    assert fetched.structured_content["tasks"] == sum(len(d["tasks"]) for d in days) >= 7
    assert all(len(t["criteria"]) >= 3 for d in days for t in d["tasks"])
    assert not saved.is_error, saved.content
    result = saved.structured_content
    assert result["answered"] == len(first_day)
    assert len(result["missing"]) == result["total"] - len(first_day)
    text = (tmp_path / quest.DEFAULT_OUTPUT).read_text(encoding="utf-8")
    assert set(quest.parse_answers(text)) == {t["id"] for t in first_day}
