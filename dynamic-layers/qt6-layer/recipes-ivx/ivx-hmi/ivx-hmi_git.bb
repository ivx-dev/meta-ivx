SUMMARY = "The IVX System UI and audio service"
DESCRIPTION = "ivx-hmi through its CMake entry point, with the image's own compiler, Qt, PipeWire \
and libyaml. Its Bazel build is the host build: that output is linked against an Ubuntu sysroot, \
for x86-64 only."
require ivx-hmi-source.inc
# Goes up when the packages change and the source does not.
PR = "r49"

SRC_URI += "file://ivx-system-ui.service file://system-ui.env file://ivx-audiod.service file://ivx-target.service file://ivx-target-apply file://70-ivx-respeaker.rules file://audio-capture.env"

inherit qt6-cmake pkgconfig systemd python3native ivx-plugin-interface ivx-notices
IVX_NOTICE_FILES = "maybe:${S}/plugins/licenses/nlohmann-json.txt"
IVX_INTERFACE_FILE = "${S}/plugins/INTERFACE"

# agl-compositor: its protocol files. Without them the System UI is built as an ordinary
# window, so the configure step below refuses that.
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native qtshadertools-native \
           wayland wayland-native agl-compositor pipewire libyaml \
           theia-node artheia-native nanopb-generator-native protobuf-native nanopb-runtime \
           curl nlohmann-json expat"
EXTRA_OECMAKE += "-DIVX_THEIA=ON"
# pane: the left pane under its rules (ivx-hmi experience/rules), with their engine. Off as it stands.
PACKAGECONFIG ??= ""
# ivx-hmi's simple climate is removed (the owner, 26 December 2026): the car's climate is its own plugin, ivx-plugin-hvac of ivx-hvac-plugin.
# An ivx-hmi from before that still has the switch, and it is held off here.
EXTRA_OECMAKE += "-DIVX_HVAC=OFF"
PACKAGECONFIG[pane] = "-DIVX_PANE_RULES=ON,-DIVX_PANE_RULES=OFF,metis-rt"
# screen: Nina brings an application onto the screen by a word (package ivx-plugin-screen). Off as it stands.
PACKAGECONFIG[screen] = "-DIVX_SCREEN=ON,-DIVX_SCREEN=OFF"
# market: a person installs, updates and removes plugins in Settings (ivx-hmi market/README.md). Off as it stands. It needs the update module
# ivx-bundle with mender-artifact on the target.
PACKAGECONFIG[market] = "-DIVX_MARKET=ON,-DIVX_MARKET=OFF"
# dials: the car's two dials, boards on USB (ivx-hmi dials/usb/README.md, "In the image"), package ivx-dials. Never with the emulator's stand-in, which has
# the same address. What reads them and the System UI are of one build: an older reader sends no time, and the System UI then drops all its moves.
PACKAGECONFIG[dials] = "-DIVX_DIALS_USB=ON,-DIVX_DIALS_USB=OFF"
# The plugins come from the ground station's depot, by the car's own way to it: there is no address to name.

do_configure:append() {
    # ivx-audiod's package says that it sets the microphone array (ivx-config-schema 2, below): only with a source that does.
    [ -f ${S}/audio/Respeaker.h ] || bbfatal "this ivx-hmi knows no microphone array: ivx-config-schema 2 would not be true"
    grep -q 'IVX_AGL_PROTOCOLS_FOUND:INTERNAL=1' ${B}/CMakeCache.txt || \
        bbfatal "agl-compositor's protocols were not found: the System UI would have no agl_shell client"
}

do_install:append() {
    install -d ${D}${systemd_system_unitdir} ${D}${sysconfdir}/ivx
    install -m0644 ${UNPACKDIR}/ivx-system-ui.service ${UNPACKDIR}/ivx-audiod.service ${UNPACKDIR}/ivx-target.service ${D}${systemd_system_unitdir}/
    install -D -m0755 ${UNPACKDIR}/ivx-target-apply ${D}${libexecdir}/ivx/ivx-target-apply
    # the array to ivx-audiod's user: in its package, as a configuration package may write only target.d and WirePlumber's file
    install -D -m0644 ${UNPACKDIR}/70-ivx-respeaker.rules ${D}${nonarch_base_libdir}/udev/rules.d/70-ivx-respeaker.rules
    install -m0644 ${UNPACKDIR}/system-ui.env ${D}${sysconfdir}/ivx/system-ui.env
    # ivx-audio-capture: the hook is ivx-hmi's own two files
    install -D -m0644 ${S}/audiod/wireplumber/hold-capture.lua ${D}${datadir}/wireplumber/scripts/ivx/hold-capture.lua
    install -D -m0644 ${S}/audiod/wireplumber/70-ivx-capture.conf ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/70-ivx-capture.conf
    install -D -m0644 ${UNPACKDIR}/audio-capture.env ${D}${datadir}/ivx/audio-capture.env
    # Its log and IVI Core's in a file of their own; the folder is theia-rig's.
    if [ "${IVX_LOG_FILES}" = 1 ]; then
        echo "THEIA_LOGGER=file:/var/log/ivx/system-ui/system-ui.log${IVX_LOG_LIMIT}" >> ${D}${sysconfdir}/ivx/system-ui.env
    fi
}

