# meta-ivx
AGL downstream Yocto distribution and integration recipes

## M0 downstream layer

The candidate base is AGL UCB Vimba 22.0.1 on Wrynose. This metadata-only
layer reserves the product collection. Recipes and activation policy await
an approved provider inventory. Keep machine selection in meta-ivx-bsp.

[Reference projects](release/vimba-22.0.1.json) records the path, resolved
remote and immutable Git revision for all 34 projects in the published
[Pi 4 build manifest](https://download.automotivelinux.org/AGL/release/vimba/22.0.1/raspberrypi4/raspberrypi4_repo_default.xml).
The observed XML SHA-256 was
`959de1c36faa3188776e50918d9fdf4d5bbf3134712aca7f536e886fac915d13`.
The release manifest repository commit is `afc93a6e9b028d3f59f48f1601c8e153f926517d`.
Run `scripts/ci host` for static lock checks. The integration workspace pins
this layer and compares prepared trees before handing off to BitBake.

The Pi inventory is a starting point for qualification. Recipe downloads,
firmware rights, compiler provenance, private keys, boot and physical behavior
need independent evidence. Keep the upstream demo isolated from vehicle networks.

## Audio focus (IVX-AUD)

The IVX Audio Manager (AUD, `ivx-audiod`) owns playback focus and the
master volume. `wireplumber-config-ivx-aud` sets every AGL role loopback's
action to `mix` (WirePlumber routes but does not duck or cork), restates that
stream properties are not restored, and mutes each new playback stream until
AUD grants it focus (`ivx/mute-new-streams.lua`). `agl-service-audiomixer` is
installed but not started. Verified on the IVX emulator image (PipeWire 1.6.8,
WirePlumber 0.5.14): ivx-aud-focus step 4.

## Communication stack and mpd

`ivx-etcd` is one etcd member on localhost for Theia's PER (IVX-PLT-002), from
etcd's release binaries, for arm64 and amd64. `etcd-cpp-apiv3` is built with
its synchronous client only. The image also carries gRPC, Protobuf, nanopb and
the TIPC module, so that its SDK does too.

mpd plays through AGL's native PipeWire output. Its HTTP input (libcurl, for
internet radio) is required explicitly.

## System UI and audio service

`ivx-hmi` (`dynamic-layers/qt6-layer/recipes-ivx/`) builds
[ivx-hmi](https://github.com/ivx-dev/ivx-hmi) through its CMake entry point, with
the image's own compiler, Qt, PipeWire and libyaml, for any machine.

| Package | What |
|---|---|
| `ivx-system-ui` | agl-compositor's one shell client; settings in `/etc/ivx/system-ui.env` |
| `ivx-audiod` | the audio service, as user `pipewire`, port `/run/ivx/audio.sock` |

They replace AGL's `homescreen` and `launcher` in the demo image.

## Display

`recipes-graphics/wayland/weston-ini-conf.bbappend` replaces AGL's rotated demo
output by one setting per board: `IVX_DISPLAY_OUTPUT`, `_MODE`, `_TRANSFORM` and
`_SLICE`. The board's layer sets them. `_SLICE` is for a display larger than the
panel: applications and the System UI get that part of it.

## agl-compositor

Two patches on AGL's compositor (`recipes-graphics/wayland/`): the event
`app_geometry` in `agl_shell` version 12, which tells the System UI where a
floating window really is, and a crash fix (the compositor died with any client
it had launched). `agl-shell-check` tests the event on a target; it is in no
image.

## Our offer

For at least three years after a release, we give anyone the complete
corresponding source of its GPL, LGPL and MPL components, at no more than the
cost of giving it. Open an [issue](https://github.com/ivx-dev/ivx/issues) with
the release's name and the package's name. A unit has the same text in
`/usr/share/licenses/SOURCE-OFFER`.
