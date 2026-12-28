#!/usr/bin/env python3
"""What the emulator's microphone gives Nina while the car makes a sound (ivx, config/platforms/x86-qemu-IVX/audio.conf), on an image's own PipeWire:

    python3 tests/ivx-target/echo.py ROOT AUDIO_CONF

ROOT: as for tests/ivx-call/graph.py, whose rig this uses; by hand, for CI has no image. The speakers are a null sink; what they play comes back into
the microphone 80 ms later and 6 dB softer, as in a room. A made-up voice speaks from the speakers, then from the room, then both at once."""
import array
import math
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "ivx-call"))
import graph  # noqa: E402

RATE = 16000
IN, OUT = "alsa_input.pci-0000_00_03.0.analog-stereo", "alsa_output.pci-0000_00_03.0.analog-stereo"
RIG = """context.properties = { support.dbus = false }
context.objects = [
  { factory = adapter args = { factory.name = support.null-audio-sink node.name = "%s" node.description = rig-speakers media.class = Audio/Sink audio.position = [ FL FR ]
      priority.session = 1000 priority.driver = 3000 } }
%s]
context.modules = [
  { name = libpipewire-module-loopback args = { target.delay.sec = 0.08 audio.position = [ MONO ]
      capture.props = { node.name = rig-air.in node.autoconnect = false } playback.props = { node.name = rig-air.out node.autoconnect = false } } }
]
"""
MIC = """  { factory = adapter args = { factory.name = support.null-audio-sink node.name = "%s" media.class = Audio/Source/Virtual audio.position = [ MONO ]
      priority.session = 2000 priority.driver = 50 } }
""" % IN


def voice(seconds, pitch, seed):
    """syllables of a buzzing voice whose vowels change, with pauses: enough of speech for the canceller and its noise suppressor"""
    r, out, phase = random.Random(seed), array.array("h"), 0.0
    while len(out) < seconds * RATE:
        n, f1, f2, up = int(r.uniform(.12, .3) * RATE), r.uniform(300, 800), r.uniform(900, 2400), r.uniform(.9, 1.15)
        gains = [(k, 1 / (1 + ((k * pitch - f1) / 120) ** 2) + .6 / (1 + ((k * pitch - f2) / 180) ** 2)) for k in range(1, 24)]
        for i in range(n):
            phase += 2 * math.pi * pitch * up / RATE
            out.append(int(5200 * math.sin(math.pi * i / n) * sum(g * math.sin(k * phase) for k, g in gains) / 1.6))
        out.extend([0] * int(r.uniform(.03, .15) * RATE))
    return out


def loud(car, name, since):
    """dB of full scale of what `name` recorded from the byte `since` on"""
    s = array.array("h", (car.run / name).read_bytes()[since // 2 * 2:][: 5 * RATE * 2 // 2 * 2])
    return 10 * math.log10(max(sum(x * x for x in s) / max(len(s), 1), 1) / 32768 ** 2)


def main(root, conf, mic=True, module=True):
    car = graph.Car(root, (graph.OURS / "62-ivx-call.conf").read_text())
    text = conf.read_text()
    (car.run / "wp/70-ivx-target-audio.conf").write_text(text if module else text.replace("monitor.mode = true", "monitor.mode = true enabled = false").replace("libpipewire-module-echo-cancel", "libpipewire-module-not-there"))
    (car.run / "pw/80-rig.conf").write_text(RIG % (OUT, MIC if mic else ""))
    for name, pitch, seed in (("car", 190, 1), ("person", 120, 2)):
        (car.run / "sock" / name).write_bytes(voice(16, pitch, seed).tobytes())
    try:
        car.start("pipewire")
        graph.wait(lambda: OUT in car.look()[0], "the graph")
        car.start("wireplumber", "-p", "policy")
        graph.wait(lambda: "input.loopback.sink.role.multimedia" in car.look()[0] and car.look()[2].get("default.audio.sink"), "the session manager")
        time.sleep(1)
        default = car.look()[2].get("default.audio.source")
        if not module:
            assert default == IN, f"without the module the microphone is {default}"
            return
        assert default == "ivx_mic", f"the default microphone is {default}"
        record = ["pw-record", "--raw", f"--rate={RATE}", "--channels=1", "--format=s16"]
        car.start(*record, "--media-role=Communication", "-P", "{ node.name = nina }", "-", socket=graph.APPLICATION, out="nina")       # as she records: no target
        if not mic:
            time.sleep(3)
            links = car.look()[1]
            assert not [a for a, b in links if b == "ivx_mic.capture"], f"without a microphone the canceller listens to {links}"
            return
        car.start(*record, "-P", '{ node.name = raw target.object = "%s" }' % IN, "-", out="raw")
        car.linked((IN, "ivx_mic.capture"), (OUT, "ivx_mic.speakers"), ("ivx_mic", "nina"), (IN, "raw"))
        for a, b in ((OUT + ":monitor_FL", "rig-air.in:input_MONO"), ("rig-air.out:output_MONO", IN + ":input_MONO")):
            assert car.start("pw-link", a, b).wait(10) == 0, (a, b)
        play = ["pw-play", "--raw", f"--rate={RATE}", "--channels=1", "--format=s16"]
        got = {}
        for what, says in (("the car alone", ("car",)), ("a person alone", ("person",)), ("both", ("car", "person"))):
            streams = []
            if "car" in says:
                streams.append(car.start(*play, "--volume=0.5", "--media-role=Multimedia", "-P", "{ node.name = music }", "/run/rig/car", socket=graph.APPLICATION))
            if "person" in says:
                streams.append(car.start(*play, "--volume=0.5", "-P", "{ node.name = person node.autoconnect = false }", "/run/rig/person"))
                graph.wait(lambda: "person" in car.look()[0], "the person")
                assert car.start("pw-link", "person:output_MONO", IN + ":input_MONO").wait(10) == 0
            time.sleep(.5)
            for o in car.dump():        # a new stream is born muted, and ivx-audiod is not here
                if o["type"].endswith(":Node") and o["info"].get("props", {}).get("node.name") in ("music", "person", "nina", "raw", "rig-air.out", "rig-air.in"):
                    car.mute(o["id"], False)
            time.sleep(7)       # it learns the room
            since = {n: (car.run / n).stat().st_size for n in ("nina", "raw")}
            time.sleep(5.3)
            got[what] = loud(car, "nina", since["nina"]), loud(car, "raw", since["raw"])
            print(f"{what}: in the room {got[what][1]:.0f} dB, to Nina {got[what][0]:.0f} dB", flush=True)
            for s in streams:
                s.kill(), s.wait()
            time.sleep(1)
        nina, raw = got["the car alone"]
        assert raw > -45, "no echo came into the microphone: this proves nothing"
        assert raw - nina > 10, "the car's own sound is still heard"      # 12 to 60 dB in one start and another: this voice is a hard one for it
        nina, raw = got["a person alone"]
        assert abs(raw - nina) < 8, "a person is not as loud as they are"
        assert got["both"][0] > nina - 9, "a person who speaks over the car is lost"
    finally:
        car.end()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    where, bad = [pathlib.Path(a).resolve() for a in sys.argv[1:]], 0
    for what, how in (("the car's sound is taken out of the microphone, a person is not", {}), ("no microphone: silence, never its own output", {"mic": False}),
                      ("no canceller in the image: the microphone as it is", {"module": False})):
        try:
            main(*where, **how)
            print("PASS", what, flush=True)
        except AssertionError as e:
            bad += 1
            print("FAIL", what + ":", e, flush=True)
    sys.exit(bool(bad))