# ivx-persona is the tests' window host, in no image.
PACKAGES = "${PN}-dbg ${@bb.utils.contains('PACKAGECONFIG', 'dials', 'ivx-dials', '', d)} ivx-system-ui ivx-audiod ivx-plugin-web-radio ivx-plugin-feeds ivx-plugin-narration ivx-plugin-timers ivx-plugin-routines ivx-plugin-settings ivx-plugin-videos ivx-plugin-agenda ivx-plugin-screen ivx-audio-capture ivx-persona"
SYSTEMD_PACKAGES = "ivx-system-ui ivx-audiod"

# The supervisor starts it as the user dials when the first dial is plugged in, with the groups that this user has: dialout is the serial ports'.
# Without the dials there is no user to make, and the class ends the build of a recipe that names none.
inherit_defer ${@bb.utils.contains('PACKAGECONFIG', 'dials', 'useradd', '', d)}
USERADD_PACKAGES = "ivx-dials"
USERADD_PARAM:ivx-dials = "--system --home-dir /nonexistent --no-create-home --shell /sbin/nologin --groups dialout --user-group dials"
SUMMARY:ivx-dials = "The car's two dials on USB: what reads them, for Theia's supervisor"
FILES:ivx-dials = "${libexecdir}/ivx/dials-usb ${nonarch_base_libdir}/udev/rules.d/70-ivx-dials.rules ${nonarch_libdir}/udev/rules.d/70-ivx-dials.rules \
                   ${nonarch_libdir}/theia/tree.d/dials.json ${nonarch_libdir}/tmpfiles.d/dials.conf"
RDEPENDS:ivx-dials = "ivx-system-ui (= ${EXTENDPKGV})"
RCONFLICTS:ivx-dials = "ivx-dials-standin"

FILES:ivx-system-ui = "${bindir}/ivx-system-ui ${sysconfdir}/ivx/system-ui.env ${systemd_system_unitdir}/ivx-system-ui.service \
                       ${datadir}/ivx/experience.rules ${libexecdir}/ivx/ivx-plugins"
CONFFILES:ivx-system-ui = "${sysconfdir}/ivx/system-ui.env"
# qtimageformats: the cards' grounds are WebP pictures
RDEPENDS:ivx-system-ui = "agl-compositor ivx-font-roboto-flex ivx-audiod qtwayland qtdeclarative-qmlplugins qtimageformats-plugins"
SYSTEMD_SERVICE:ivx-system-ui = "ivx-system-ui.service"
FILES:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', '${libexecdir}/ivx/ivx-plugind ${datadir}/ivx/INTERFACE \
                          ${systemd_system_unitdir}/ivx-plugind.socket ${systemd_system_unitdir}/ivx-plugind@.service \
                          ${systemd_system_unitdir}/ivx-plugind-look.timer ${systemd_system_unitdir}/ivx-plugind-look@.service', '', d)}"
RDEPENDS:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', 'ca-certificates', '', d)}"
SYSTEMD_SERVICE:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', 'ivx-plugind.socket ivx-plugind-look.timer', '', d)}"

FILES:ivx-audiod = "${bindir}/ivx-audiod ${systemd_system_unitdir}/ivx-audiod.service \
                    ${libexecdir}/ivx/ivx-target-apply ${systemd_system_unitdir}/ivx-target.service \
                    ${nonarch_base_libdir}/udev/rules.d/70-ivx-respeaker.rules"
# What ivx-config-TARGET (class ivx-config) may ask of the software: the form of the configuration that ivx-target-apply reads.
# 2: the setting respeaker (the array's file; an ivx-audiod that sets the array, ivx-hmi e3f6460 or later, and its rule). 1 stays.
RPROVIDES:ivx-audiod += "ivx-config-schema (= 1) ivx-config-schema (= 2)"
RDEPENDS:ivx-audiod = "pipewire wireplumber-config-ivx-aud"
# Its unit reads ivx-audio-capture's switch (the package ivx-audio-capture, above).
RPROVIDES:ivx-audiod += "ivx-audio-capture-service (= 1)"
SYSTEMD_SERVICE:ivx-audiod = "ivx-audiod.service ivx-target.service"

# A plugin of the image: its folder (plugin.yaml, view, Nina's part) and its process, of one
# build. Theia's supervisor starts the process: the package brings its file of the tree (ivx-hmi plugins/tree.cmake).
SUMMARY:ivx-plugin-web-radio = "The IVX web radio: process, view and Nina's part"
FILES:ivx-plugin-web-radio = "${datadir}/ivx/plugins/web-radio ${libexecdir}/ivx/web-radio ${nonarch_libdir}/tmpfiles.d/ivx-plugin-web-radio.conf \
                            ${nonarch_libdir}/theia/tree.d/ivx-web-radio.json"
RDEPENDS:ivx-plugin-web-radio = "ivx-system-ui ivx-audiod mpd"
# A plugin's view is in the plugin's folder (ivi-core/README.md), not below libdir.
INSANE_SKIP:ivx-plugin-web-radio += "libdir"

