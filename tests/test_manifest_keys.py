#!/usr/bin/env python3
"""What the System UI's package says of the plugin.yaml keys it knows (classes-recipe/ivx-plugin-interface.bbclass), without a build."""
import pathlib
import re
import unittest

CLASS = pathlib.Path(__file__).resolve().parent.parent / "classes-recipe/ivx-plugin-interface.bbclass"
scope = {}
exec(re.search(r"^def ivx_manifest_keys.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
keys = scope["ivx_manifest_keys"]
exec(re.search(r"^def ivx_plugin_keys.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
asks = scope["ivx_plugin_keys"]
exec(re.search(r"^def ivx_plugin_version.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
version = scope["ivx_plugin_version"]


def reader(inside):
    return 'const auto x = object(root["provides"], "provides", {"persona"});\n const auto system = object(root["system"], "system", {%s});\n' % inside


def own(inside):  # ivx-hmi's Plugin.cpp from 2026-12-28: the list in a function of its own, which the store reads too
    return 'QStringList systemKeys() { return {%s}; }\n const auto system = object(root["system"], "system", systemKeys());\n' % inside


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
