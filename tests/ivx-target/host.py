"""ivx-target-apply in a folder instead of a car: python3 tests/ivx-target/host.py [SHELL...]. SHELL: what runs it, `sh` when none is said."""
import json, os, pathlib, subprocess, sys, tempfile
APPLY = pathlib.Path(__file__).resolve().parents[2] / "dynamic-layers/qt6-layer/recipes-ivx/ivx-hmi/files/ivx-target-apply"
SHELL = sys.argv[1:] or ["sh"]
wrong = 0

def case(what, settings=None, zone=None, before="UTC", mark=None, audio=None, aa=None, nina=None, resp=None, plugged=False, said=None, args=(), rc=0, after="UTC", marked=None, manifest=None):
    global wrong
    with tempfile.TemporaryDirectory() as t:
        r = pathlib.Path(t)
        for z in ("UTC", "Europe/Berlin", "Asia/Tokyo", "Etc/GMT+2"):
            f = r / "usr/share/zoneinfo" / z; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(z)
        d = r / "etc/ivx/target.d"; d.mkdir(parents=True); (r / "etc/localtime").symlink_to("../usr/share/zoneinfo/" + before)
        (r / "secret").write_text("x")
        if settings is not None or manifest is not None:
            (d / "target.json").write_text(manifest or json.dumps({"schema": 1, "target": "t", "device_type": "x", "settings": settings}, indent=2))
        if zone is not None: (d / "zone").write_text(zone)
        if mark: (r / "var/lib/ivx").mkdir(parents=True); (r / "var/lib/ivx/target-zone").write_text(mark)
        if audio is not None: f = r / "etc/wireplumber/wireplumber.conf.d/70-ivx-target-audio.conf"; f.parent.mkdir(parents=True); f.write_text(audio)
        if nina is not None: (d / "nina.env").write_text(nina)
        if aa is not None: (d / "android-auto.env").write_text(aa)
        if resp is not None: (d / "respeaker.env").write_text(resp)
        if plugged: # the array plugged in, its node not ivx-audiod's user's (the folder's own user's)
            u = r / "sys/bus/usb/devices/1-1.2"; u.mkdir(parents=True)
            for k, v in (("idVendor", "2886"), ("idProduct", "0018"), ("busnum", "1"), ("devnum", "3")): (u / k).write_text(v + "\n")
            n = r / "dev/bus/usb/001/003"; n.parent.mkdir(parents=True); n.write_text("")
        for _ in range(1 if args else 2):       # a second time changes nothing
            p = subprocess.run([*SHELL, str(APPLY), *args], env={**os.environ, "IVX_TARGET_ROOT": t}, capture_output=True, text=True)
            is_ = os.readlink(r / "etc/localtime").partition("/zoneinfo/")[2]; m = (r / "var/lib/ivx/target-zone").exists()
            ok = p.returncode == rc and is_ == after and (marked is None or m == marked) and not list(r.glob("etc/*.new")) and (said is None or said in p.stderr)
            wrong += not ok
        print("PASS" if ok else "WRONG", what, "" if ok else (p.returncode, is_, m, p.stderr))

