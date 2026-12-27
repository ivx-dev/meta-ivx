#!/usr/bin/env python3
"""The way of a call through the echo canceller, on an image's own PipeWire and WirePlumber, without a car, a phone or a sound device:

    python3 tests/ivx-call/graph.py ROOT [CASE...]

ROOT: a folder with the image's packages unpacked (pipewire*, wireplumber*, what they need, bash, coreutils), AGL's settings among them; IVX's are
taken from this layer. A tone stands in for the microphone, a null sink for the speakers, pw-play and pw-record for a phone's two streams and for
a program's. ivx-audiod is not here: a call's microphone is born muted, and the test unmutes it as the service does. By hand: CI has no image. The sandbox has no network, no device and nobody else's sound. Where ROOT has no WebRTC canceller the
way is tried with the one that cancels nothing: what it cancels, a car tells. After the cases each control takes one line of the settings
back, and its case must fail."""
import array
import json
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time

LAYER = pathlib.Path(__file__).resolve().parents[2]
OURS = LAYER / "recipes-multimedia/wireplumber/wireplumber-config-ivx-aud"
WEBRTC = "usr/lib/spa-0.2/aec/libspa-aec-webrtc.so"
# What the Bluetooth instance's rules make of a node, by the session manager's own reading of them.
RULES = """for _, n in ipairs ({ { "bluez_input.x", "headset-audio-gateway" }, { "bluez_output.x", "headset-audio-gateway" }, { "bluez_input.x", "a2dp-source" } }) do
  local p = JsonUtils.match_rules_update_properties (Conf.get_section_as_json ("monitor.bluez.rules", Json.Array {}),
      { ["node.name"] = n [1], ["api.bluez5.profile"] = n [2] })
  print ("rule", n [1], n [2], p ["target.object"])
end
print ("roles", Conf.get_section_as_properties ("monitor.bluez.properties") ["bluez5.roles"], Conf.get_section_as_properties ("monitor.bluez.properties") ["bluez5.hfphsp-backend"])
"""
# The speakers drive the graph (priority.driver): the tone does not set its next time when a cycle was not finished, and all would stand still.
MIC = """  { factory = adapter args = { factory.name = audiotestsrc node.name = rig-mic media.class = Audio/Source audio.position = [ MONO ]
      priority.session = 2000 priority.driver = 2000 } }
"""
RIG = """context.properties = { support.dbus = false }
context.spa-libs = { audiotestsrc = audiotestsrc/libspa-audiotestsrc }
context.objects = [
%s  { factory = adapter args = { factory.name = support.null-audio-sink node.name = rig-speakers media.class = Audio/Sink audio.position = [ FL FR ]
      priority.session = 1000 priority.driver = 3000 } }
]
"""
CALL = {"ivx.call.capture", "ivx.call.source", "ivx.call.sink", "ivx.call.playback"}
DEBUG = "2"     # the session manager's words into the log
MANAGER, APPLICATION = "pipewire-0-manager", "pipewire-0"


def wait(what, name, seconds=8):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return
        time.sleep(0.05)
    raise AssertionError("not in time: " + name)


