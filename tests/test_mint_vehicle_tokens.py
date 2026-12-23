"""python3 -m unittest discover tests"""
import base64, json, subprocess, tempfile, unittest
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

    def mint(self):
        return subprocess.run([TOOL, self.root, "image-1"], capture_output=True, text=True)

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

    def test_every_image_has_another_key_and_no_private_one(self):
        self.mint()
        first = self.public.read_text()
        self.mint()
        self.assertNotEqual(first, self.public.read_text())
        for f in self.root.rglob("*"):
            self.assertFalse(f.is_file() and b"PRIVATE" in f.read_bytes(), f)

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
