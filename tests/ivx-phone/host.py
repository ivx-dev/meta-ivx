#!/usr/bin/env python3
"""Who of the car may speak to the phone's daemons, and what of BlueZ's settings the car has. By hand, on a Linux PC:

    python3 tests/ivx-phone/host.py --bluez bluez-5.86.tar.xz --ofono ofono-2.19.tar.xz --plugin FOLDER

FOLDER has the plugin's ivx-phone.conf. BlueZ's and oFono's own files are taken from their sources and changed as the recipes change them, and
a private dbus-daemon with the policy of a system bus reads them. A PC has one user to try with: so each of the car's users is played in turn, by that user's name in the
files being this one's. Needs dbus-daemon, busctl and python3-gi. The machine's own buses are not touched."""
import argparse
import getpass
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import textwrap

LAYER = pathlib.Path(__file__).resolve().parents[2]
RECIPE = LAYER / "recipes-connectivity/bluez5"
NAMES = ("org.bluez", "org.ofono", "org.bluez.obex")
MAY = {"root": set(NAMES), "pipewire": {"org.bluez", "org.ofono"}, "ivx-phone": set(NAMES), "nina": set(), "theia": set()}
OWN = {"root": set(NAMES), "pipewire": set(), "ivx-phone": {"org.bluez.obex"}, "nina": set(), "theia": set()}
# AGL's wireplumber-config-agl, /etc/dbus-1/system.d/wireplumber-bluetooth.conf
WIREPLUMBER = '<busconfig><policy user="pipewire"><allow send_destination="org.bluez"/><allow send_destination="org.ofono"/></policy></busconfig>'
BUS = """<busconfig><type>system</type><auth>EXTERNAL</auth><listen>unix:path={at}/bus</listen>
<policy context="default"><allow user="*"/><deny own="*"/><deny send_type="method_call"/><allow send_type="signal"/>
<allow send_requested_reply="true" send_type="method_return"/><allow send_requested_reply="true" send_type="error"/>
<allow receive_type="method_call"/><allow receive_type="method_return"/><allow receive_type="error"/><allow receive_type="signal"/>
<allow send_destination="org.freedesktop.DBus"/></policy>
<includedir>{at}/d</includedir>{more}</busconfig>"""
OWNER = """
import sys
from gi.repository import Gio, GLib
bus = Gio.DBusConnection.new_for_address_sync(sys.argv[1], Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
got = [bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "RequestName", GLib.Variant("(su)", (n, 4)), None, 0, -1, None).unpack()[0] for n in sys.argv[2:]]
print("owned", got, flush=True)
GLib.MainLoop().run()
"""


def files(bluez, ofono, plugin, narrowed=True):
    def of(archive, end):
        with tarfile.open(archive) as t:
            return t.extractfile(next(m for m in t if m.name.endswith(end))).read().decode()
    out = {"bluetooth.conf": of(bluez, "/src/bluetooth.conf"), "obex.conf": of(bluez, "/obexd/src/obex.conf")}
    if narrowed:
        for name, text in out.items():
            out[name] = subprocess.run(["sed", "-f", RECIPE / "files/narrow-policy.sed"], input=text, capture_output=True, text=True, check=True).stdout
    phone = of(ofono, "/src/ofono.conf")
    if narrowed:
        edit = re.search(r"sed -i '(/<policy at_console.*)' \$policy", (LAYER / "recipes-connectivity/ofono/ofono_%.bbappend").read_text())[1]
        phone = subprocess.run(["sed", edit], input=phone, capture_output=True, text=True, check=True).stdout
    out |= {"ofono.conf": phone, "wireplumber-bluetooth.conf": WIREPLUMBER}
    if plugin:
        out["ivx-phone.conf"] = (plugin / "ivx-phone.conf").read_text()
    return out


