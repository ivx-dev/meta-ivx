"""python3 -m unittest discover tests

The script of ivx-vehicle-key in a folder of its own, with made-up keys; mount and systemctl are played. Every case runs as well against
the script with one rule taken away, and must then fail (Controls). With IVX_DATABROKER=<a databroker program> and IVX_VSS=<its vss.json>
the Databroker itself is asked too.
"""
import base64, json, os, shutil, signal, socket, stat, subprocess, sys, tempfile, time, unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1] / "recipes-connectivity/ivx-vehicle-key/files"
SCRIPT = FILES / "vehicle-key"

# Each call of these is a step after which the power may go: CUT=n ends the whole run at the nth, before it is done.
PLAYED = ("openssl", "mv", "cp", "sync", "rm", "chmod", "mkdir", "mount", "umount", "systemctl")
PLAY = r"""#!/bin/sh
me=${0##*/}
if [ -n "${FAIL:-}" ] && [ "$me" = openssl ]; then
    echo x >> "$PLAY_AT/steps"
    [ "$(wc -l < "$PLAY_AT/steps")" != "$FAIL" ] || exit 1
fi
if [ -n "${CUT:-}" ]; then
    echo x >> "$PLAY_AT/steps"
    [ "$(wc -l < "$PLAY_AT/steps")" -lt "$CUT" ] || /bin/kill -9 0
fi
case $me in
# The cases run the script many times over: shorter keys, for time's sake, but where the length is looked at.
openssl) if [ -e "$PLAY_AT/short" ] && [ "$1" = genrsa ]; then PATH=${PATH#*:} exec openssl genrsa -out "$3" 2048; else PATH=${PATH#*:} exec openssl "$@"; fi ;;
mount) [ "$1" = --bind ] && /bin/cp -p "$3" "$3.under" && /bin/cat "$2" > "$3" && echo "mount $3" >> "$PLAY_AT/log" ;;
umount) /bin/mv "$1.under" "$1" && echo "umount $1" >> "$PLAY_AT/log" ;;
systemctl) if [ "$1" = is-failed ]; then [ -e "$PLAY_AT/broker-failed" ]; else echo "$*" >> "$PLAY_AT/log"; fi ;;
*) PATH=${PATH#*:} exec $me "$@" ;;
esac
"""
CLAIMS = {"news": ("read:Vehicle.Speed",), "cabin": ("actuate:Vehicle.Cabin.A", "read:Vehicle.Cabin.*")}
OLD = 1_600_000_000


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def unb64(data):
    return base64.urlsafe_b64decode(data + b"=" * (-len(data) % 4))


def sh(*command, **more):
    return subprocess.run(command, check=True, capture_output=True, **more).stdout


def pair(at):
    sh("openssl", "genrsa", "-out", at, "2048")
    sh("openssl", "rsa", "-in", at, "-pubout", "-out", f"{at}.pub")
    return at


