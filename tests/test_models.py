import copy
import unittest

from employmentcrew import render


class RoleModels(unittest.TestCase):
    def test_a_role_on_another_provider_runs_on_its_tiers_claude_and_hands_drafting_to_its_model(self):
        c = copy.deepcopy(render.load())
        role = next(r for r in c["crew"]["roles"] if r != c["crew"].get("manager") and (c["crew"]["roles"][r] or {}).get("claude_code"))
        c["models"].setdefault("providers", {})["openai"] = {"deep": "gpt-x", "standard": "gpt-x", "light": "gpt-x"}
        c["agents"][role]["model"] = "openai:standard"
        self.assertIn("model: claude-", render.agent_file(c, role))
        self.assertIn("crewkit model run openai/gpt-x", render.brief_file(c, role))

    def test_with_no_model_named_nothing_changes(self):
        c = render.load()
        role = next(r for r in c["crew"]["roles"] if (c["crew"]["roles"][r] or {}).get("claude_code"))
        self.assertNotIn("## Your model", render.brief_file(c, role))
