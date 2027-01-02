#!/usr/bin/env python3
"""Nina's two programs in the supervisor's tree meet at the same addresses: what her view asks for, her core opens."""
import json
import pathlib
import unittest

TREE = pathlib.Path(__file__).parents[1] / "recipes-nina/nina-car-core/files/nina.json"


def programs():
    return {c["name"]: c for c in json.loads(TREE.read_text())["children"]}


def opened(core, option):
    """the address behind an option of her core's command line"""
    cmd = core["start_cmd"]
    assert option in cmd, f"nina_core does not say {option}"
    return cmd[cmd.index(option) + 1]


class Addresses(unittest.TestCase):
    def test_the_view_asks_where_the_core_answers(self):
        # Without -pages her view never told the System UI day or night, and nothing said so (28 December 2026).
        p = programs()
        env = p["nina_view"]["env"]
        assert env["NINA_PAGES"] == opened(p["nina_core"], "-pages")
        assert env["NINA_GRPC"] == opened(p["nina_core"], "-grpc")

    def test_the_view_may_open_them(self):
        # The view runs as a user of its own: the pages' socket is given to her group.
        p = programs()
        assert p["nina_view"]["user"] != p["nina_core"]["user"]
        assert opened(p["nina_core"], "-pages-group") == "nina"

    def test_her_rules_keep_what_they_keep(self):
        # Without it a fault told once is told again at the next question (the owner's decision, 2 January 2027).
        assert "-rules-keep" in programs()["nina_core"]["start_cmd"]

    def test_who_stands_in_for_her_is_a_plugin(self):
        # Installed by a person, never the system's: she finds them among the car's plugins (29 December 2026).
        core = programs()["nina_core"]
        assert opened(core, "-plugins") == "/usr/share/ivx/plugins"
        assert "-personas" not in core["start_cmd"]
        assert not list(TREE.parents[2].glob("*personas*")), "a recipe brings persons with the system"


if __name__ == "__main__":
    unittest.main()