class Unit:
    """A unit as its image leaves it: the former public half (and key), a CA's file, tokens."""

    def __init__(self, at, script=SCRIPT, former_key=True, template=None):
        self.at, self.script = Path(at), Path(script)
        self.root = self.at / "root"
        self.tokens, self.kuksa, self.own = self.root / "etc/ivx/vehicle", self.root / "etc/kuksa-val", self.root / "etc/ivx/vehicle-key"
        self.tokens.mkdir(parents=True)
        self.kuksa.mkdir()
        for d in (self.tokens.parent, self.tokens, self.kuksa):
            d.chmod(0o755)
        (self.at / "bin").mkdir()
        (self.at / "short").write_text("")
        (self.at / "bin/play").write_text(PLAY)
        (self.at / "bin/play").chmod(0o755)
        for name in PLAYED:
            (self.at / "bin" / name).symlink_to("play")
        self.former = pair(self.at / "former")
        shutil.copy(f"{self.former}.pub", self.kuksa / "jwt.key.pub")
        if former_key:
            shutil.copy(self.former, self.kuksa / "jwt.key")
        (self.kuksa / "CA.pem").write_text("the image's CA\n")
        (self.kuksa / "CA.pem").chmod(0o644)
        (self.kuksa / "jwt.key.pub").chmod(0o644)
        for name, scopes in CLAIMS.items():
            self.token(name, scopes)
        (self.tokens / "cabin.token").chmod(0o640)

    def token(self, name, scopes, key=None, iat=OLD):
        claims = {"sub": name, "iss": "ivx-image test", "aud": ["kuksa.val"], "iat": iat, "exp": iat + 15 * 31556952, "scope": " ".join(scopes)}
        body = b".".join(b64(json.dumps(x).encode()) for x in ({"alg": "RS256", "typ": "JWT"}, claims))
        signature = b64(sh("openssl", "dgst", "-sha256", "-sign", key or self.former, input=body))
        f = self.tokens / f"{name}.token"
        f.write_bytes(body + b"." + signature)
        f.chmod(0o600)

    def run(self, *args, cut=None, fail=None):
        env = dict(os.environ, IVX_VKEY_ROOT=str(self.root), PLAY_AT=str(self.at), PATH=f"{self.at}/bin:{os.environ['PATH']}")
        env.pop("CUT", None)
        env.pop("FAIL", None)
        if fail:
            env["FAIL"] = str(fail)
        if cut:
            env["CUT"] = str(cut)
        (self.at / "steps").unlink(missing_ok=True)
        r = subprocess.run(["sh", self.script, *args], env=env, capture_output=True, text=True, start_new_session=True, timeout=120)
        self.said = r.stdout + r.stderr
        return r.returncode

    def log(self):
        f = self.at / "log"
        return f.read_text().splitlines() if f.exists() else []

    def claims(self, name):
        return json.loads(unb64((self.tokens / f"{name}.token").read_bytes().split(b".")[1]))

    def verifies(self, name, public):
        body, signature = (self.tokens / f"{name}.token").read_bytes().rsplit(b".", 1)
        (self.at / "sig").write_bytes(unb64(signature))
        return subprocess.run(["openssl", "dgst", "-sha256", "-verify", public, "-signature", self.at / "sig"],
                              input=body, capture_output=True).returncode == 0

    def mode(self, path):
        return stat.S_IMODE(path.stat().st_mode)

    def contents(self):
        return {str(f.relative_to(self.root)): (f.read_bytes(), self.mode(f)) for f in self.root.rglob("*") if f.is_file() and f.parent != self.root / "run"}


def is_own(u, names=CLAIMS):
    """The unit has its own keys, and every token of `names` is signed with them and says what it said."""
    assert u.mode(u.own) == 0o700, "the folder is open"
    for name in ("jwt.key", "jwt.key.pub", "ca.pem", "server.pem", "server.key"):
        assert (u.own / name).stat().st_size, name
    for name, mode in (("jwt.key", 0o600), ("jwt.key.pub", 0o644), ("server.key", 0o600), ("ca.pem", 0o644)):
        assert u.mode(u.own / name) == mode, f"{name} has mode {u.mode(u.own / name):o}"
    for name in names:
        assert u.verifies(name, u.own / "jwt.key.pub"), name + " is not the unit's"
        assert not u.verifies(name, u.kuksa / "jwt.key.pub"), name
        c = u.claims(name)
        assert (c["sub"], c["aud"], c["scope"]) == (name, ["kuksa.val"], " ".join(CLAIMS[name])), c
        assert c["iat"] >= OLD and c["exp"] == c["iat"] + 15 * 31556952, c
        assert u.mode(u.tokens / f"{name}.token") == (0o640 if name == "cabin" else 0o600), name
        assert (u.own / "former" / f"{name}.token").exists(), name + ": the former one is not kept"
    assert (u.kuksa / "CA.pem").read_bytes() == (u.own / "ca.pem").read_bytes(), "the CA's file is not the unit's"


def is_former(u, before):
    assert not u.own.exists(), "the keys are left"
    now = u.contents()
    now.pop("etc/kuksa-val/CA.pem.under", None)
    assert now == before, sorted(k for k in set(now) | set(before) if now.get(k) != before.get(k))


# ---- the cases: each takes a new folder and the script ----

