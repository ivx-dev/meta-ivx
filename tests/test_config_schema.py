#!/usr/bin/env python3
"""A board's configuration package and the software it speaks to: a package with the ReSpeaker array's files asks for an
ivx-target-apply that knows the setting `respeaker` (schema 2) and a Nina core that knows the flags of her levels
(nina-mic-args); the software says so; a package without the array asks for schema 1 alone, which every ivx-audiod
still gives. So an older ivx-audiod or nina-car-core is not laid beside the newer configuration."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).parents[1]
CLASS = ROOT / "classes-recipe/ivx-config.bbclass"
HMI = ROOT / "dynamic-layers/qt6-layer/recipes-ivx/ivx-hmi/ivx-hmi_git.bb"
CORE = ROOT / "recipes-nina/nina-car-core/nina-car-core_git.bb"


def provides(recipe, package):
    """what a package of a recipe says it provides (RPROVIDES:package, += lines together)"""
    out = []
    for m in re.finditer(r'^RPROVIDES:' + re.escape(package) + r'\s*\+?=\s*"([^"]*)"', recipe.read_text(), re.M):
        out += re.findall(r"[\w.+-]+ \(= [^)]+\)|[\w.+-]+", m.group(1))
    return out


def asked(respeaker):
    """what the configuration package asks for, with or without the array's file (the class's own expression)"""
    m = re.search(r'^RDEPENDS:\$\{PN\} \+= "\$\{@(.*)\}"$', CLASS.read_text(), re.M)
    assert m, "the class's RDEPENDS is not one expression of IVX_CONFIG_RESPEAKER"

    class D:
        def getVar(self, name):
            return {"IVX_CONFIG_RESPEAKER": "respeaker.env" if respeaker else None}.get(name)

    return re.findall(r"[\w.+-]+ \(= [^)]+\)", eval(m.group(1), {}, {"d": D()}))


class Schema(unittest.TestCase):
    def test_the_array_asks_for_the_software_that_knows_it(self):
        assert asked(True) == ["ivx-config-schema (= 2)", "nina-mic-args (= 1)"], asked(True)

    def test_without_the_array_schema_1_as_before(self):
        assert asked(False) == ["ivx-config-schema (= 1)"], asked(False)

    def test_what_is_asked_is_given(self):
        given = provides(HMI, "ivx-audiod") + provides(CORE, "${PN}")
        for want in asked(True) + asked(False):
            assert want in given, f"{want}: nothing provides it ({given})"


RULE = ROOT / "dynamic-layers/qt6-layer/recipes-ivx/ivx-hmi/files/70-ivx-respeaker.rules"


class Rule(unittest.TestCase):
    """The array's udev rule, in ivx-audiod's package (a configuration package may write only target.d and WirePlumber's
    file): one line, the array alone, to ivx-audiod's user alone, running nothing."""

    def test_one_line_the_array_to_audiods_user(self):
        lines = [l for l in RULE.read_text().splitlines() if l.strip() and not l.startswith("#")]
        assert lines == ['SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="2886", ATTR{idProduct}=="0018", '
                         'OWNER="pipewire", MODE="0600"'], lines

    def test_in_audiods_package(self):
        bb = HMI.read_text()
        assert "file://70-ivx-respeaker.rules" in bb
        assert "${D}${nonarch_base_libdir}/udev/rules.d/70-ivx-respeaker.rules" in bb
        files = re.search(r'^FILES:ivx-audiod = "([^"]*)"', bb, re.M | re.S).group(1)
        assert "${nonarch_base_libdir}/udev/rules.d/70-ivx-respeaker.rules" in files, files

    def test_not_in_the_configuration_package(self):
        assert "udev" not in re.search(r'^FILES:\$\{PN\} = "([^"]*)"', CLASS.read_text(), re.M).group(1)


if __name__ == "__main__":
    unittest.main()
