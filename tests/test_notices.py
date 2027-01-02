#!/usr/bin/env python3
"""The notices of the car's packages (scripts/ivx-notices, classes-recipe/ivx-notices.bbclass), without a build."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

LAYER = pathlib.Path(__file__).resolve().parent.parent
TOOL = LAYER / "scripts/ivx-notices"
CLASS = (LAYER / "classes-recipe/ivx-notices.bbclass").read_text()
scope = {}
for name in ("ivx_notice_files", "ivx_notice_package"):
    exec(re.search(r"^def %s.*?(?=^\S)" % name, CLASS, re.M | re.S)[0], scope)


def tool(*args, text=""):
    return subprocess.run([sys.executable, TOOL, *map(str, args)], input=text, capture_output=True, text=True)


def write(top, name, text="words\n"):
    (top / name).parent.mkdir(parents=True, exist_ok=True)
    (top / name).write_text(text)
    return top / name


def laid(top):
    return sorted(str(f.relative_to(top)) for f in top.rglob("*") if f.is_file())


class Data(dict):
    def getVar(self, name):
        return self.get(name)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = pathlib.Path(folder.name)
        self.dest = self.top / "out"


class Files(Case):
    def test_the_licence_and_what_stands_beside_it(self):
        licence = write(self.top, "src/LICENSE", "the licence\n")
        write(self.top, "src/NOTICE")
        write(self.top, "src/THIRD_PARTY_LICENSES.md")
        write(self.top, "src/README.md")
        write(self.top, "src/notices.go")
        self.assertEqual(tool("files", self.dest, licence).returncode, 0)
        self.assertEqual(laid(self.dest), ["LICENSE", "NOTICE", "THIRD_PARTY_LICENSES.md"])

    def test_two_of_one_name_are_both_kept_and_one_text_once(self):
        a, b, c = write(self.top, "a/LICENSE", "one\n"), write(self.top, "b/LICENSE", "two\n"), write(self.top, "c/LICENSE", "one\n")
        self.assertEqual(tool("files", self.dest, a, b, c).returncode, 0)
        self.assertEqual(laid(self.dest), ["LICENSE", "LICENSE.2"])

    def test_maybe_a_file(self):
        licence = write(self.top, "src/LICENSE")
        r = tool("files", self.dest, licence, f"maybe:{self.top}/none")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(laid(self.dest), ["LICENSE"])

    def test_a_missing_file_ends_it(self):
        self.assertNotEqual(tool("files", self.dest, self.top / "LICENSE").returncode, 0)


class Go(Case):
    def module(self, path, folder, version="v1.0.0", **more):
        return {"ImportPath": path, "Module": {"Path": path, "Version": version, "Dir": str(folder)}, **more}

    def said(self, *packages):
        return "\n".join(json.dumps(p, indent=1) for p in packages)

    def test_every_linked_module_and_its_c_sources(self):
        a = self.top / "a"
        write(a, "LICENSE")
        write(a, "NOTICE")
        write(a, "c/webrtc/LICENSE", "webrtc's\n")
        write(a, "c/webrtc/PATENTS")
        write(a, "testdata/LICENSE")
        write(a, "license.go")
        main = {"ImportPath": "car/cmd", "Module": {"Path": "car", "Main": True, "Dir": str(self.top)}}
        std = {"ImportPath": "fmt", "Standard": True}
        r = tool("go", self.dest, text=self.said(std, main, self.module("ex.org/a", a), self.module("ex.org/a", a)))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(laid(self.dest), [
            "go/MODULES.txt", "go/ex.org/a@v1.0.0/LICENSE", "go/ex.org/a@v1.0.0/NOTICE",
            "go/ex.org/a@v1.0.0/c/webrtc/LICENSE", "go/ex.org/a@v1.0.0/c/webrtc/PATENTS"])
        self.assertEqual((self.dest / "go/MODULES.txt").read_text(), "ex.org/a@v1.0.0\n")

    def test_a_module_without_a_licence_ends_it_unless_said(self):
        bare = self.top / "bare"
        write(bare, "x.go")
        text = self.said(self.module("ex.org/bare", bare))
        r = tool("go", self.dest, text=text)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ex.org/bare@v1.0.0", r.stderr)
        apache = write(self.top, "common/Apache-2.0")
        r = tool("go", self.dest, "--says", f"ex.org/bare={apache}", text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("go/ex.org/bare@v1.0.0/Apache-2.0", laid(self.dest))

    def test_a_replaced_module_is_read_where_it_is(self):
        there = self.top / "there"
        write(there, "LICENSE")
        one = {"ImportPath": "ex.org/r", "Module": {"Path": "ex.org/r", "Version": "v0.0.1", "Replace": {"Path": "../there", "Dir": str(there)}}}
        self.assertEqual(tool("go", self.dest, text=self.said(one)).returncode, 0)
        self.assertIn("go/ex.org/r@v0.0.1/LICENSE", laid(self.dest))

    def test_gos_own_library_and_nothing_linked(self):
        a = self.top / "a"
        write(a, "LICENSE")
        text = self.said(self.module("ex.org/a", a))
        goroot = self.top / "goroot"
        goroot.mkdir()
        self.assertNotEqual(tool("go", self.dest, "--goroot", goroot, text=text).returncode, 0)
        write(goroot, "LICENSE", "go's\n")
        self.assertEqual(tool("go", self.dest, "--goroot", goroot, text=text).returncode, 0)
        self.assertIn("go/std/LICENSE", laid(self.dest))
        self.assertNotEqual(tool("go", self.dest, text="").returncode, 0)

    @unittest.skipUnless(shutil.which("go"), "no go on this machine")
    def test_what_go_list_itself_says(self):
        write(self.top, "dep/go.mod", "module ex.org/dep\n\ngo 1.21\n")
        write(self.top, "dep/dep.go", "package dep\n\nfunc F() {}\n")
        write(self.top, "dep/LICENSE")
        write(self.top, "car/go.mod", "module ex.org/car\n\ngo 1.21\n\nrequire ex.org/dep v0.0.0\n\nreplace ex.org/dep => ../dep\n")
        write(self.top, "car/main.go", 'package main\n\nimport "ex.org/dep"\n\nfunc main() { dep.F() }\n')
        env = dict(os.environ, GOFLAGS="", GOWORK="off", GOPROXY="off", GOTOOLCHAIN="local")
        said = subprocess.run(["go", "list", "-deps", "-json", "."], cwd=self.top / "car", env=env, capture_output=True, text=True, check=True).stdout
        r = tool("go", self.dest, text=said)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(laid(self.dest), ["go/MODULES.txt", "go/ex.org/dep@v0.0.0/LICENSE"])


class Class(unittest.TestCase):
    def test_the_recipes_files_without_gos_modules(self):
        d = Data(S="/w/git", LIC_FILES_CHKSUM="file://LICENSE;md5=1 file:///c/Apache-2.0;md5=2 file://pkg/mod/x@v1/LICENSE;md5=3;spdx=MIT",
                 IVX_NOTICE_FILES="/w/NOTE")
        self.assertEqual(scope["ivx_notice_files"](d), "/w/git/LICENSE /c/Apache-2.0 /w/NOTE")

    def test_not_a_plugins_package(self):
        d = Data(PN="ivx-hmi")
        takes = lambda p: scope["ivx_notice_package"](d, p)
        self.assertEqual([p for p in ("ivx-hmi-dbg", "ivx-hmi-src", "ivx-plugin-web-radio", "ivx-plugin-tool", "ivx-system-ui", "ivx-dials") if takes(p)],
                         ["ivx-plugin-tool", "ivx-system-ui", "ivx-dials"])

    def test_the_recipes_that_make_a_bundles_packages_inherit_it(self):
        for name in ("nina-car-core", "nina-car-rules", "nina-wake", "metis-rt", "ivx-vehicle-key", "ivx-network-filter",
                     "ivx-hmi", "ivx-nina-view", "ivx-plugin-tool", "wireplumber-config-ivx-aud"):
            found = list(LAYER.glob(f"**/{name}_*.bb"))
            self.assertEqual(len(found), 1, name)
            self.assertRegex(found[0].read_text(), r"(?m)^inherit\b.*\bivx-notices\b", name)


if __name__ == "__main__":
    unittest.main()