case("a zone is set", ["zone"], "Europe/Berlin\n", after="Europe/Berlin", marked=True)
case("a zone with a sign", ["zone"], "Etc/GMT+2\n", after="Etc/GMT+2")
case("the emulator's own zone gives way", ["zone"], "Asia/Tokyo\n", before="Europe/Berlin", after="Asia/Tokyo")
case("no configuration: nothing is touched", before="Europe/Berlin", after="Europe/Berlin", marked=False)
case("the configuration went: UTC again", before="Asia/Tokyo", mark="Asia/Tokyo", after="UTC", marked=False)
case("a zone nobody knows: UTC, and a no", ["zone"], "Mars/Base\n", before="Asia/Tokyo", rc=1)
case("a way out of the folder: UTC, and a no", ["zone"], "../../../secret\n", before="Asia/Tokyo", rc=1)
case("two lines: a no", ["zone"], "Asia/Tokyo\nEurope/Berlin\n", rc=1)
case("no zone file: a no", ["zone"], rc=1)
case("a zone file that no setting names is not used", ["audio"], "Asia/Tokyo\n", audio="x")
case("the sound's file is there", ["zone", "audio"], "Asia/Tokyo\n", audio="x", after="Asia/Tokyo")
case("the sound's file is missing: a no, the zone set all the same", ["zone", "audio"], "Asia/Tokyo\n", rc=1, after="Asia/Tokyo")
case("Android Auto's file is there", ["android-auto"], aa="# why\n\nIVX_AA_CONVERT=videoconvert!video/x-raw,format=BGRx\n")
case("Android Auto's file is missing: a no", ["android-auto"], rc=1)
case("Android Auto's file is empty: a no", ["android-auto"], aa="", rc=1)
case("Android Auto's file says something else: a no", ["android-auto"], aa="IVX_AA_VIDEO=1280x720\nLD_PRELOAD=/tmp/x\n", rc=1)
case("Nina's file is there", ["nina"], nina="# why\nNINA_MIC_ARGS=-audio respeaker\n")
case("Nina's file is missing: a no", ["nina"], rc=1)
case("Nina's file has another flag: a no", ["nina"], nina="NINA_MIC_ARGS=-audio respeaker -home /tmp\n", rc=1)
case("Nina's file names a file and no part of hers: a no", ["nina"], nina="NINA_MIC_ARGS=-audio /tmp/x.yaml\n", rc=1)
case("Nina's file is of the earlier way, with which she would be deaf: a no", ["nina"], nina="NINA_MIC_ARGS=-mic-source a -mic-ref 1\n", rc=1)
case("Nina's file says something else: a no", ["nina"], nina="NINA_MIC_ARGS=-audio pipewire\nLD_PRELOAD=/tmp/x\n", rc=1)
NINA_PI = "# why\nNINA_MIC_ARGS=-audio respeaker -mic-floor -43 -barge-margin 0.5 -array-state /run/ivx/respeaker.json\n"
case("Nina's file with her levels for the array", ["nina"], nina=NINA_PI)
case("Nina's levels with a state elsewhere: a no", ["nina"], nina=NINA_PI.replace("/run/ivx/respeaker.json", "/tmp/held.json"), rc=1)
case("Nina's levels without a state: a no", ["nina"], nina="NINA_MIC_ARGS=-audio respeaker -mic-floor -43\n", rc=1)
RESP = "# why\nAGCONOFF=0\nAGCGAIN=4\n"
case("the array's file", ["respeaker"], resp=RESP)
case("the array plugged in, not ivx-audiod's yet: said, at the next start, and not a no", ["respeaker"], resp=RESP, plugged=True, said="not ivx-audiod's yet")
case("the array plugged in: --check does not ask udev", ["respeaker"], resp=RESP, plugged=True, args=["--check"])
case("the array's gain alone: a no", ["respeaker"], resp="AGCGAIN=4\n", rc=1)
case("the array's own gain on: a no", ["respeaker"], resp=RESP.replace("AGCONOFF=0", "AGCONOFF=1"), rc=1)
case("the array's gain twice: a no", ["respeaker"], resp=RESP + "AGCGAIN=8\n", rc=1)
case("the array's file says something else: a no", ["respeaker"], resp=RESP + "ECHOONOFF=0\n", rc=1)
# The board's firmware: its file, before and after. A second run changes nothing (case runs twice).
PI = "# a Pi's\ndtoverlay=vc4-kms-v3d-pi4,cma-256\ndtparam=audio=on\nmax_framebuffers=2\n"; MENDED = PI.replace("dtparam=audio", "dtoverlay=\ndtparam=audio")
ON = "# why\nHEADPHONE_SOCKET=on\n"
def firmware(what, board, before, after, args=(), rc=0, name="aarch64-pi4-IVX.conf"):
    global wrong
    with tempfile.TemporaryDirectory() as t:
        r = pathlib.Path(t); d = r / "etc/ivx/target.d"; d.mkdir(parents=True); (r / "boot").mkdir()
        (d / "target.json").write_text(json.dumps({"schema": 1, "target": "aarch64-pi4-IVX", "device_type": "x", "settings": ["board"]}, indent=2))
        if board is not None: (d / name).write_text(board)
        f = r / "boot/config.txt"
        if before is not None: f.write_bytes(before.encode())
        for _ in range(1 if args else 2):
            p = subprocess.run([*SHELL, str(APPLY), *args], env={**os.environ, "IVX_TARGET_ROOT": t}, capture_output=True, text=True)
            has = f.read_bytes().decode() if f.exists() else None
            ok = p.returncode == rc and has == after and [x.name for x in (r / "boot").iterdir()] == ([] if after is None else ["config.txt"])
            wrong += not ok
        print("PASS" if ok else "WRONG", what, "" if ok else (p.returncode, has, p.stderr))

