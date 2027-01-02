#!/usr/bin/env python3
"""ivx-panel-turn against screens that are not there: only an upright panel is turned, and the other way by one value."""
import pathlib, subprocess, tempfile
TOOL = pathlib.Path(__file__).parents[1] / "recipes-graphics/wayland/ivx-panel-turn/ivx-panel-turn"
INI = "[core]\nidle-time=0\n\n[output]\nname=HDMI-A-2\ntransform=rotate-90\n\n[output]\nname=HDMI-A-1\nmode=1680x1050@60\ntransform=normal\nactivation-area=1280x400+200,325\n"

def edid(w, h):
    e = bytearray(128); e[54:62] = bytes([1, 1, w % 256, 0, w // 256 * 16, h % 256, 0, h // 256 * 16]); return bytes(e)

def made(screens, conf="PANEL_TURN=90\n", target=""):
    with tempfile.TemporaryDirectory() as t:
        r = pathlib.Path(t)
        for name, (status, e) in screens.items():
            d = r / "sys/class/drm" / name; d.mkdir(parents=True); (d / "status").write_text(status + "\n"); (d / "edid").write_bytes(e)
        for p, text in (("etc/xdg/weston/weston.ini", INI), ("etc/ivx/panel.conf", conf), ("etc/ivx/target.d/a-b-IVX.conf", target)):
            (r / p).parent.mkdir(parents=True, exist_ok=True); (r / p).write_text(text)
        (r / "run/ivx-panel").mkdir(parents=True); (r / "run/ivx-panel/weston.ini").write_text("of the start before")
        p = subprocess.run(["sh", TOOL], env={"IVX_PANEL_ROOT": t, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True); assert p.returncode == 0, p.stderr
        f = r / "run/ivx-panel/weston.ini"; return f.read_text() if f.exists() else None

up, wide, none = ("connected", edid(400, 1280)), ("connected", edid(1680, 1050)), ("disconnected", b"")
assert made({"card0-HDMI-A-1": wide, "card0-HDMI-A-2": none, "card0-Writeback-1": ("connected", b"")}) is None, "another screen stays as it is"
got = made({"card0-HDMI-A-1": up, "card0-HDMI-A-2": none})
assert got.count("name=HDMI-A-1") == 1 and "1680" not in got and "activation-area" not in got and "name=HDMI-A-2" in got and "[core]\nidle-time=0" in got
assert got.endswith("[output]\nname=HDMI-A-1\nmode=400x1280\ntransform=rotate-90\n"), got
assert made({"card0-HDMI-A-1": up}, "PANEL_TURN=270\n").endswith("rotate-270\n")
assert made({"card0-HDMI-A-1": up}, target="HEADPHONE_SOCKET=on\nPANEL_TURN=270\n").endswith("rotate-270\n"), "the board's configuration is the last word"
assert made({"card0-HDMI-A-1": up}, "PANEL_TURN=45\n").endswith("rotate-90\n")
assert made({"card0-HDMI-A-1": up}, "").endswith("rotate-90\n")
got = made({"card0-HDMI-A-1": wide}, "PANEL=HDMI-A-1\nPANEL_TURN=270\n"); assert "mode=42.00 400 " in got and got.endswith("rotate-270\n")
assert made({"card0-HDMI-A-1": wide}, "PANEL=HDMI-A-2\n") is None and made({"card0-HDMI-A-1": none}, "PANEL=HDMI-A-1\n") is None
print("OK: 9 cases of ivx-panel-turn")
