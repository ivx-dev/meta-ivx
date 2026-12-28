#!/usr/bin/env python3
"""What the System UI's package says of the plugin.yaml keys it knows (classes-recipe/ivx-plugin-interface.bbclass), without a build."""
import pathlib
import re
import unittest

CLASS = pathlib.Path(__file__).resolve().parent.parent / "classes-recipe/ivx-plugin-interface.bbclass"
scope = {}
exec(re.search(r"^def ivx_manifest_keys.*?(?=^\S)", CLASS.read_text(), re.M | re.S)[0], scope)
keys = scope["ivx_manifest_keys"]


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


if __name__ == "__main__":
    unittest.main()
