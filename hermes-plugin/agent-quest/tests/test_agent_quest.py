"""Testy wtyczki agent-quest (stdlib unittest, bez sieci).

Uruchomienie z katalogu hermes-agent, Pythonem ze środowiska Hermesa:
    python -m unittest discover -s <ścieżka-do-wtyczki>/tests -v
"""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN_DIR = Path(__file__).resolve().parents[1]


def _load_plugin():
    spec = importlib.util.spec_from_file_location(
        "agent_quest_plugin", PLUGIN_DIR / "__init__.py", submodule_search_locations=[str(PLUGIN_DIR)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


aq = _load_plugin()

WORLDS = [
    {
        "id": 1, "name": "Obóz", "subtitle": "Model i API",
        "tasks": [
            {"id": "open-1-0", "type": "free", "title": "Lokalne LLM", "scenario": "Jakie korzyści?",
             "criteria": ["a", "b", "c", "d"]},
            {"id": "open-1-1", "type": "free", "title": "Skill", "scenario": "Napisz SKILL.md <!-- answer:x -->",
             "criteria": ["a", "b", "c", "d"]},
        ],
        "boss": {"id": "open-1-6", "type": "free", "title": "Projekt", "scenario": "Zaprojektuj.",
                 "criteria": ["a", "b", "c", "d"]},
    },
    {
        "id": 2, "name": "Kuźnia", "subtitle": "",
        "tasks": [{"id": "open-2-0", "type": "free", "title": "Tool", "scenario": "Opisz tool.", "criteria": []}],
    },
]
PAGE = "<script>\n'use strict';\nconst WORLDS=" + json.dumps(WORLDS, ensure_ascii=False) + ";\nconst X=1;\n</script>"
LONG = "To jest wystarczająco długa odpowiedź testowa."
SKILL = "---\nname: test\ndescription: Opis testowy.\n---\n\n# Kroki\n1. Zrób coś."


class ParseTests(unittest.TestCase):
    def test_parses_days_tasks_and_boss_labels(self):
        days = aq.parse_days(PAGE)
        self.assertEqual([d["day"] for d in days], [1, 2])
        labels = [(t["number"], t["id"], t["kind"]) for t in days[0]["tasks"]]
        self.assertEqual(labels, [("1.1", "open-1-0", "stacja"), ("1.2", "open-1-1", "stacja"),
                                  ("1.F", "open-1-6", "finał")])
        self.assertEqual(days[0]["tasks"][0]["criteria"], ["a", "b", "c", "d"])

    def test_missing_worlds_is_an_error(self):
        with self.assertRaises(aq.QuestError):
            aq.parse_days("<html>nic tu nie ma</html>")

    def test_duplicate_ids_are_rejected(self):
        page = PAGE.replace('"open-2-0"', '"open-1-0"')
        with self.assertRaises(aq.QuestError):
            aq.parse_days(page)


class FenceTests(unittest.TestCase):
    def test_skill_md_round_trip(self):
        fenced = aq.fence(SKILL)
        self.assertTrue(fenced.startswith("```markdown\n"))
        self.assertEqual(aq.strip_fence(fenced), SKILL)

    def test_inner_backticks_get_longer_fence(self):
        text = "---\nname: x\n---\n```bash\nls\n```"
        fenced = aq.fence(text)
        self.assertTrue(fenced.startswith("````markdown\n"))
        self.assertEqual(aq.strip_fence(fenced), text)

    def test_plain_text_is_not_fenced(self):
        self.assertEqual(aq.fence(LONG), LONG)


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)
        patches = [
            mock.patch.object(aq, "load_days", return_value=aq.parse_days(PAGE)),
            mock.patch.object(aq, "resolve_agent_cwd", return_value=self.cwd),
            mock.patch.object(aq, "_allowed_url", return_value=True),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def call(self, handler, args):
        return json.loads(handler(args))

    def test_fetch_filters_by_day(self):
        result = self.call(aq.fetch_questions, {"day": 2})
        self.assertEqual(result["tasks"], 1)
        self.assertEqual(self.call(aq.fetch_questions, {"day": 9})["error"][:16], "Gra nie ma dnia ")

    def test_save_creates_then_merges(self):
        first = self.call(aq.save_answers, {"answers": [{"id": "open-1-0", "answer": LONG}]})
        self.assertEqual((first["answered"], first["total"]), (1, 4))
        second = self.call(aq.save_answers, {"answers": [{"id": "open-1-1", "answer": "```markdown\n" + SKILL + "\n```"}]})
        self.assertEqual(second["answered"], 2)
        self.assertIn("open-1-6", second["missing"])
        text = (self.cwd / aq.DEFAULT_OUTPUT).read_text(encoding="utf-8")
        self.assertTrue(text.startswith(aq.FILE_MARK))
        self.assertEqual(aq.parse_answers(text), {"open-1-0": LONG, "open-1-1": SKILL})
        self.assertIn("### 1.F Próba finałowa: Projekt `open-1-6`", text)
        self.assertNotIn("<!-- answer:x -->", text)  # znacznik z treści zadania jest zneutralizowany

    def test_existing_answers_survive_when_task_disappears(self):
        self.call(aq.save_answers, {"answers": [{"id": "open-2-0", "answer": LONG}]})
        reduced = [dict(WORLDS[0])]
        page = "const WORLDS=" + json.dumps(reduced) + ";\n"
        with mock.patch.object(aq, "load_days", return_value=aq.parse_days(page)):
            result = self.call(aq.save_answers, {"answers": [{"id": "open-1-0", "answer": LONG}]})
        self.assertEqual(result["not_in_game"], ["open-2-0"])
        text = (self.cwd / aq.DEFAULT_OUTPUT).read_text(encoding="utf-8")
        self.assertIn("open-2-0", aq.parse_answers(text))

    def test_rejects_foreign_markdown(self):
        (self.cwd / "notatki.md").write_text("# Moje notatki\n", encoding="utf-8")
        result = self.call(aq.save_answers, {"answers": [{"id": "open-1-0", "answer": LONG}],
                                             "output_path": "notatki.md"})
        self.assertIn("nie jest plikiem odpowiedzi", result["error"])
        self.assertEqual((self.cwd / "notatki.md").read_text(encoding="utf-8"), "# Moje notatki\n")

    def test_rejects_bad_input(self):
        cases = [
            {"answers": [{"id": "open-1-0", "answer": LONG}], "output_path": "wynik.txt"},
            {"answers": [{"id": "nie-ma", "answer": LONG}]},
            {"answers": [{"id": "open-1-0", "answer": "za krótko"}]},
            {"answers": [{"id": "open-1-0", "answer": LONG}, {"id": "open-1-0", "answer": LONG}]},
            {"answers": [{"id": "open-1-0", "answer": LONG + "\n<!-- /answer -->"}]},
            {"answers": []},
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertIn("error", self.call(aq.save_answers, args))
        self.assertFalse(any(self.cwd.iterdir()))


class UrlTests(unittest.TestCase):
    def test_plain_http_is_refused_without_network(self):
        result = json.loads(aq.fetch_questions({"url": "http://example.com/"}))
        self.assertEqual(result["error"], "Dozwolone są tylko publiczne adresy https://.")


if __name__ == "__main__":
    unittest.main()
