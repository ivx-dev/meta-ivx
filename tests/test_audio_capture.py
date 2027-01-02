#!/usr/bin/env python3
"""The package ivx-audio-capture: who hears the microphone, off in every image, brought by a bundle. It switches the session
manager's hook, ivx-audiod and Nina's core together. Should only part of it be so, the safe side is deaf; without it all
three are as before. The programs' own half states (a hook without the service, a service without the hook, a core without
a grant) are ivx-hmi's and nina-car's tests; here: that the package and the units cannot make a half of it."""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).parents[1]
HMI_DIR = ROOT / "dynamic-layers/qt6-layer/recipes-ivx/ivx-hmi"
HMI = HMI_DIR / "ivx-hmi_git.bb"
UNIT = HMI_DIR / "files/ivx-audiod.service"
SWITCH = HMI_DIR / "files/audio-capture.env"
CORE_DIR = ROOT / "recipes-nina/nina-car-core"
TREE = CORE_DIR / "files/nina.json"
PATH = "/usr/share/ivx/audio-capture.env"
PACKAGE = "ivx-audio-capture"


def value(recipe, variable):
    """the words of `variable` in a recipe, += lines and continuation lines together"""
    text = recipe.read_text().replace("\\\n", " ")
    return " ".join(re.findall(r'^' + re.escape(variable) + r'\s*\+?=\s*"([^"]*)"', text, re.M)).split()


def requirements(words):
    return re.findall(r"[\w.+-]+(?: \(= [^)]+\))?", " ".join(words))


def env_file(there):
    """what the package's file says, or nothing without it"""
    out = {}
    if there:
        for line in SWITCH.read_text().splitlines():
            if line and not line.startswith("#"):
                name, _, text = line.partition("=")
                out[name] = text.strip('"')
    return out


def audiod(installed):
    """ivx-audiod's command line as systemd makes it: Environment, then EnvironmentFile over it; an unquoted $NAME is
    its words, and none for an empty one"""
    unit = UNIT.read_text()
    env = dict(m.split("=", 1) for m in re.findall(r"^Environment=(.*)$", unit, re.M))
    for path in re.findall(r"^EnvironmentFile=(.*)$", unit, re.M):
        if path.lstrip("-") == PATH:
            assert installed or path.startswith("-"), "without the package the unit would not start"
            env.update(env_file(installed))
    argv = []
    for word in re.search(r"^ExecStart=(.*)$", unit, re.M).group(1).split():
        argv += env.get(word[1:], "").split() if word.startswith("$") else [word]
    return argv


def core(installed):
    """nina-car-core's command line as Theia's supervisor makes it of her file of the tree: env, then the env_files over it"""
    child = json.loads(TREE.read_text().replace("@VERSION@", "1"))["children"][0]
    env = dict(child["env"])
    for path in child["env_files"]:
        if path.lstrip("-") == PATH:
            assert installed or path.startswith("-"), "without the package she would not start"
            env.update(env_file(installed))
    argv = []
    for word in child["start_cmd"]:
        argv += env.get(word[1:], "").split() if word.startswith("$") else [word]
    return argv


class HalfStates(unittest.TestCase):
    def test_without_the_package_all_three_are_as_before(self):
        assert audiod(False) == ["/usr/bin/ivx-audiod"], audiod(False)
        assert "-audio-capture=false" in core(False) and "-audio-capture=true" not in core(False), core(False)
        for recipe in ROOT.rglob("*.bb"):
            if recipe.name.startswith("wireplumber-config"):
                assert "hold-capture" not in recipe.read_text(), f"{recipe.name}: the hook would be in every image"

    def test_one_file_switches_both_programs(self):
        assert "--audio-capture" in audiod(True), audiod(True)
        assert "-audio-capture=true" in core(True), core(True)
        assert f"${{datadir}}/ivx/{SWITCH.name}" in value(HMI, "FILES:" + PACKAGE)
        assert "${D}${datadir}/ivx/audio-capture.env" in HMI.read_text()

    def test_the_hook_comes_in_the_same_package(self):
        files = value(HMI, "FILES:" + PACKAGE)
        assert files == ["${datadir}/wireplumber/scripts/ivx/hold-capture.lua",
                         "${sysconfdir}/wireplumber/wireplumber.conf.d/70-ivx-capture.conf", "${datadir}/ivx/audio-capture.env"], files
        for file in files[:2]:
            assert "${D}" + file in HMI.read_text() and "${S}/audiod/wireplumber/" + file.rsplit("/", 1)[1] in HMI.read_text(), file

    def test_not_beside_programs_that_do_not_read_the_switch(self):
        asked = requirements(value(HMI, "RDEPENDS:" + PACKAGE))
        given = requirements(value(HMI, "RPROVIDES:ivx-audiod")) + requirements(value(CORE_DIR / "nina-car-core_git.bb", "RPROVIDES:${PN}"))
        for want in ["ivx-audio-capture-service (= 1)", "ivx-audio-capture-core (= 1)"]:
            assert want in asked and want in given, (want, asked, given)
        for program in ["ivx-audiod", "nina-car-core", "wireplumber-config-ivx-aud"]:
            assert program in asked, asked

    def test_the_microphones_mute_is_kept_where_the_service_may_write(self):
        argv = audiod(True)
        kept = argv[argv.index("--capture-state") + 1]
        folder = re.search(r"^StateDirectory=(\S+)$", UNIT.read_text(), re.M)
        assert folder and kept.startswith(f"/var/lib/{folder.group(1)}/"), (kept, folder)


class Image(unittest.TestCase):
    def test_no_image_has_it_by_itself(self):
        for recipe in [*ROOT.rglob("*.bb"), *ROOT.rglob("*.bbappend"), *ROOT.rglob("*.inc")]:
            text = recipe.read_text().replace("\\\n", " ")
            for line in text.splitlines():
                if re.match(r"\s*(RDEPENDS|RRECOMMENDS|IMAGE_INSTALL)\b", line) and not line.startswith("RDEPENDS:" + PACKAGE):
                    assert not re.search(r"(?<![\w-])" + PACKAGE + r"(?![\w-])", line), f"{recipe.name}: {line}"
        assert PACKAGE in value(HMI, "PACKAGES")


if __name__ == "__main__":
    unittest.main()
