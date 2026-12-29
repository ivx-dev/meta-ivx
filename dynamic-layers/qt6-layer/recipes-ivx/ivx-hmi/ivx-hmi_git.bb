SUMMARY = "The IVX System UI and audio service"
DESCRIPTION = "ivx-hmi through its CMake entry point, with the image's own compiler, Qt, PipeWire \
and libyaml. Its Bazel build is the host build: that output is linked against an Ubuntu sysroot, \
for x86-64 only."
require ivx-hmi-source.inc
# Goes up when the packages change and the source does not.
PR = "r9"

SRC_URI += "file://ivx-system-ui.service file://system-ui.env file://ivx-audiod.service file://ivx-target.service file://ivx-target-apply"

inherit qt6-cmake pkgconfig systemd python3native ivx-plugin-interface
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
# A second marketplace, typed in Settings, http in a private network too: for trials of the lab. Off here and in every layer: only a
# build's own local configuration turns it on. What it offers needs the same signature.
PACKAGECONFIG[market-dev] = "-DIVX_MARKET_DEV_SOURCE=ON,-DIVX_MARKET_DEV_SOURCE=OFF"
# Where the marketplace is, for /etc/ivx/marketplace.json: an https address. What comes from it counts by its signature alone. Empty: the file
# is another package's.
IVX_MARKET_SERVER ??= "https://raw.githubusercontent.com/ivx-dev/ivx-plugins/main/market"
# google: the person's Google account (package ivx-plugin-google). Off as it stands. Needs an ivx-hmi from 4420d10 on: its units wait for the plugin.
PACKAGECONFIG[google] = "-DIVX_GOOGLE=ON,-DIVX_GOOGLE=OFF"

do_configure:append() {
    grep -q 'IVX_AGL_PROTOCOLS_FOUND:INTERNAL=1' ${B}/CMakeCache.txt || \
        bbfatal "agl-compositor's protocols were not found: the System UI would have no agl_shell client"
}

do_install:append() {
    install -d ${D}${systemd_system_unitdir} ${D}${sysconfdir}/ivx
    install -m0644 ${UNPACKDIR}/ivx-system-ui.service ${UNPACKDIR}/ivx-audiod.service ${UNPACKDIR}/ivx-target.service ${D}${systemd_system_unitdir}/
    install -D -m0755 ${UNPACKDIR}/ivx-target-apply ${D}${libexecdir}/ivx/ivx-target-apply
    install -m0644 ${UNPACKDIR}/system-ui.env ${D}${sysconfdir}/ivx/system-ui.env
    # Its log and IVI Core's in a file of their own; the folder is theia-rig's.
    if [ "${IVX_LOG_FILES}" = 1 ]; then
        echo "THEIA_LOGGER=file:/var/log/ivx/system-ui/system-ui.log${IVX_LOG_LIMIT}" >> ${D}${sysconfdir}/ivx/system-ui.env
    fi
    if ${@bb.utils.contains('PACKAGECONFIG', 'market', 'true', 'false', d)} && [ -n "${IVX_MARKET_SERVER}" ]; then
        printf '{"server": "%s"}\n' "${IVX_MARKET_SERVER}" > ${D}${sysconfdir}/ivx/marketplace.json
        chmod 0644 ${D}${sysconfdir}/ivx/marketplace.json
    fi
}

# ivx-persona is the tests' window host, in no image.
PACKAGES = "${PN}-dbg ivx-system-ui ivx-audiod ivx-plugin-web-radio ivx-plugin-weather ivx-plugin-feeds ivx-plugin-narration ivx-plugin-timers ivx-plugin-settings ivx-plugin-videos ivx-plugin-agenda ivx-plugin-screen ivx-plugin-google ivx-google-system ivx-persona"
SYSTEMD_PACKAGES = "ivx-system-ui ivx-audiod"

FILES:ivx-system-ui = "${bindir}/ivx-system-ui ${sysconfdir}/ivx/system-ui.env ${systemd_system_unitdir}/ivx-system-ui.service \
                       ${datadir}/ivx/experience.rules ${libexecdir}/ivx/ivx-plugins"
CONFFILES:ivx-system-ui = "${sysconfdir}/ivx/system-ui.env ${sysconfdir}/ivx/marketplace.json"
# qtimageformats: the cards' grounds are WebP pictures
RDEPENDS:ivx-system-ui = "agl-compositor ivx-font-roboto-flex ivx-audiod qtwayland qtdeclarative-qmlplugins qtimageformats-plugins"
SYSTEMD_SERVICE:ivx-system-ui = "ivx-system-ui.service"
FILES:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', '${libexecdir}/ivx/ivx-plugind ${datadir}/ivx/INTERFACE ${sysconfdir}/ivx/marketplace.json \
                          ${systemd_system_unitdir}/ivx-plugind.socket ${systemd_system_unitdir}/ivx-plugind@.service \
                          ${systemd_system_unitdir}/ivx-plugind-look.timer ${systemd_system_unitdir}/ivx-plugind-look@.service', '', d)}"