class Car:
    def __init__(self, root, call, mic=True):
        self.root, self.run, self.live = root, pathlib.Path(tempfile.mkdtemp(prefix="ivx-call.")), []
        for d in ("wp", "scripts", "pw", "sock"):
            (self.run / d).mkdir()
        for f in (root / "etc/wireplumber/wireplumber.conf.d").iterdir():
            if "-ivx-" not in f.name:
                shutil.copy(f, self.run / "wp")
        for f in ("60-ivx-aud.conf", "61-ivx-access.conf"):
            shutil.copy(OURS / f, self.run / "wp")
        (self.run / "wp/62-ivx-call.conf").write_text(call)
        for f in OURS.glob("*.lua"):
            shutil.copy(f, self.run / "scripts")
        for f in ("60-ivx-access.conf", "60-ivx-clock.conf"):
            shutil.copy(OURS / f, self.run / "pw")
        (self.run / "pw/80-rig.conf").write_text(RIG % (MIC if mic else ""))

    def start(self, *command, socket=MANAGER, out=None, **more):
        bind = lambda a, b, how="--ro-bind": [how, str(a), b]  # noqa: E731
        box = ["bwrap", *bind(self.root, "/"), "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/run", *bind(self.run / "sock", "/run/rig", "--bind"),
               *bind(self.run / "wp", "/etc/wireplumber/wireplumber.conf.d"), "--tmpfs", "/etc/pipewire", *bind(self.run / "pw", "/etc/pipewire/pipewire.conf.d"),
               *bind(self.run / "scripts", "/usr/share/wireplumber/scripts/ivx"),
               "--unshare-net", "--die-with-parent", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/tmp",
               "--setenv", "PIPEWIRE_RUNTIME_DIR", "/run/rig", "--setenv", "XDG_RUNTIME_DIR", "/run/rig", "--setenv", "PIPEWIRE_REMOTE", socket, "--setenv", "WIREPLUMBER_DEBUG", DEBUG]
        log = open(self.run / "log", "ab")
        p = subprocess.Popen([*box, *command], stdout=more.pop("stdout", None) or (open(self.run / out, "ab") if out else log), stderr=log, **more)
        self.live.append(p)
        return p

    def dump(self):
        out = self.start("pw-dump", stdout=subprocess.PIPE).communicate(timeout=10)[0]
        return json.loads(out or b"[]")

    def look(self):
        """What the graph is now: {node: its state}, the links as (from, to), and the default devices."""
        all = self.dump()
        nodes = {o["id"]: o["info"] for o in all if o["type"].endswith(":Node") and o.get("info")}
        name = lambda i: nodes.get(i, {}).get("props", {}).get("node.name")  # noqa: E731
        links = {(name(o["info"]["output-node-id"]), name(o["info"]["input-node-id"])) for o in all if o["type"].endswith(":Link") and o.get("info")}
        default = {m["key"]: m["value"].get("name") for o in all if o["type"].endswith(":Metadata") and o.get("props", {}).get("metadata.name") == "default"
                   for m in o.get("metadata", []) if isinstance(m["value"], dict)}
        return {name(i): n["state"] for i, n in nodes.items()}, links, default

    def linked(self, *pairs, seconds=8):
        try:
            wait(lambda: set(pairs) <= self.look()[1], "", seconds)
        except AssertionError:
            raise AssertionError(f"not linked: {sorted(set(pairs) - self.look()[1])}; there is {sorted(self.look()[1], key=str)}") from None

    def up(self, *there):
        self.start("pipewire")
        wait(lambda: "rig-speakers" in self.look()[0], "the graph")
        self.start("wireplumber", "-p", "policy")
        wait(lambda: {"loopback.sink.role.multimedia", *there} <= {str(n).replace("input.", "") for n in self.look()[0]}, "the session manager's nodes")
        wait(lambda: self.look()[2].get("default.audio.sink"), "the default sink")
        return self

    def stream(self, what, name, role, target=None, latency=None):
        props = f'{{ node.name = "{name}"' + (f' target.object = "{target}"' if target else "") + " }"
        args = [what, "--raw", "--rate=16000", "--channels=1", "--format=s16", f"--media-role={role}", *([f"--latency={latency}"] if latency else []), "-P", props]
        if what == "pw-play":
            return self.start(*args, "/dev/zero", socket=APPLICATION)
        return self.start(*args, "-", socket=APPLICATION, out=name)

    def marked(self):
        """{serial: node's id} of what the session manager's hook has muted and marked."""
        return {str(m["value"]): m["subject"] for o in self.dump() if o["type"].endswith(":Metadata") and o.get("props", {}).get("metadata.name") == "ivx-aud"
                for m in o.get("metadata", []) if m["key"] == "muted"}

    def microphone(self, *names):
        """As ivx-audiod when the call has its turn: silent until then, and heard once every marked node of the call is unmuted."""
        wait(lambda: all((self.run / n).exists() and (self.run / n).stat().st_size > 32000 for n in names), "the call's streams run")
        assert not [n for n in names if self.heard(n)], f"heard before the call has its turn: { {n: self.heard(n) for n in names} }"
        marked = self.marked()
        for o in self.dump():
            p = o["info"].get("props", {}) if o["type"].endswith(":Node") else {}
            if p.get("node.name") in ("ivx.call.source", *names):
                assert str(p["object.serial"]) in marked, p["node.name"] + " has no mark"
                self.mute(o["id"], False)
        for n in names:
            wait(lambda: self.heard(n) > 8000, "the microphone at " + n)

    def mute(self, node, on):
        self.start("pw-cli", "set-param", str(node), "Props", "{ mute: %s }" % str(on).lower()).wait(10)

    def stop(self, *programs):
        for p in self.live:
            if p.args[-1] in programs or p.args[-3] in programs:
                p.send_signal(signal.SIGKILL)
                p.wait()

    def heard(self, name):
        data = (self.run / name).read_bytes()
        return sum(map(bool, array.array("h", data[: len(data) // 2 * 2])))

    def end(self):
        for p in reversed(self.live):
            if p.poll() is None:
                p.send_signal(signal.SIGKILL)
                p.wait()
        shutil.rmtree(self.run)


def closed(car, seconds=8):
    """The microphone and the canceller are not run."""
    names = CALL | {"rig-mic"}
    wait(lambda: not [n for n, s in car.look()[0].items() if n in names and s == "running"], "the microphone and the canceller closed; running: "
         + str([n for n, s in car.look()[0].items() if n in names and s == "running"]), seconds)
    time.sleep(1)
    assert not [n for n, s in car.look()[0].items() if n in names and s == "running"], "they run again"


OUT = "eq-sink"      # AGL's equalizer, which the car's sound goes through to the speakers
ROUND = [("ivx.call.playback", OUT), ("rig-mic", "ivx.call.capture")]


def idle(car):
    """No call: the canceller is there, neither it nor the microphone runs, and neither end of it is the car's default."""
    car.up(*CALL)
    closed(car)
    default = car.look()[2]
    assert (default.get("default.audio.sink"), default.get("default.audio.source")) == ("rig-speakers", "rig-mic"), default


def phone(car):
    """A phone's two streams, by name, whatever role PipeWire gives them; and all closed when the call ends."""
    car.up(*CALL)
    a = car.stream("pw-play", "bluez_input.phone", "Communication", "ivx.call.sink")
    b = car.stream("pw-record", "bluez_output.phone", "Communication", "ivx.call.source")
    car.linked(("bluez_input.phone", "ivx.call.sink"), ("ivx.call.source", "bluez_output.phone"), *ROUND)
    car.microphone("bluez_output.phone")
    direct = {("bluez_input.phone", OUT), ("rig-mic", "bluez_output.phone")} & car.look()[1]
    assert not direct, f"past the canceller: {direct}"
    for p in (a, b):
        p.send_signal(signal.SIGKILL)
        p.wait()
    closed(car, 12)


def program(car):
    """A program's streams with the role Call (Android Auto's bridge)."""
    car.up(*CALL)
    car.stream("pw-play", "aa-far", "Call")
    car.stream("pw-record", "aa-near", "Call")
    car.linked(("aa-far", "ivx.call.sink"), ("ivx.call.source", "aa-near"), *ROUND)
    car.microphone("aa-near")


def nina(car):
    """Nina records with the role Communication: from the microphone itself, and the canceller stays shut. Music goes its old way."""
    car.up(*CALL)
    car.stream("pw-record", "nina", "Communication")
    car.stream("pw-play", "music", "Music")
    car.linked(("rig-mic", "nina"))
    wait(lambda: car.heard("nina") > 8000, "the microphone at Nina")
    states, links, _ = car.look()
    assert not [p for p in links if p[1] == "nina" and p[0] != "rig-mic"], links
    assert not [p for p in links if p[0] == "music" and p[1] in CALL], links
    assert not [n for n in CALL if states.get(n) == "running"], states


def step(car):
    """Who asks for a small step does not get the graph under 1024 frames: Nina's 20 ms, and a call's canceller."""
    def steps():
        said = car.start("pw-top", "-b", "-n", "3", stdout=subprocess.PIPE).communicate(timeout=15)[0].decode()
        return {x[2] for x in map(str.split, said.splitlines()) if x and x[-1] == "rig-speakers" and x[0] == "R" and x[2] != "0"}

    car.up(*CALL)
    car.stream("pw-record", "nina", "Communication", latency="320")
    wait(lambda: car.heard("nina") > 8000, "the microphone at Nina")
    assert steps() == {"1024"}, f"with Nina's microphone: {steps()}"
    car.stream("pw-play", "aa-far", "Call")
    car.linked(("aa-far", "ivx.call.sink"), *ROUND)
    assert steps() == {"1024"}, f"with a call: {steps()}"


def nobody(car):
    """No microphone in the car: who records is told so, or waits, and is not given the canceller's empty end."""
    car.up(*CALL)
    nina = car.stream("pw-record", "nina", "Communication")
    seen, end = False, time.monotonic() + 3
    while time.monotonic() < end:
        states, links, default = car.look()
        seen |= "nina" in states
        assert not [p for p in links if p[1] == "nina"], [p for p in links if p[1] == "nina"]
        assert not str(default.get("default.audio.source")).startswith("ivx.call"), default
    assert seen or nina.poll() is not None and "no target node available" in (car.run / "log").read_text(), "the recorder was never there"


def manager(car):
    """The session manager starts anew during a call, with no ivx-audiod: nothing goes to the phone from then on."""
    car.up(*CALL)
    car.stream("pw-record", "bluez_output.phone", "Communication", "ivx.call.source")
    car.microphone("bluez_output.phone")
    # The recorder writes in blocks: what it still holds must be silence, so that all that is heard later came later.
    mic = next(o["id"] for o in car.dump() if o["type"].endswith(":Node") and o["info"]["props"].get("node.name") == "rig-mic")
    car.mute(mic, True)
    time.sleep(1)
    car.stop("wireplumber")
    car.mute(mic, False)
    size = (car.run / "bluez_output.phone").stat().st_size // 2 * 2
    time.sleep(0.5)
    car.start("wireplumber", "-p", "policy")
    car.linked(("ivx.call.source", "bluez_output.phone"))
    there = {n: str(o["info"]["props"]["object.serial"]) for o in car.dump() if o["type"].endswith(":Node")
             for n in [o["info"]["props"].get("node.name")] if n in ("ivx.call.source", "bluez_output.phone")}
    wait(lambda: set(there.values()) <= set(car.marked()), f"both marked again, the stream that was there too: {there}, {car.marked()}")
    time.sleep(3)
    data = array.array("h", (car.run / "bluez_output.phone").read_bytes()[size:][:96000])
    assert len(data) > 16000 and not sum(map(bool, data)), f"{sum(map(bool, data)) / 16:.0f} ms heard of {len(data) / 16:.0f}"


def music(car):
    """What plays when the session manager starts anew plays on, as ivx-audiod has it; what comes then is muted and marked."""
    car.up(*CALL)

    def now(name):
        marked = car.marked()
        return [(o["id"], [p["mute"] for p in o["info"]["params"]["Props"] if "mute" in p], str(o["info"]["props"]["object.serial"]) in marked)
                for o in car.dump() if o["type"].endswith(":Node") and o["info"]["props"].get("node.name") == name]

    def born(name):
        car.stream("pw-play", name, "Music")
        wait(lambda: now(name) and now(name)[0][1:] == ([True], True), name + " muted and marked")
        return now(name)[0][0]

    car.mute(born("music"), False)
    car.stop("wireplumber")
    car.start("wireplumber", "-p", "policy")
    wait(lambda: CALL <= set(car.look()[0]), "the session manager again")
    time.sleep(1.5)
    assert now("music")[0][1] == [False], "what played is muted"
    born("more")


def daemon(car):
    """PipeWire starts anew, and all with it: the phone's new stream is silent from its first sample."""
    car.up(*CALL)
    car.stop("pipewire", "wireplumber")
    for f in (car.run / "sock").iterdir():
        f.unlink()
    car.start("pipewire")
    wait(lambda: "rig-speakers" in car.look()[0], "the graph again")
    car.start("wireplumber", "-p", "policy")
    car.stream("pw-record", "bluez_output.phone", "Communication", "ivx.call.source")
    car.linked(("ivx.call.source", "bluez_output.phone"))
    car.microphone("bluez_output.phone")


def rules(car):
    """The Bluetooth rules send a phone's two nodes to the canceller, its music nowhere of ours; the link is hands-free alone, by oFono."""
    (car.run / "scripts/rig-rules.lua").write_text(RULES)
    (car.run / "wp/90-rig.conf").write_text("wireplumber.profiles = { policy = { rig.rules = required } }\n"
                                            "wireplumber.components = [ { name = ivx/rig-rules.lua, type = script/lua, provides = rig.rules } ]\n")
    car.up(*CALL)
    said = {tuple(x.split()) for x in (car.run / "log").read_text().splitlines() if x.startswith(("rule", "roles"))}
    want = {("rule", "bluez_input.x", "headset-audio-gateway", "ivx.call.sink"), ("rule", "bluez_output.x", "headset-audio-gateway", "ivx.call.source"),
            ("rule", "bluez_input.x", "a2dp-source", "nil")}
    assert want <= said and any(x[0] == "roles" and "".join(x[1:-1]) in ("[hfp_hf]", '["hfp_hf"]') and x[-1] == "ofono" for x in said), said


def without(car):
    """A base whose PipeWire has no such canceller: the car has its sound, and a call goes straight."""
    car.up()
    assert not CALL & set(car.look()[0]), "the canceller is there"
    car.stream("pw-play", "aa-far", "Call")
    car.stream("pw-record", "bluez_output.phone", "Communication", "ivx.call.source")
    car.stream("pw-record", "aa-near", "Call")
    car.linked(("aa-far", OUT), ("rig-mic", "bluez_output.phone"), ("rig-mic", "aa-near"))
    car.microphone("bluez_output.phone", "aa-near")


CASES = {"idle": idle, "phone": phone, "program": program, "nina": nina, "step": step, "nobody": nobody, "manager": manager, "music": music, "daemon": daemon, "rules": rules, "without": without}
CONTROLS = [("nina", "Communication led to the canceller as well", '[ "Call" ]', '[ "Call", "Communication" ]'),
            ("program", "the role Call named nowhere", '[ "Call" ]', "[ ]"),
            ("program", "the sink not marked as a role's", "policy.role-based.target = true", "policy.role-based.target = false"),
            ("phone", "the canceller's streams not passive", "node.passive = true", "node.passive = false"),
            ("without", "the car's sound asks for the canceller", "wants = [ ivx.call.echo-cancel ]", "requires = [ ivx.call.echo-cancel ]"),
            ("nobody", "the canceller's source a last resort", "requires = [ ivx.call.source ], ", ""),
            ("rules", "the phone's voice not sent to the canceller", 'target.object = "ivx.call.sink"', 'target.object = "x"')]

# The hook that mutes a call's microphone at its birth, one of its three kinds left out
HOOKS = [("daemon", "the events before the hook", "before"), ("step", "no smallest step said", "clock"),
         ("manager", "the canceller's source born open", '"ivx.call.source"'), ("daemon", "the same, all anew", '"ivx.call.source"'),
         ("without", "a phone's stream born open", '"bluez_output.*"'), ("without", "a program's recording stream born open", '"Call"')]


def main(argv):
    root, asked = pathlib.Path(argv[1]).resolve(), argv[2:] or list(CASES)
    text = (OURS / "62-ivx-call.conf").read_text()
    real = (root / WEBRTC).exists()
    way = text if real else text.replace("libspa-aec-webrtc", "libspa-aec-null")
    print("the canceller:", "WebRTC's" if real else "none here, one that cancels nothing in its place")
    bad, passed = 0, set()

    def run(case, call, hook=None):
        call = call.replace("libspa-aec-webrtc", "libspa-aec-not-there").replace("libspa-aec-null", "libspa-aec-not-there") if case == "without" else call
        car = Car(root, call, mic=case != "nobody")
        if hook == "before":
            conf = car.run / "wp/60-ivx-aud.conf"
            assert "    before = [ support.standard-event-source ]" in conf.read_text()
            conf.write_text(conf.read_text().replace("    before = [ support.standard-event-source ]", ""))
        elif hook == "clock":
            (car.run / "pw/60-ivx-clock.conf").unlink()
        elif hook:
            lua = car.run / "scripts/mute-new-streams.lua"
            assert hook in lua.read_text(), hook
            lua.write_text(lua.read_text().replace(hook, '"nobody"'))
        try:
            CASES[case](car)
        except AssertionError as e:
            return str(e) or "failed"
        finally:
            car.end()

    for case in asked:
        why = run(case, way)
        bad += bool(why)
        passed |= set() if why else {case}
        print("FAIL" if why else "PASS", case, why or "- " + " ".join(CASES[case].__doc__.split()), flush=True)
    for case, what, a, b in CONTROLS:
        if case in passed:                 # of a case that does not pass its control says nothing
            assert a in way, what
            why = run(case, way.replace(a, b))
            bad += not why
            print("CONTROL", "holds" if why else "DOES NOT FAIL", f"{case}: {what}: {(why or '')[:170]}", flush=True)
    for case, what, a in HOOKS:
        if case in passed:
            why = run(case, way, a)
            bad += not why
            print("CONTROL", "holds" if why else "DOES NOT FAIL", f"{case}: {what}: {(why or '')[:170]}", flush=True)
    print("ALL GOOD" if not bad else f"{bad} WRONG")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
