#!/usr/bin/env python3
"""What the System UI's package says of the plugin.yaml keys it knows (classes-recipe/ivx-plugin-interface.bbclass), without a build."""
import pathlib
import re
import tempfile
import unittest

CLASS = pathlib.Path(__file__).resolve().parent.parent / "classes-recipe/ivx-plugin-interface.bbclass"
scope = {}
exec(re.search(r"^def ivx_manifest_keys.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
keys = scope["ivx_manifest_keys"]
exec(re.search(r"^def ivx_plugin_keys.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
asks = scope["ivx_plugin_keys"]
exec(re.search(r"^def ivx_plugin_version.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
version = scope["ivx_plugin_version"]
for name in ("ivx_plugin_rights", "ivx_scopes"):
    exec(re.search(r"^def %s.*?(?=^\S)" % name, CLASS.read_text(), re.M | re.S)[0], scope)
rights, scopes = scope["ivx_plugin_rights"], scope["ivx_scopes"]
exec(re.search(r"^def ivx_nina_form.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
form = scope["ivx_nina_form"]
RISING = CLASS.with_name("ivx-rising.bbclass")
exec(re.search(r"^def ivx_rising.*?(?=^\S)", RISING.read_text(), re.M | re.S)[0], scope)
rising = scope["ivx_rising"]


def reader(inside):
    return 'const auto x = object(root["provides"], "provides", {"persona"});\n const auto system = object(root["system"], "system", {%s});\n' % inside


def own(inside):  # ivx-hmi's Plugin.cpp from 2026-12-28: the list in a function of its own, which the store reads too
    return 'QStringList systemKeys() { return {%s}; }\n const auto system = object(root["system"], "system", systemKeys());\n' % inside


class NinaForm(unittest.TestCase):
    def test_a_form_of_4_or_later_is_asked_for_and_an_earlier_one_is_not(self):
        self.assertEqual(form("form: 4   # of nina/\nstate: {}\n"), 4)
        self.assertEqual(form("# a note\nform: 5\n"), 5)
        for older in ("form: 2   # of nina/\n", "form: 3\n", "state: {}\n", "  form: 4\n"):
            self.assertIsNone(form(older), older)


class Rising(unittest.TestCase):
    def test_the_count_comes_where_bitbake_has_none(self):
        for was in ("0.1+gitAUTOINC+934229ac8d", "0.1+git0+934229ac8d", "0.1+git+934229ac8d", "0.1+git@PRSERV_PV_AUTOINC@+934229ac8d"):      # the last: as package.bbclass has it by then
            self.assertEqual(rising(was, 412), "0.1+git412+934229ac8d")
        self.assertEqual(rising("0.2+git0+b44c78f358_d7752cde0d", 7), "0.2+git7+b44c78f358_d7752cde0d")

    def test_what_names_no_commit_or_has_a_count_stays(self):
        for was in ("6.12.0", "0.1+git", "0.1+git412+934229ac8d", "0.3.1"):
            self.assertEqual(rising(was, 9), was)

    def test_a_plugins_release_still_names_its_commits(self):
        self.assertEqual(version("version: 0.3.1\n", rising("0.1+git0+934229ac8d", 412), "r6.0"), ("0.3.1", "r6.0.g934229ac8d"))


class Rights(unittest.TestCase):
    HAS = {"ivx-cabin.scope": "# what it reads\ngroup:ivx-cabin\nread:Vehicle.Speed\nread:Vehicle.Cabin.Door.*\n"}

    def test_a_right_more_or_less_is_another_word(self):
        was = rights("cabin", self.HAS)
        self.assertRegex(was, r"^ivx-plugin-rights\(cabin\.[0-9a-f]{16}\)$")
        text = self.HAS["ivx-cabin.scope"]
        for other in ({"ivx-cabin.scope": text + "read:Vehicle.Width\n"}, {"ivx-cabin.scope": text.replace("read:Vehicle.Speed\n", "")},
                      {"ivx-cabin.scope": text.replace("read:Vehicle.Speed", "actuate:Vehicle.Speed")}, {"ivx-other.scope": text}, {**self.HAS, "ivx-other.scope": ""}):
            self.assertNotEqual(rights("cabin", other), was, other)
        self.assertNotEqual(rights("climate", self.HAS), was)

    def test_order_and_comments_do_not_count(self):
        self.assertEqual(rights("cabin", {"ivx-cabin.scope": "read:Vehicle.Cabin.Door.*   read:Vehicle.Speed # why\n\ngroup:ivx-cabin\nread:Vehicle.Speed"}), rights("cabin", self.HAS))

    def test_the_lists_are_those_of_the_one_package(self):
        with tempfile.TemporaryDirectory() as root:
            at = pathlib.Path(root) / "etc/ivx/vehicle"
            at.mkdir(parents=True)
            for name in ("ivx-cabin.scope", "ivx-cabin-set.scope", "ivx-cabin.token"):
                (at / name).write_text(name)
            self.assertEqual(scopes(root, ["/usr/lib/x", "/etc/ivx/vehicle/ivx-cabin.scope"]), {"ivx-cabin.scope": "ivx-cabin.scope"})
            self.assertEqual(sorted(scopes(root, ["/etc/ivx/vehicle"])), ["ivx-cabin-set.scope", "ivx-cabin.scope"])
            self.assertEqual(scopes(root, ["/usr/lib/x"]), {})


class Keys(unittest.TestCase):
    def test_the_first_three_go_without(self):
        self.assertEqual(keys(reader('"services", "folders", "memory_mb"')), [])

    def test_each_later_key_is_said(self):
        self.assertEqual(keys(reader('"services", "folders", "memory_mb", "address_families"')), ["system.address_families"])
        self.assertEqual(keys(reader('"units", "services", "folders",\n   "memory_mb", "address_families"')), ["system.address_families", "system.units"])

    def test_the_list_in_its_own_function(self):
        self.assertEqual(keys(own('"services", "folders", "memory_mb", "address_families", "units"')), ["system.address_families", "system.units"])
        self.assertIsNone(keys(own('"services", "folders", "memory_mb"') + reader('"services", "folders", "memory_mb"')))  # two lists: which?

    def test_a_list_that_can_not_be_read_is_no_empty_one(self):
        good = reader('"services", "folders", "memory_mb"')
        for text in ("", good + good, reader("SystemKeys"), reader('"services", "folders"'), reader('"services", "folders", "memory_mb", Extra'), reader("")):
            self.assertIsNone(keys(text), text)


class Plugin(unittest.TestCase):
    def test_a_plugin_without_the_section_asks_for_nothing(self):
        self.assertEqual(asks("name: a\nview:\n  system: x\n"), [])

    def test_what_is_younger_is_asked_for_and_the_oldest_three_are_not(self):
        self.assertEqual(asks("name: a\n# system:\nsystem:\n  # why\n  folders: [state]   # x\n\n  units:\n    a.service:\n      address_families: [bluetooth]\n  memory_mb: 5\nview:\n  title: A\n"), ["system.units"])
        self.assertEqual(asks("system:   # x\n  address_families: [netlink]\n  services:\n    - {name: x}\n"), ["system.address_families"])

    def test_a_key_nobody_knows_is_asked_for_too(self):
        self.assertEqual(asks("system:\n  later: 1\n"), ["system.later"])     # and no car gives it

    def test_another_way_to_write_it_is_no_empty_one(self):
        for text in ("system: {address_families: [netlink]}\n", '"system":\n  units: 1\n', "system:\n  \"units\": 1\n", "system:\n  - units\n", "system:\n    units: 1\n  folders: 1\n"):
            self.assertIsNone(asks(text), text)


class Version(unittest.TestCase):
    def test_the_package_has_the_plugins_version_and_the_commits_are_in_the_release(self):
        self.assertEqual(version("name: a\nversion: 0.2.1\n", "0.1+git0+d43a1e016d", "r5.0"), ("0.2.1", "r5.0.gd43a1e016d"))
        self.assertEqual(version("version: \"1.0.0\"  # x\n", "0.1+git0+d020e6e75d_502026193f", "r0.0"), ("1.0.0", "r0.0.gd020e6e75d_502026193f"))
        self.assertEqual(version("version: 1.0.0\n", "3", "r1.0"), ("1.0.0", "r1.0"))

    def test_no_version_or_two_or_another_kind_is_none(self):
        for text in ("name: a\n", "version: 0.2\n", "version: 1.0.0\nversion: 1.0.1\n", "view:\n  version: 1.0.0\n", "version: 1.0.0-rc1\n"):
            self.assertIsNone(version(text, "0.1+git0+aa", "r0"), text)


if __name__ == "__main__":
    unittest.main()