def first_start(at, script):
    u = Unit(at, script)
    (u.at / "short").unlink()
    former_pub = (u.kuksa / "jwt.key.pub").read_bytes()
    assert u.run() == 0, u.said
    is_own(u)
    assert b"(3072 bit" in sh("openssl", "rsa", "-in", u.own / "jwt.key", "-noout", "-text"), "the key is not RSA 3072"
    assert (u.kuksa / "jwt.key.pub").read_bytes() == former_pub, "the former public half was touched"
    assert "--no-block try-restart kuksa-databroker.service" in u.log(), u.log()
    assert "2 tokens signed anew" in u.said, u.said
    assert "eyJ" not in u.said and "PRIVATE" not in u.said, "something secret is said"
    # The certificate is the CA's, for the names the clients use, and stands whatever the clock says.
    for name in ("localhost",):
        sh("openssl", "verify", "-CAfile", u.own / "ca.pem", "-verify_hostname", name, u.own / "server.pem")
    sh("openssl", "verify", "-CAfile", u.own / "ca.pem", "-verify_ip", "127.0.0.1", u.own / "server.pem")
    for when in ("1000000", "4000000000"):
        sh("openssl", "verify", "-attime", when, "-CAfile", u.own / "ca.pem", u.own / "server.pem")
    assert not list(u.root.rglob("ca.key")), "the CA's private key is kept"


def broker_had_failed(at, script):
    """A Databroker that failed for want of its keys is started once they are there; one that did not is left alone."""
    u = Unit(at, script)
    assert u.run() == 0, u.said
    assert "--no-block restart kuksa-databroker.service" not in u.log(), u.log()
    (u.at / "broker-failed").write_text("")
    assert u.run() == 0, u.said
    assert "--no-block restart kuksa-databroker.service" in u.log(), u.log()


def second_start(at, script):
    u = Unit(at, script)
    assert u.run() == 0, u.said
    before, log = u.contents(), u.log()
    assert u.run() == 0, u.said
    assert u.contents() == before, "a second start changed something"
    assert u.log() == log, u.log()


def cut_at_each_step(at, script):
    n = 0
    while True:
        n += 1
        u = Unit(Path(at) / str(n), script)
        if u.run(cut=n) == 0:
            break
        assert u.run() == 0, f"after a cut at step {n}: {u.said}"
        is_own(u)
        assert n < 200
    assert n > 10, "the run was not cut"


def a_step_fails(at, script):
    """openssl fails once, at each of its calls in turn: no half a set of keys, no broken token, and a later start mends it."""
    n = 0
    while True:
        n += 1
        u = Unit(Path(at) / str(n), script)
        code = u.run(fail=n)
        if u.own.exists():
            for name in ("jwt.key", "jwt.key.pub", "ca.pem", "server.pem", "server.key"):
                assert (u.own / name).exists() and (u.own / name).stat().st_size, f"step {n}: half a set: no {name}"
        for name in CLAIMS:
            assert u.verifies(name, u.kuksa / "jwt.key.pub") or u.verifies(name, u.own / "jwt.key.pub"), f"step {n}: a broken token"
        failed_at = len((u.at / "steps").read_text().split())
        assert u.run() == 0, f"after a failure at step {n}: {u.said}"
        is_own(u)
        if failed_at < n:
            assert code == 0
            break
        assert n < 100
    assert n > 10


def stranger(at, script):
    u = Unit(at, script)
    other = pair(u.at / "other")
    u.token("intruder", ("actuate:Vehicle",), key=other)
    seen = (u.tokens / "intruder.token").read_bytes()
    assert u.run() == 0, u.said
    assert (u.tokens / "intruder.token").read_bytes() == seen, "a stranger's token was signed"
    assert "token intruder: neither key" in u.said and "1 not verified" in u.said, u.said
    assert not (u.own / "former/intruder.token").exists()
    is_own(u)


def wrong_clock(at, script):
    u = Unit(at, script)
    ahead = 4_000_000_000
    u.token("news", CLAIMS["news"], iat=ahead)       # the unit's clock is behind what it has
    assert u.run() == 0, u.said
    for name in CLAIMS:
        assert u.claims(name)["iat"] == ahead, "iat went back"


