"""Nina's two programs in the supervisor's tree meet at the same addresses: what her view asks for, her core opens."""
import json
import pathlib

TREE = pathlib.Path(__file__).parents[1] / "recipes-nina/nina-car-core/files/nina.json"


def programs():
    return {c["name"]: c for c in json.loads(TREE.read_text())["children"]}


def opened(core, option):
    """the address behind an option of her core's command line"""
    cmd = core["start_cmd"]
    assert option in cmd, f"nina_core does not say {option}"
    return cmd[cmd.index(option) + 1]


def test_the_view_asks_where_the_core_answers():
    # Without -pages her view never told the System UI day or night, and nothing said so (28 December 2026).
    p = programs()
    env = p["nina_view"]["env"]
    assert env["NINA_PAGES"] == opened(p["nina_core"], "-pages")
    assert env["NINA_GRPC"] == opened(p["nina_core"], "-grpc")


def test_the_view_may_open_them():
    # The view runs as a user of its own: the pages' socket is given to her group.
    p = programs()
    assert p["nina_view"]["user"] != p["nina_core"]["user"]
    assert opened(p["nina_core"], "-pages-group") == "nina"