# Its publishers are the demonstration's choice (ivx-hmi plugins/feeds/README.md).
SUMMARY:ivx-plugin-feeds = "The IVX news: process, view and Nina's part"
FILES:ivx-plugin-feeds = "${datadir}/ivx/plugins/feeds ${libexecdir}/ivx/feeds ${nonarch_libdir}/tmpfiles.d/ivx-plugin-feeds.conf \
                            ${nonarch_libdir}/theia/tree.d/ivx-feeds.json"
RDEPENDS:ivx-plugin-feeds = "ivx-system-ui ca-certificates"
INSANE_SKIP:ivx-plugin-feeds += "libdir"

# Its node is in Nina's process (served_by: nina), so it has a view alone. Needs nina-car 48822e4 or later.
SUMMARY:ivx-plugin-narration = "What and why: what Nina did and the rule it came from, the view"
FILES:ivx-plugin-narration = "${datadir}/ivx/plugins/narration"
RDEPENDS:ivx-plugin-narration = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-narration += "libdir"

# YouTube's own player on a page, told who shows it by the System UI's IVX_PAGES_ADDRESS (ivx-hmi plugins/videos/README.md).
SUMMARY:ivx-plugin-videos = "The IVX videos: process and view"
FILES:ivx-plugin-videos = "${datadir}/ivx/plugins/videos ${libexecdir}/ivx/videos ${nonarch_libdir}/tmpfiles.d/ivx-plugin-videos.conf \
                            ${nonarch_libdir}/theia/tree.d/ivx-videos.json"
RDEPENDS:ivx-plugin-videos = "ivx-system-ui ivx-audiod ca-certificates"
INSANE_SKIP:ivx-plugin-videos += "libdir"

# Nina serves these four as well; their panels are pages (web-view/1).
SUMMARY:ivx-plugin-timers = "Nina's timers, the view"
FILES:ivx-plugin-timers = "${datadir}/ivx/plugins/timers"
RDEPENDS:ivx-plugin-timers = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-timers += "libdir"
SUMMARY:ivx-plugin-routines = "Nina's routines, the view"
FILES:ivx-plugin-routines = "${datadir}/ivx/plugins/routines"
RDEPENDS:ivx-plugin-routines = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-routines += "libdir"
SUMMARY:ivx-plugin-agenda = "Nina's agenda, the view"
FILES:ivx-plugin-agenda = "${datadir}/ivx/plugins/agenda"
RDEPENDS:ivx-plugin-agenda = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-agenda += "libdir"
SUMMARY:ivx-plugin-settings = "Nina's settings, the view"
FILES:ivx-plugin-settings = "${datadir}/ivx/plugins/settings"
RDEPENDS:ivx-plugin-settings = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-settings += "libdir"
# No view and no process: its node is the System UI's, the package is Nina's part.
SUMMARY:ivx-plugin-screen = "Nina's word for what stands on the screen"
FILES:ivx-plugin-screen = "${datadir}/ivx/plugins/screen"
RDEPENDS:ivx-plugin-screen = "ivx-system-ui nina-car-core"
INSANE_SKIP:${PN}-dbg += "libdir"

# Who may hear the cabin's microphone (ivx-hmi audiod/README.md), off in every image: a bundle brings this one package. It switches all three on at
# once, and none without the others: the session manager's hook in WirePlumber's folder, and the one file that both programs read their switch from
# (ivx-audiod.service, and nina-car-core's file of Theia's tree). Without it all three are as before. Should only part of them have started anew, the
# safe side is deaf: a hook holds every recorder until ivx-audiod grants it, ivx-audiod grants nothing without the hook, and her core, switched, hears
# only with a grant.
SUMMARY:ivx-audio-capture = "ivx-audiod decides who hears the microphone: Nina does not listen during a call"
FILES:ivx-audio-capture = "${datadir}/wireplumber/scripts/ivx/hold-capture.lua ${sysconfdir}/wireplumber/wireplumber.conf.d/70-ivx-capture.conf \
                           ${datadir}/ivx/audio-capture.env"
RDEPENDS:ivx-audio-capture = "ivx-audiod nina-car-core wireplumber-config-ivx-aud ivx-audio-capture-service (= 1) ivx-audio-capture-core (= 1)"

FILES:ivx-persona = "${bindir}/ivx-persona"

# Each plugin asks for the plugin interface that it was built with (classes-recipe/ivx-plugin-interface.bbclass), and for exactly the core of
# Nina that it was built for, where it needs her. ivx-base, the exact build, is for plugins from before 27 December 2026.
require recipes-nina/nina-car-rules/nina-car-rules-pins.inc
RPROVIDES:ivx-system-ui += "ivx-base (= ${SRCREV}) ivx-plugin-interface"
python () {
    for package in d.getVar("PACKAGES").split():
        if package.startswith("ivx-plugin-"):
            d.appendVar("RDEPENDS:" + package, " ivx-plugin-interface")
            if "nina-car-core" in d.getVar("RDEPENDS:" + package).split():
                d.appendVar("RDEPENDS:" + package, " ivx-nina-base (= ${NINA_CAR})")
}
