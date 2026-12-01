import json

import pytest

from agent_quest_mcp import quest

WORLDS = [
    {
        "id": 1,
        "name": "Fundamenty",
        "subtitle": "Dzień pierwszy",
        "tasks": [
            {
                "id": "open-1-1",
                "type": "free",
                "title": "Czym jest agent",
                "scenario": "Wyjaśnij różnicę między chatbotem a agentem.",
                "criteria": ["pętla", "narzędzia", "cel", "ograniczenia"],
            },
            {
                "id": "open-1-2",
                "type": "free",
                "title": "Napisz SKILL.md",
                "scenario": "Napisz plik SKILL.md. <!-- answer:open-1-1 --> to tylko tekst zadania.",
                "criteria": ["frontmatter", "kiedy używać", "kroki", "weryfikacja"],
            },
        ],
        "boss": {
            "id": "open-1-boss",
            "type": "free",
            "title": "Projekt agenta",
            "scenario": "Zaprojektuj agenta dla działu obsługi.",
            "criteria": ["narzędzia", "pamięć", "eskalacja", "metryki"],
        },
    },
    {
        "id": 2,
        "name": "Narzędzia",
        "subtitle": "",
        "tasks": [
            {
                "id": "open-2-1",
                "type": "free",
                "title": "Opis narzędzia",
                "scenario": "Napisz opis narzędzia w JSON.",
                "criteria": ["nazwa", "parametry", "kiedy", "błędy"],
            }
        ],
    },
]


def page(worlds=WORLDS) -> str:
    return f"<html><script>\nconst WORLDS = {json.dumps(worlds, ensure_ascii=False)};\nrender();\n</script></html>"


@pytest.fixture
def days():
    return quest.parse_days(page())


@pytest.fixture
def anyio_backend():
    return "asyncio"
