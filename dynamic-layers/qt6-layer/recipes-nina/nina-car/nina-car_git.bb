SUMMARY = "Nina's view in the car"
DESCRIPTION = "nina-car: her face and her conversation in a window of her own, which the IVX System UI starts and \
places (contract ivx.persona/1). It talks to her core on the core's Unix socket."
HOMEPAGE = "https://github.com/nina-ai-dev/nina-car"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/nina-ai-dev/nina-car.git;protocol=https;branch=main \
           file://10-nina.conf"
SRCREV = "4aff57ff7f0f1463178c0548bd19f429f34850a6"
PV = "0.1+git"

inherit qt6-cmake

OECMAKE_SOURCEPATH = "${S}/qt"
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native qtshadertools qtshadertools-native \
           qtsvg qtgrpc qtgrpc-native protobuf-native"
EXTRA_OECMAKE += "-DNINA_QT_CAR=ON -DBUILD_TESTING=OFF -DNINA_QML_DIR=${QT6_INSTALL_QMLDIR} \
                  -DNINA_IVX_GRPC=unix:/run/nina/core.sock"

# Two paths of the build are compiled in as a developer's defaults: the installed place instead.
do_configure:prepend() {
    sed -i -e '/target_compile_definitions(ninaview PUBLIC NINA_ASSETS_DIR=/s|"\${NINA_ASSETS_DIR}"|"${datadir}/nina/www"|' \
           -e '/^  NINA_PROTO=/s|"[^"]*"|"panel.proto"|' ${S}/qt/CMakeLists.txt
}
do_configure:append() {
    # Built without it she shows only a faked panel.
    grep -q '^Qt6Grpc_DIR:PATH=/' ${B}/CMakeCache.txt || bbfatal "QtGrpc was not found: her view would not reach her core"
}

do_install:append() {
    # The System UI starts her, and may open her core's socket: only where she is installed.
    install -D -m 0644 ${UNPACKDIR}/10-nina.conf ${D}${systemd_system_unitdir}/ivx-system-ui.service.d/10-nina.conf
}

FILES:${PN} += "${QT6_INSTALL_QMLDIR}/Nina ${datadir}/nina ${datadir}/ivx/components ${systemd_system_unitdir}"
# libninaview.so stands beside its QML plugin; it is no development file.
FILES_SOLIBSDEV = ""
INSANE_SKIP:${PN} += "dev-so"
RDEPENDS:${PN} = "nina-car-core ivx-system-ui qtdeclarative-qmlplugins qtsvg-plugins qtwayland"
