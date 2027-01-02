SUMMARY = "Nina's view in the car"
DESCRIPTION = "ivx-hmi's nina-qt: her face and her conversation in a window of her own, which Theia's supervisor starts \
in her group and the IVX System UI places (contract ivx.persona/1). It talks to her core on the core's Unix socket."
PR = "r1"
require ivx-hmi-source.inc

SRC_URI += "file://10-nina.conf"

inherit qt6-cmake ivx-rising ivx-notices

OECMAKE_SOURCEPATH = "${S}/nina-qt/qt"
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native qtshadertools qtshadertools-native \
           qtsvg qtgrpc qtgrpc-native protobuf-native \
           theia-node artheia-native nanopb-generator-native nanopb-runtime"
EXTRA_OECMAKE += "-DNINA_QT_CAR=ON -DBUILD_TESTING=OFF -DNINA_QML_DIR=${QT6_INSTALL_QMLDIR} \
                  -DNINA_IVX_GRPC=unix:/run/nina/core.sock \
                  -DNINA_IVX_ATTACH=/run/ivx-ui/persona.sock"

# Two paths of the build are compiled in as a developer's defaults: the installed place instead.
do_configure:prepend() {
    sed -i -e '/target_compile_definitions(ninaview PUBLIC NINA_ASSETS_DIR=/s|"\${NINA_ASSETS_DIR}"|"${datadir}/nina/www"|' \
           -e '/^  NINA_PROTO=/s|"[^"]*"|"panel.proto"|' ${S}/nina-qt/qt/CMakeLists.txt
    grep -q 'NINA_ASSETS_DIR="${datadir}/nina/www"' ${S}/nina-qt/qt/CMakeLists.txt || bbfatal "her pictures' installed place is not in the build"
}
do_configure:append() {
    # Built without it she shows only a faked panel.
    grep -q '^Qt6Grpc_DIR:PATH=/' ${B}/CMakeCache.txt || bbfatal "QtGrpc was not found: her view would not reach her core"
    # And without Theia's runtime her log goes nowhere that anybody reads, and nothing says so.
    grep -q '^TheiaNode_DIR:PATH=/' ${B}/CMakeCache.txt || bbfatal "TheiaNode was not found: her view would not log through Theia's logger"
}

do_install:append() {
    # The System UI waits for her view and places it: only where she is installed.
    install -D -m 0644 ${UNPACKDIR}/10-nina.conf ${D}${systemd_system_unitdir}/ivx-system-ui.service.d/10-nina.conf
}

FILES:${PN} += "${QT6_INSTALL_QMLDIR}/Nina ${datadir}/nina ${datadir}/ivx/components ${systemd_system_unitdir}"
# libninaview.so stands beside its QML plugin; it is no development file.
FILES_SOLIBSDEV = ""
INSANE_SKIP:${PN} += "dev-so"
RDEPENDS:${PN} = "nina-car-core ivx-system-ui qtdeclarative-qmlplugins qtsvg-plugins qtwayland"

# Until 25 December 2026 the package was nina-car, built from that repository's qt/.
RPROVIDES:${PN} = "nina-car"
RREPLACES:${PN} = "nina-car"
RCONFLICTS:${PN} = "nina-car"