def removed(at, script):
    u = Unit(at, script)
    before = u.contents()
    assert u.run() == 0, u.said
    assert u.run("--remove") == 0, u.said
    is_former(u, before)
    assert u.run("--remove") == 0, u.said


def removed_after_changes(at, script):
    """A plugin that came since has no former token, one has other rights now, one is gone."""
    u = Unit(at, script)
    assert u.run() == 0, u.said
    u.token("later", ("read:Vehicle.Speed",), key=u.own / "jwt.key")
    u.token("news", ("read:Vehicle.Other",), key=u.own / "jwt.key")
    (u.tokens / "cabin.token").unlink()
    assert u.run("--remove") == 0, u.said
    assert u.verifies("later", u.kuksa / "jwt.key.pub") and u.verifies("news", u.kuksa / "jwt.key.pub"), u.said
    assert u.claims("news")["scope"] == "read:Vehicle.Other", "the rights of before came back"
    assert not (u.tokens / "cabin.token").exists(), "a token that was gone is there again"


def removed_without_former_key(at, script):
    u = Unit(at, script, former_key=False)
    before = u.contents()
    assert u.run() == 0, u.said
    is_own(u)
    assert u.run("--remove") == 0, u.said
    is_former(u, before)


def cut_removal(at, script):
    n = 0
    while True:
        n += 1
        u = Unit(Path(at) / str(n), script)
        before = u.contents()
        assert u.run() == 0, u.said
        if u.run("--remove", cut=n) == 0:
            break
        assert u.run("--remove") == 0, f"after a cut at step {n}: {u.said}"
        is_former(u, before)
        assert n < 100
    assert n > 5


def another_units(at, script):
    a, b = Unit(Path(at) / "a", script), Unit(Path(at) / "b", script)
    assert a.run() == 0 and b.run() == 0, a.said + b.said
    assert a.verifies("news", a.own / "jwt.key.pub")
    assert not a.verifies("news", b.own / "jwt.key.pub"), "the other unit's key verifies it"
    r = subprocess.run(["openssl", "verify", "-CAfile", b.own / "ca.pem", a.own / "server.pem"], capture_output=True)
    assert r.returncode != 0, "the other unit's CA holds"


def broker_arguments(at, script):
    told = ("--vss /v.json --tls-cert /etc/kuksa-val/Server.pem --tls-private-key /etc/kuksa-val/Server.key "
            "--jwt-public-key /etc/kuksa-val/jwt.key.pub --address 0.0.0.0").split()
    ask = lambda words: subprocess.run(["sh", script, "--broker", "printf", "%s\\n", *words], check=True, capture_output=True, text=True,
                                       env=dict(os.environ, CREDENTIALS_DIRECTORY="/c d")).stdout.splitlines()
    assert ask(told) == ["--vss", "/v.json", "--tls-cert", "/c d/server.pem", "--tls-private-key", "/c d/server.key",
                         "--jwt-public-key", "/c d/jwt.key.pub", "--address", "0.0.0.0"]
    assert ask(["--insecure"]) == ["--insecure"], "TLS was turned on where it is off"


