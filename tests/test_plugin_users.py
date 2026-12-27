"""python3 -m unittest discover tests"""
import subprocess, tempfile, unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "scripts/plugin-users"
BASE = {"passwd": "root:x:0:0:root:/root:/bin/sh\nivx-phone:x:913:913:IVX plugin phone:/nonexistent:/sbin/nologin\nmpd:x:899:899::/:/sbin/nologin\n",
        "group": "root:x:0:\nivx-phone:x:913:\nmpd:x:899:\naudio:x:898:\n", "shadow": "root:*:1::::::\nivx-phone:!:1::::::\n", "gshadow": "root:*::\n"}


class PluginUsers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for d in ("etc", "usr/lib/theia/tree.d", "usr/share/ivx/plugins/radio", "usr/share/ivx/plugins/phone"):
            (self.root / d).mkdir(parents=True)
        for n, t in BASE.items():
            (self.root / "etc" / n).write_text(t)
        (self.root / "etc/shadow").chmod(0o400)
        (self.root / "usr/lib/theia/tree.d/ivx-air-standin.json").write_text("{}")
        (self.root / "usr/lib/theia/tree.d/nina.json").write_text("{}")

    def run_it(self, *more):
        return subprocess.run([TOOL, self.root, *more], capture_output=True, text=True)

    def etc(self, n):
        return (self.root / "etc" / n).read_text()

    def test_each_plugin_has_its_user_and_the_bases_stay(self):
        r = self.run_it()
        self.assertEqual((r.returncode, r.stdout), (0, "made: ivx-air-standin ivx-radio\n"), r.stderr)
        self.assertEqual(self.etc("passwd"), BASE["passwd"] + "ivx-air-standin:x:897:897:IVX plugin air-standin:/nonexistent:/sbin/nologin\n"
                         "ivx-radio:x:896:896:IVX plugin radio:/nonexistent:/sbin/nologin\n")       # 899 and 898 are taken
        self.assertEqual(self.etc("group"), BASE["group"] + "ivx-air-standin:x:897:\nivx-radio:x:896:\n")
        self.assertIn("\nivx-radio:!:", self.etc("shadow"))                                         # nobody enters as it
        self.assertEqual((self.root / "etc/shadow").stat().st_mode & 0o777, 0o400)
        self.assertEqual(self.run_it().stdout, "made:\n")                                           # a second time: nothing

    def test_an_empty_image_is_as_before(self):
        self.run_it()
        self.assertEqual(self.run_it("--remove").stdout, "removed: ivx-air-standin ivx-radio\n")
        self.assertEqual({n: self.etc(n) for n in BASE}, BASE)

    def test_a_name_that_is_anothers_ends_the_build(self):
        for n, line in (("passwd", "ivx-radio:x:500:500:the radio:/:/bin/sh\n"), ("group", "ivx-radio:x:500:\n")):
            (self.root / "etc" / n).write_text(BASE[n] + line)
            r = self.run_it()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("ivx-radio is", r.stderr)
            (self.root / "etc" / n).write_text(BASE[n])


if __name__ == "__main__":
    unittest.main()