firmware("the headphone socket is set, one line", ON, PI, MENDED)
firmware("it is set already: the same file", ON, MENDED, MENDED)
firmware("a comment between the two lines", ON, MENDED.replace("dtoverlay=\n", "dtoverlay=\n# x\n"), MENDED.replace("dtoverlay=\n", "dtoverlay=\n# x\n"))
firmware("lines of the other kind of end stay as they are", ON, PI.replace("\n", "\r\n"), PI.replace("\n", "\r\n").replace("dtparam=audio", "dtoverlay=\ndtparam=audio"))
firmware("--check says no and changes nothing", ON, PI, PI, args=["--check"], rc=1)
firmware("--check is content", ON, MENDED, MENDED, args=["--check"])
firmware("no line for the sound: a no, not touched", ON, "max_framebuffers=2\n", "max_framebuffers=2\n", rc=1)
firmware("two lines for the sound: a no, not touched", ON, PI + "dtparam=audio=on\n", PI + "dtparam=audio=on\n", rc=1)
firmware("no firmware's file: a no, and none is made", ON, None, None, rc=1)
firmware("the file of another board: a no, not touched", ON, PI, PI, rc=1, name="x86-qemu-IVX.conf")
firmware("the board's file is missing: a no, not touched", None, PI, PI, rc=1)
firmware("the board's file says something else: a no, not touched", ON + "kernel=x\n", PI, PI, rc=1)
firmware("the board's file brings the firmware's own words: a no, not touched", "dtoverlay=x\n", PI, PI, rc=1)
# Bluetooth: connman's file, a stand-in for connman (it runs, or not; it does what it is asked, or not), and who had the last word.
OFF = "[global]\nOfflineMode=false\n\n[Bluetooth]\nEnable=false\nTethering=false\n\n[WiFi]\nEnable=true\n"; BT = OFF.replace("th]\nEnable=false", "th]\nEnable=true")
def bluetooth(what, before, after, says, runs=False, obeys=True, marked=False, mark=True, args=(), board="BLUETOOTH=on\n", person=None):
    global wrong
    with tempfile.TemporaryDirectory() as t:
        r = pathlib.Path(t); d = r / "etc/ivx/target.d"; d.mkdir(parents=True); bin = r / "bin"; bin.mkdir()
        (d / "target.json").write_text(json.dumps({"schema": 1, "target": "aarch64-pi4-IVX", "device_type": "x", "settings": ["board"]})); (d / "aarch64-pi4-IVX.conf").write_text(board)
        f = r / "var/lib/connman/settings"; m = r / "var/lib/ivx/target-bluetooth"
        if before is not None: f.parent.mkdir(parents=True); f.write_text(before)
        if marked: m.parent.mkdir(parents=True); m.write_text("on\n")
        (bin / "systemctl").write_text(f"#!/bin/sh\nexit {0 if runs else 3}\n"); (bin / "sleep").write_text("#!/bin/sh\n")
        (bin / "connmanctl").write_text(f"#!/bin/sh\necho \"$*\" >> {r}/asked\n" + (f"sed -i '/Blue/,/^$/s/Enable=false/Enable=true/' {f}\n" if obeys else "exit 1\n"))
        for x in bin.iterdir(): x.chmod(0o755)
        for turn in range(1 if args else 2):
            if turn and person is not None: f.write_text(person)
            p = subprocess.run([*SHELL, str(APPLY), *args], env={**os.environ, "IVX_TARGET_ROOT": t, "PATH": f"{bin}:{os.environ['PATH']}"}, capture_output=True, text=True)
        has = f.read_text() if f.exists() else None; asked = (r / "asked").exists()
        ok = p.returncode == 0 and has == after and says in p.stderr and m.exists() == mark and asked == (runs and before != BT and not marked and not args) and not list(f.parent.glob("*.new"))
        wrong += not ok
        print("PASS" if ok else "WRONG", what, "" if ok else (p.returncode, has, p.stderr, m.exists(), asked))

bluetooth("bluetooth: at the start, before connman: its file, nothing else in it changed", OFF, BT, "bluetooth: on")
bluetooth("bluetooth: the very first start, connman has no file", None, "[Bluetooth]\nEnable=true\n", "bluetooth: on")
bluetooth("bluetooth: a file without that part", "[WiFi]\nEnable=true\n", "[WiFi]\nEnable=true\n[Bluetooth]\nEnable=true\n", "bluetooth: on")
bluetooth("bluetooth: while connman runs it is asked", OFF, BT, "bluetooth: on", runs=True)
bluetooth("bluetooth: a person switched it off: it stays off", OFF, OFF, "off by a person", person=OFF)
bluetooth("bluetooth: the same while connman runs", OFF, OFF, "off by a person", runs=True, person=OFF)
bluetooth("bluetooth: no adapter: said, no fault, tried again", OFF, OFF, "not set yet", runs=True, obeys=False, mark=False)
bluetooth("bluetooth: on already", BT, BT, "bluetooth: on", runs=True)
bluetooth("bluetooth: --check changes nothing, not set", OFF, OFF, "not set yet", mark=False, args=["--check"])
bluetooth("bluetooth: --check, off by a person", OFF, OFF, "off by a person", marked=True, args=["--check"])
bluetooth("bluetooth: no longer asked for: left as it is, the mark goes", BT, BT, "", marked=True, mark=False, board="# nothing\n")
case("a setting of a later form: a no", ["zone", "radio"], "Asia/Tokyo\n", rc=1, after="Asia/Tokyo")
case("a manifest that is none: a no", manifest="{}", rc=1)
case("--check changes nothing", ["zone"], "Asia/Tokyo\n", args=["--check"], rc=1, after="UTC", marked=False)
case("--check is content", ["zone"], "Asia/Tokyo\n", before="Asia/Tokyo", args=["--check"], after="Asia/Tokyo")
case("another word is refused", ["zone"], "Asia/Tokyo\n", args=["--now"], rc=2)
print("ALL GOOD" if not wrong else f"{wrong} WRONG"); sys.exit(bool(wrong))