def real_broker(at, script):
    """The Databroker itself, started as the drop-in has it: by the unit's CA it is reached, and it takes this unit's tokens alone."""
    broker, vss = os.environ["IVX_DATABROKER"], os.environ["IVX_VSS"]
    a, b = Unit(Path(at) / "a", script), Unit(Path(at) / "b", script)
    assert a.run() == 0 and b.run() == 0, a.said + b.said
    own = a.at / "credentials"
    own.mkdir()
    for name in ("server.pem", "server.key", "jwt.key.pub"):
        shutil.copy(a.own / name, own)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    child = subprocess.Popen(["sh", script, "--broker", broker, "--vss", vss, "--address", "127.0.0.1", "--port", str(port),
                              "--tls-cert", "x", "--tls-private-key", "x", "--jwt-public-key", "x"],
                             env=dict(os.environ, CREDENTIALS_DIRECTORY=str(own)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def ask(token, ca):
        r = subprocess.run(["curl", "-s", "--noproxy", "*", "--http2", "--cacert", ca, "-D", "-", "-o", os.devnull,
                            "-H", "content-type: application/grpc", "-H", "te: trailers", "-H", f"authorization: Bearer {token}",
                            "--data-binary", "@-", f"https://localhost:{port}/kuksa.val.v2.VAL/GetValue"],
                           input=bytes(5), capture_output=True)
        if r.returncode:
            return f"curl {r.returncode}"
        status = [x.split(b":")[1].strip() for x in r.stdout.splitlines() if x.lower().startswith(b"grpc-status:")]
        return status[0].decode() if status else "0"

    try:
        for _ in range(100):
            if ask("x", a.own / "ca.pem") != "curl 7":
                break
            time.sleep(0.1)
        mine = (a.tokens / "news.token").read_text()
        got = ask(mine, a.own / "ca.pem")
        assert got not in ("16", "curl 60") and not got.startswith("curl"), "this unit's token: " + got
        assert ask((b.tokens / "news.token").read_text(), a.own / "ca.pem") == "16", "another unit's token was taken"
        assert ask(mine, b.own / "ca.pem") == "curl 60", "another unit's CA holds"
    finally:
        child.kill()
        child.wait()


# (what is taken away, what stands there instead, the case that must then fail)
CONTROLS = [
    ('if [ ! -d "$OWN" ]; then', 'if true; then', second_start),
    ('    mv "$OWN.new" "$OWN"\n', '    mv "$OWN.new"/jwt.key* "$OWN"\n', first_start),
    ('if [ ! -d "$OWN" ]; then\n    keys\nfi\n', '[ -d "$OWN" ] || keys && :\n', a_step_fails),
    ('    [ -n "$signature" ] || return 1\n', "", a_step_fails),
    ('    [ -n "$header" ] && [ -n "$payload" ] || return 1\n', "", a_step_fails),
    # Made in place, not beside: a cut leaves half a set, and no later start mends it.
    ('    mkdir -m 0700 "$OWN.new"\n', '    mkdir -m 0700 "$OWN.new" "$OWN"; : > "$OWN/jwt.key"; echo x > "$OWN/jwt.key"\n', cut_at_each_step),
    ('elif [ -f "$FORMER_PUB" ] && verifies "$work/token" "$FORMER_PUB"; then', "elif true; then", stranger),
    ('[ -z "$iat" ] || [ "$iat" -le "$now" ] || now=$iat', ":", wrong_clock),
    ('        cp -p "$work/token" "$OWN/former/.new"', '        : > "$OWN/former/.new"', removed),
    ('    if ! cmp -s "$OWN/ca.pem" "$CA_AT"; then', "    if false; then", first_start),
    ('umount "$CA_AT" || return 1', ":", removed),
    ('    mv "$OWN" "$OWN.removed"\n', "", removed),
    ('[ -f "$former" ] && verifies "$former" "$FORMER_PUB" && [ "$(said "$former")" = "$current" ]', '[ -f "$former" ]', removed_after_changes),
    ('elif [ -s "$FORMER_KEY" ]; then', "elif false; then", removed_after_changes),
    ('date="-startdate 19700101000000Z -enddate 99991231235959Z"', 'date="-days 30"', first_start),
    ('if [ -n "$made" ]; then', "if false; then", first_start),
    ('! systemctl is-failed --quiet kuksa-databroker.service ||', "true ||", broker_had_failed),
    ('! systemctl is-failed --quiet kuksa-databroker.service ||', "", broker_had_failed),
    ('-extensions ext_server ', '', first_start),
    ('--jwt-public-key) next=jwt.key.pub ;;', "", broker_arguments),
]
CASES = [first_start, broker_had_failed, second_start, cut_at_each_step, a_step_fails, stranger, wrong_clock, removed, removed_after_changes, removed_without_former_key,
         cut_removal, another_units, broker_arguments]


class VehicleKey(unittest.TestCase):
    def folder(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return tmp.name

    def test_subject_matches_file(self):
        u = Unit(self.folder())
        shutil.copyfile(u.tokens / "cabin.token", u.tokens / "news.token")
        before = (u.tokens / "news.token").read_bytes()
        u.run()
        self.assertEqual((u.tokens / "news.token").read_bytes(), before)
        self.assertFalse((u.own / "former/news.token").exists())

    def test_private_paths(self):
        for kind in ("directory", "file", "link", "key folder"):
            with self.subTest(kind=kind):
                u = Unit(self.folder())
                f = u.tokens / "news.token"
                if kind == "directory":
                    u.tokens.chmod(0o775)
                elif kind == "file":
                    f.chmod(0o660)
                elif kind == "link":
                    f.rename(u.at / "outside")
                    f.symlink_to(u.at / "outside")
                else:
                    u.own.symlink_to(u.at / "absent")
                before = f.read_bytes()
                self.assertNotEqual(u.run(), 0)
                self.assertEqual(f.read_bytes(), before)

    def test_changed_during_signing(self):
        u = Unit(self.folder())
        u.token("news", ("read:Vehicle.Other",))
        f = u.tokens / "news.token"
        saved = f.rename(u.at / "replacement").read_bytes()
        u.token("news", CLAIMS["news"])
        (u.at / "bin/play").write_text(PLAY.replace("openssl) ", """openssl)
if [ "$3" = -sign ] && [ -f "$PLAY_AT/replacement" ]; then
    /bin/mv "$PLAY_AT/replacement" "$IVX_VKEY_ROOT/etc/ivx/vehicle/news.token"
fi
"""))
        (u.tokens / "cabin.token").unlink()
        self.assertNotEqual(u.run(), 0)
        self.assertEqual(f.read_bytes(), saved)
        self.assertEqual(u.run(), 0)
        self.assertEqual(u.claims("news")["scope"], "read:Vehicle.Other")

    def test_key_repair(self):
        u = Unit(self.folder())
        self.assertEqual(u.run(), 0)
        u.token("later", ("read:Vehicle.Speed",), key=u.own / "jwt.key")
        for key in ("server.pem", "ca.pem", "server.key", "jwt.key.pub", "jwt.key"):
            with self.subTest(key=key):
                f = u.own / key
                original = f.read_bytes()
                f.write_bytes(b"damaged")
                try:
                    self.assertEqual(u.run(), 0, u.said)
                    self.assertTrue(f.read_bytes() == original)
                    self.assertTrue(u.verifies("later", u.own / "jwt.key.pub"))
                finally:
                    f.write_bytes(original)
        (u.own / "jwt.key").unlink()
        self.assertEqual(u.run(), 0)
        is_own(u)
        self.assertTrue(u.verifies("later", u.own / "jwt.key.pub"))

    def test_mount_retry(self):
        u = Unit(self.folder())
        play = u.at / "bin/play"
        play.write_text(PLAY.replace("mount) [", "mount) exit 1 ;; unused) ["))
        self.assertNotEqual(u.run(), 0)
        self.assertFalse(u.log())
        play.write_text(PLAY)
        self.assertEqual(u.run(), 0)
        is_own(u)
        self.assertIn("--no-block try-restart kuksa-databroker.service", u.log())

    def test_late_keys_start_the_tree_anew_once(self):
        u = Unit(self.folder())
        play = u.at / "bin/play"
        anew = "--no-block try-restart theia-supervisor.service"
        self.assertEqual(u.run(), 0)
        self.assertNotIn(anew, u.log())  # nothing came late: what started after it has the new tokens
        u = Unit(self.folder())
        play = u.at / "bin/play"
        play.write_text(PLAY.replace("mount) [", "mount) exit 1 ;; unused) ["))
        self.assertNotEqual(u.run(), 0)
        play.write_text(PLAY)
        self.assertEqual(u.run(), 0)
        self.assertEqual(u.log().count(anew), 1)
        self.assertEqual(u.run(), 0)
        self.assertEqual(u.log().count(anew), 1)

    def test_unverified_clock(self):
        u = Unit(self.folder())
        u.token("other", ("read:Vehicle.Speed",), key=pair(u.at / "other"), iat=5_000_000_000)
        self.assertEqual(u.run(), 0)
        self.assertLess(u.claims("news")["iat"], 5_000_000_000)

    def test_parallel_start(self):
        import concurrent.futures
        u = Unit(self.folder())
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(lambda _: u.run(), range(2))), [0, 0])
        is_own(u)
        self.assertEqual(sum("try-restart" in line for line in u.log()), 1)

    def test_removal_preserves_current_rights(self):
        for kind in ("narrower", "later", "wrong key"):
            with self.subTest(kind=kind):
                u = Unit(self.folder(), former_key=False)
                self.assertEqual(u.run(), 0)
                name = "later" if kind == "later" else "cabin"
                u.token(name, ("read:Vehicle.Speed",), key=u.own / "jwt.key")
                if kind == "wrong key":
                    shutil.copy(pair(u.at / "other"), u.kuksa / "jwt.key")
                self.assertNotEqual(u.run("--remove"), 0)
                self.assertTrue(u.verifies(name, u.own / "jwt.key.pub"))
                self.assertEqual(u.claims(name)["scope"], "read:Vehicle.Speed")
                shutil.copy(u.former, u.kuksa / "jwt.key")
                self.assertEqual(u.run("--remove"), 0)
                self.assertTrue(u.verifies(name, u.kuksa / "jwt.key.pub"))
                self.assertEqual(u.claims(name)["scope"], "read:Vehicle.Speed")

    def test_removal_with_damage(self):
        for kind in ("backup", "public", "partial"):
            with self.subTest(kind=kind):
                u = Unit(self.folder())
                before = u.contents()
                if kind == "partial":
                    staging = u.own.with_suffix(".new")
                    staging.mkdir()
                    (staging / "jwt.key").write_text("unfinished")
                else:
                    self.assertEqual(u.run(), 0)
                    if kind == "backup":
                        f = u.own / "former/news.token"
                        f.write_bytes(f.read_bytes().rsplit(b".", 1)[0] + b".broken")
                    else:
                        (u.own / "jwt.key.pub").unlink()
                self.assertEqual(u.run("--remove"), 0, u.said)
                if kind == "backup":
                    self.assertTrue(u.verifies("news", u.kuksa / "jwt.key.pub"))
                else:
                    is_former(u, before)

    def test_disk_full_during_removal(self):
        u = Unit(self.folder())
        self.assertEqual(u.run(), 0)
        u.token("later", ("read:Vehicle.Speed",), key=u.own / "jwt.key")
        play = u.at / "bin/play"
        play.write_text(PLAY.replace("case $me in", """case "$me:$1" in
sync:*/.key-new) exit 1 ;;
esac
case $me in"""))
        self.assertNotEqual(u.run("--remove"), 0)
        self.assertTrue(u.verifies("later", u.own / "jwt.key.pub"))
        play.write_text(PLAY)
        self.assertEqual(u.run("--remove"), 0)
        self.assertTrue(u.verifies("later", u.kuksa / "jwt.key.pub"))

    def test_consumers_wait_for_success(self):
        recipe = next(FILES.parent.glob("*.bb")).read_text()
        service = (FILES / "ivx-vehicle-key.service").read_text()
        self.assertIn("RemainAfterExit=yes", service)
        self.assertIn("Restart=on-failure", service)
        for name in ("kuksa-databroker", "theia-supervisor", "ivx-flexgw-sim"):
            with self.subTest(name=name):
                line = next((line for line in recipe.splitlines() if f"/{name}.service.d/" in line), "")
                self.assertTrue(line, name)
                source = line.split("${S}/")[1].split()[0]
                self.assertIn("file://" + source, recipe)
                drop = (FILES / source).read_text()
                self.assertIn("Wants=ivx-vehicle-key.service", drop)
                self.assertIn("After=ivx-vehicle-key.service", drop)
                # the tree carries the screen: it starts without the keys too
                (self.assertNotIn if name == "theia-supervisor" else self.assertIn)("ExecStartPre=", drop)

    def test_broker_equals_arguments(self):
        args = ["--tls-cert=old", "--tls-private-key=old", "--jwt-public-key=old", "--address=localhost"]
        result = sh("sh", SCRIPT, "--broker", "printf", "%s\\n", *args,
                    env=dict(os.environ, CREDENTIALS_DIRECTORY="/credentials")).decode()
        self.assertEqual(result.splitlines(), ["--tls-cert=/credentials/server.pem",
                         "--tls-private-key=/credentials/server.key", "--jwt-public-key=/credentials/jwt.key.pub",
                         "--address=localhost"])

    def test_signing_diagnostics(self):
        u = Unit(self.folder())
        play = u.at / "bin/play"
        play.write_text(PLAY.replace("openssl) ", """openssl)
if [ "$3" = -sign ]; then
    echo private-diagnostic >&2
    exit 1
fi
"""))
        self.assertNotEqual(u.run(), 0)
        self.assertNotIn("private-diagnostic", u.said)
        self.assertIn("could not be signed", u.said)
        for name in CLAIMS:
            self.assertTrue(u.verifies(name, u.kuksa / "jwt.key.pub"))

    def test_verifier_error(self):
        for removal in (False, True):
            with self.subTest(removal=removal):
                u = Unit(self.folder())
                if removal:
                    self.assertEqual(u.run(), 0)
                play = u.at / "bin/play"
                play.write_text(PLAY.replace("openssl) ", """openssl)
if [ "$3" = -verify ]; then exit 1; fi
"""))
                args = ["--remove"] if removal else []
                self.assertNotEqual(u.run(*args), 0)
                self.assertTrue(u.own.exists())
                play.write_text(PLAY)
                self.assertEqual(u.run(*args), 0)
                for name in CLAIMS:
                    self.assertTrue(u.verifies(name, (u.kuksa if removal else u.own) / "jwt.key.pub"))

    def test_claim_reader_failure(self):
        u = Unit(self.folder())
        self.assertEqual(u.run(), 0)
        tool = u.at / "bin/jq"
        tool.write_text("#!/bin/sh\nexit 2\n")
        tool.chmod(0o755)
        self.assertNotEqual(u.run("--remove"), 0)
        self.assertTrue(u.own.exists())
        tool.unlink()
        self.assertEqual(u.run("--remove"), 0)

    def test_unmount_failure(self):
        u = Unit(self.folder())
        self.assertEqual(u.run(), 0)
        u.token("later", ("read:Vehicle.Speed",), key=u.own / "jwt.key")
        before = u.contents()
        play = u.at / "bin/play"
        play.write_text(PLAY.replace("umount) ", "umount) exit 1 ;; unused) "))
        self.assertNotEqual(u.run("--remove"), 0)
        self.assertTrue(u.contents() == before, "failed removal changed active tokens")
        play.write_text(PLAY)
        self.assertEqual(u.run("--remove"), 0)
        self.assertTrue(u.verifies("later", u.kuksa / "jwt.key.pub"))

    def test_remove_after_ca_damage(self):
        u = Unit(self.folder())
        before = u.contents()
        self.assertEqual(u.run(), 0)
        # Model the shared inode of a live bind through a repair by rename.
        target = u.kuksa / "CA.pem"
        target.unlink()
        target.hardlink_to(u.own / "ca.pem")
        target.write_text("damaged")
        self.assertEqual(u.run("--remove"), 0)
        is_former(u, before)

    def beside(self, jobs):
        """Each job in a folder of its own, several at once: they wait for openssl and the disk."""
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(min(8, 2 * (os.cpu_count() or 1))) as pool:
            running = [(name, pool.submit(job)) for name, job in jobs]
        for name, job in running:
            with self.subTest(name):
                job.result()

    def test_cases(self):
        self.beside([(case.__name__, lambda case=case, at=self.folder(): case(at, SCRIPT)) for case in CASES])

    def test_controls_go_red(self):
        text = SCRIPT.read_text()

        def red(old, new, case, at, broken):
            self.assertEqual(text.count(old), 1, "the rule is not in the script as the control has it")
            (Path(broken) / "vehicle-key").write_text(text.replace(old, new))
            with self.assertRaises((AssertionError, subprocess.CalledProcessError, FileNotFoundError, ValueError)):
                case(at, Path(broken) / "vehicle-key")

        self.beside([(old.strip(), lambda c=(old, new, case, self.folder(), self.folder()): red(*c)) for old, new, case in CONTROLS])

    @unittest.skipUnless(os.environ.get("IVX_DATABROKER"), "IVX_DATABROKER is not set")
    def test_the_databroker_itself(self):
        real_broker(self.folder(), SCRIPT)


if __name__ == "__main__":
    unittest.main()