def bus(at, texts, user, own_all):
    """A bus where this PC's user is `user` of the car, and every other of the car's users is nobody here."""
    (at / "d").mkdir()
    for name, text in texts.items():
        text = re.sub(r'<policy user="([^"]*)">', lambda m: f'<policy user="{getpass.getuser() if m[1] == user else "root"}">', text)
        (at / "d" / name).write_text(text)
    more = f'<policy user="{getpass.getuser()}">' + "".join(f'<allow own="{n}"/>' for n in NAMES) + "</policy>" if own_all else ""
    (at / "conf").write_text(BUS.format(at=at, more=more))
    p = subprocess.Popen(["dbus-daemon", f"--config-file={at}/conf", "--nofork", "--print-address"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return p, p.stdout.readline().strip()


def speaks(texts, user):
    with tempfile.TemporaryDirectory() as t:
        daemon, address = bus(pathlib.Path(t), texts, user, True)
        # one process a name, as in the car: a rule for a name counts for every name that its owner has
        owners = [subprocess.Popen([sys.executable, "-c", OWNER, address, n], stdout=subprocess.PIPE, text=True) for n in NAMES]
        try:
            assert all(o.stdout.readline().startswith("owned [1]") for o in owners), "the daemons' names were not taken"
            can = set()
            for n in NAMES:
                r = subprocess.run(["busctl", f"--address={address}", "call", n, "/", "org.freedesktop.DBus.Peer", "Ping"], capture_output=True, text=True, timeout=30)
                if r.returncode == 0:
                    can.add(n)
                else:
                    assert "denied" in r.stderr.lower() or "rejected" in r.stderr.lower(), r.stderr
            return can
        finally:
            for p in (*owners, daemon):
                p.kill(), p.wait()


def owns(texts, user):
    with tempfile.TemporaryDirectory() as t:
        daemon, address = bus(pathlib.Path(t), texts, user, False)
        try:
            can = set()
            for n in NAMES:
                r = subprocess.run(["busctl", f"--address={address}", "call", "org.freedesktop.DBus", "/", "org.freedesktop.DBus", "RequestName", "su", n, "4"],
                                   capture_output=True, text=True, timeout=30)
                if r.returncode == 0:
                    can.add(n)
                else:
                    assert "denied" in r.stderr.lower() or "not allowed" in r.stderr, r.stderr
            return can
        finally:
            daemon.kill(), daemon.wait()


def main():
    a = argparse.ArgumentParser()
    for name in ("bluez", "ofono", "plugin"):
        a.add_argument("--" + name, type=pathlib.Path, required=True)
    a = a.parse_args()
    bad = 0

    def say(good, what):
        nonlocal bad
        bad += not good
        print("PASS" if good else "FAIL", what)

    ours = files(a.bluez, a.ofono, a.plugin)
    for user, names in MAY.items():
        can = speaks(ours, user)
        say(can == names, f"{user} speaks to {sorted(can) or 'none of them'}")
        can = owns(ours, user)
        say(can == OWN[user], f"{user} may be {sorted(can) or 'none of them'}")
    can = speaks(files(a.bluez, a.ofono, a.plugin, narrowed=False), "nina")
    say(can - {"org.ofono"} == {"org.bluez", "org.bluez.obex"}, f"CONTROL: with the files as they come, nina speaks to {sorted(can)}")   # oFono's: only one who sits at the screen
    can = speaks(files(a.bluez, a.ofono, None), "ivx-phone")
    say(can == set(), f"CONTROL: without the plugin's file, ivx-phone speaks to {sorted(can) or 'none of them'}")

    recipe = (RECIPE / "bluez5_%.bbappend").read_text()
    with tarfile.open(a.bluez) as t:
        conf = t.extractfile(next(m for m in t if m.name.endswith("/src/main.conf"))).read().decode()
    step = re.search(r'    for set in .*?\n    done\n', recipe, re.S)[0]
    script = textwrap.dedent(step).replace("${IVX_BLUETOOTH_NAME}", "IVX").replace("${D}${sysconfdir}/bluetooth/main.conf", '"$1"')
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "main.conf"
        run = lambda: subprocess.run(["sh", "-ec", 'bbfatal() { echo "$*" >&2; exit 1; }\n' + script, "x", f], capture_output=True, text=True)  # noqa: E731
        f.write_text(conf)
        r = run()
        now = [x for x in f.read_text().splitlines() if x and x[0] not in "#["]
        say(r.returncode == 0 and now == ["Name = IVX", "Class = 0x200420", "ControllerMode = bredr"], f"BlueZ's settings are {now} {r.stderr.strip()}")
        f.write_text(conf.replace("#ControllerMode", "#Mode"))
        r = run()
        say(r.returncode == 1 and "no ControllerMode" in r.stderr, f"CONTROL: a BlueZ without that setting ends the build: {r.stderr.strip()}")
    print("ALL GOOD" if not bad else f"{bad} WRONG")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
