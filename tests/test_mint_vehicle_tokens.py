"""python3 -m unittest discover tests"""
import base64, json, os, subprocess, tempfile, unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "scripts/mint-vehicle-tokens"


class Mint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.scopes = self.root / "etc/ivx/vehicle"
        self.public = self.root / "etc/kuksa-val/jwt.key.pub"
        self.scopes.mkdir(parents=True)
        self.public.parent.mkdir()
        self.public.write_text("published key")

    def mint(self, *more):
        return subprocess.run([TOOL, self.root, "image-1", *more], capture_output=True, text=True)

    def test_a_token_verifies_with_the_images_key_and_says_what_was_asked(self):
        (self.scopes / "observer.scope").write_text("# speed\nread:Vehicle.Speed\nread:Vehicle.Cabin.Row2.X\n")
        r = self.mint()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.scopes / "observer.scope").exists())
        token = self.scopes / "observer.token"
        self.assertEqual(token.stat().st_mode & 0o777, 0o600)
        body, signature = token.read_bytes().rsplit(b".", 1)
        claims = json.loads(base64.urlsafe_b64decode(body.split(b".")[1] + b"=="))
        self.assertEqual(claims["scope"], "read:Vehicle.Cabin.Row2.X read:Vehicle.Speed")
        self.assertEqual((claims["sub"], claims["aud"]), ("observer", ["kuksa.val"]))
        (self.root / "s").write_bytes(base64.urlsafe_b64decode(signature + b"=="))
        check = lambda data: subprocess.run(["openssl", "dgst", "-sha256", "-verify", self.public, "-signature",
                                             self.root / "s"], input=data, capture_output=True).returncode
        self.assertEqual(check(body), 0)
        self.assertNotEqual(check(body + b"x"), 0)

    def test_a_group_of_the_image_may_read_its_token_and_a_missing_one_stops_the_build(self):
        (self.scopes / "x.scope").write_text("group:reader\nread:Vehicle.Speed\n")
        self.assertNotEqual(self.mint().returncode, 0)
        self.assertEqual(self.public.read_text(), "published key")
        (self.root / "etc/group").write_text(f"other:x:1:\nreader:x:{os.getgid()}:\n")
        r = self.mint()
        self.assertEqual(r.returncode, 0, r.stderr)
        seen = (self.scopes / "x.token").stat()
        self.assertEqual((seen.st_mode & 0o777, seen.st_gid), (0o640, os.getgid()))
        claims = json.loads(base64.urlsafe_b64decode((self.scopes / "x.token").read_bytes().split(b".")[1] + b"=="))
        self.assertEqual(claims["scope"], "read:Vehicle.Speed")

    def test_every_image_has_another_key_and_no_private_one(self):
        self.mint()
        first = self.public.read_text()
        self.mint()
        self.assertNotEqual(first, self.public.read_text())
        for f in self.root.rglob("*"):
            self.assertFalse(f.is_file() and b"PRIVATE" in f.read_bytes(), f)

    def test_a_car_that_updates_its_plugins_keeps_the_key_for_root_only(self):
        r = self.mint("--keep-key")
        self.assertEqual(r.returncode, 0, r.stderr)
        key = self.root / "etc/kuksa-val/jwt.key"
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        public = subprocess.run(["openssl", "rsa", "-in", key, "-pubout"], capture_output=True, text=True).stdout
        self.assertEqual(public, self.public.read_text())
        self.mint()
        self.assertFalse(key.exists())

    def test_a_wrong_scope_or_an_empty_file_stops_the_build_and_changes_nothing(self):
        for text in ("write:Vehicle.Speed", "read:", "read:vehicle.speed", "# nothing\n"):
            (self.scopes / "x.scope").write_text(text)
            self.assertNotEqual(self.mint().returncode, 0, text)
            self.assertEqual(self.public.read_text(), "published key")

    def test_an_image_without_a_databroker_key_is_refused(self):
        self.public.unlink()
        self.assertNotEqual(self.mint().returncode, 0)


if __name__ == "__main__":
    unittest.main()