RDEPENDS:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', 'ca-certificates', '', d)}"
SYSTEMD_SERVICE:ivx-system-ui += "${@bb.utils.contains('PACKAGECONFIG', 'market', 'ivx-plugind.socket ivx-plugind-look.timer', '', d)}"

FILES:ivx-audiod = "${bindir}/ivx-audiod ${systemd_system_unitdir}/ivx-audiod.service \
                    ${libexecdir}/ivx/ivx-target-apply ${systemd_system_unitdir}/ivx-target.service"
# What ivx-config-TARGET (class ivx-config) may ask of the software: the form of the configuration that ivx-target-apply reads.
RPROVIDES:ivx-audiod += "ivx-config-schema (= 1)"
RDEPENDS:ivx-audiod = "pipewire wireplumber-config-ivx-aud"
SYSTEMD_SERVICE:ivx-audiod = "ivx-audiod.service ivx-target.service"

# A plugin of the image: its folder (plugin.yaml, view, Nina's part) and its process, of one
# build. Theia's supervisor starts the process: the package brings its file of the tree (ivx-hmi plugins/tree.cmake).
SUMMARY:ivx-plugin-web-radio = "The IVX web radio: process, view and Nina's part"
FILES:ivx-plugin-web-radio = "${datadir}/ivx/plugins/web-radio ${libexecdir}/ivx/web-radio ${nonarch_libdir}/tmpfiles.d/ivx-plugin-web-radio.conf \
                            ${nonarch_libdir}/theia/tree.d/ivx-web-radio.json"
RDEPENDS:ivx-plugin-web-radio = "ivx-system-ui ivx-audiod mpd"
# A plugin's view is in the plugin's folder (ivi-core/README.md), not below libdir.
INSANE_SKIP:ivx-plugin-web-radio += "libdir"

# It asks nobody and sends nothing before a person's yes in its panel.
SUMMARY:ivx-plugin-weather = "The IVX weather: process, view and Nina's part"
FILES:ivx-plugin-weather = "${datadir}/ivx/plugins/weather ${libexecdir}/ivx/weather ${nonarch_libdir}/tmpfiles.d/ivx-plugin-weather.conf \
                            ${nonarch_libdir}/theia/tree.d/ivx-weather.json"
RDEPENDS:ivx-plugin-weather = "ivx-system-ui ca-certificates"
INSANE_SKIP:ivx-plugin-weather += "libdir"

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

# Nina serves these three as well; their panels are pages (web-view/1).
SUMMARY:ivx-plugin-timers = "Nina's timers, the view"
FILES:ivx-plugin-timers = "${datadir}/ivx/plugins/timers"
RDEPENDS:ivx-plugin-timers = "ivx-system-ui nina-car-core"
INSANE_SKIP:ivx-plugin-timers += "libdir"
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
# Its process is a user of its own (DynamicUser), to whom systemd gives the sign-in's two files out of Nina's folder: so from a unit and
# not from Theia's supervisor. It does not ask for nina-car-core, which would tie it to one build of her core.
SUMMARY:ivx-plugin-google = "The person's Google account: process and view"
FILES:ivx-plugin-google = "${datadir}/ivx/plugins/google ${libexecdir}/ivx/google"
RDEPENDS:ivx-plugin-google = "ivx-system-ui ca-certificates ivx-google-system"
INSANE_SKIP:ivx-plugin-google += "libdir"
# Its units are a package beside it: the marketplace updates the plugin alone, and a package from there brings no unit. Only a bundle has this one.
SUMMARY:ivx-google-system = "What starts the Google plugin, and gives it the sign-in"
FILES:ivx-google-system = "${@bb.utils.contains('PACKAGECONFIG', 'google', '${systemd_system_unitdir}/ivx-google.service \
                          ${systemd_system_unitdir}/ivx-google.path ${systemd_system_unitdir}/ivx-google-again@.service ${systemd_system_unitdir}/ivx-google.service.d', '', d)}"
SYSTEMD_PACKAGES += "${@bb.utils.contains('PACKAGECONFIG', 'google', 'ivx-google-system', '', d)}"
SYSTEMD_SERVICE:ivx-google-system = "${@bb.utils.contains('PACKAGECONFIG', 'google', 'ivx-google.service ivx-google.path', '', d)}"
INSANE_SKIP:${PN}-dbg += "libdir"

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
