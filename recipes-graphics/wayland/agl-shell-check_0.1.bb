SUMMARY = "Checks agl_shell's app_geometry event on a running agl-compositor"
DESCRIPTION = "A test tool, in no image. It is the shell client itself: stop the System UI and \
restart agl-compositor first. agl-shell-check [VERSION]; with 11 it checks that an older client \
sees nothing new. Exit 0: every check passed."
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://agl-shell-check.c"
S = "${UNPACKDIR}"

DEPENDS = "wayland wayland-native wayland-protocols agl-compositor"
inherit pkgconfig

do_compile() {
    for xml in ${STAGING_DATADIR}/wayland-protocols/stable/xdg-shell/xdg-shell.xml \
               ${STAGING_DATADIR}/agl-compositor/protocols/agl-shell.xml; do
        name=$(basename $xml .xml)
        wayland-scanner client-header $xml $name-client-protocol.h
        wayland-scanner private-code $xml $name-protocol.c
    done
    ${CC} ${CFLAGS} -Wall -Wextra -I. -o agl-shell-check agl-shell-check.c \
        xdg-shell-protocol.c agl-shell-protocol.c ${LDFLAGS} -lwayland-client
}

do_install() {
    install -D -m0755 agl-shell-check ${D}${bindir}/agl-shell-check
}
