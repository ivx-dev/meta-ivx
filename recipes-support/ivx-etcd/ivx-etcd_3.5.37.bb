SUMMARY = "etcd (official release binaries), one local node for Theia's PER"
DESCRIPTION = "The etcd release binaries, unchanged, and one \
systemd unit running a single member on localhost only. meta-oe's etcd \
recipe is skipped in this release (its Go build fetches modules during \
do_compile). systemd is etcd's lifecycle owner (IVX-PLT-002 §3); only \
Theia's PER talks to it (PLT-002 §5.1)."
HOMEPAGE = "https://etcd.io"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

# etcd's own name for the architecture: the boards are arm64, the emulator amd64.
ETCD_ARCH = "unsupported"
ETCD_ARCH:aarch64 = "arm64"
ETCD_ARCH:x86-64 = "amd64"

SRC_URI = "https://github.com/etcd-io/etcd/releases/download/v${PV}/etcd-v${PV}-linux-${ETCD_ARCH}.tar.gz;name=${ETCD_ARCH} \
           file://ivx-etcd.conf \
           file://etcd.service"
SRC_URI[amd64.sha256sum] = "0efac60d0d5546b1745a52856fd7d3317b1485a2b5f4abbed0f45a2d39cd8974"
SRC_URI[arm64.sha256sum] = "36cb9db788a32623dcdd2695d2f69eed46ea308907e00d37fe057710bf841aa0"
S = "${UNPACKDIR}/etcd-v${PV}-linux-${ETCD_ARCH}"

COMPATIBLE_HOST = "(aarch64|x86_64).*-linux"

inherit systemd

SYSTEMD_SERVICE:${PN} = "etcd.service"

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    install -d ${D}${bindir}
    install -m 0755 ${S}/etcd ${S}/etcdctl ${S}/etcdutl ${D}${bindir}/
    install -D -m 0644 ${UNPACKDIR}/ivx-etcd.conf ${D}${sysconfdir}/etcd.d/ivx-etcd.conf
    install -D -m 0644 ${UNPACKDIR}/etcd.service ${D}${systemd_system_unitdir}/etcd.service
}

RPROVIDES:${PN} = "etcd"
RCONFLICTS:${PN} = "etcd"

# Statically linked Go release binaries, taken as they are.
INHIBIT_PACKAGE_STRIP = "1"
INHIBIT_PACKAGE_DEBUG_SPLIT = "1"
INSANE_SKIP:${PN} = "already-stripped ldflags"
