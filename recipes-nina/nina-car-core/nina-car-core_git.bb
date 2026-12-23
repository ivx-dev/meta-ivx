SUMMARY = "Nina's core in the car"
DESCRIPTION = "nina-car-core: her dialogue, her rules' runtime, her panel on a Unix socket and her port to the \
car's plugins (Theia, TIPC 0xd0495305). A unit of its own and no child of Theia's supervisor: a plugin \
that keeps dying, or the supervisor's restart, does not end her."
HOMEPAGE = "https://github.com/nina-ai-dev/nina-car"
LICENSE = "Apache-2.0 & MIT"
LIC_FILES_CHKSUM = "file://src/${NINA_REPO}/LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

NINA_REPO = "github.com/nina-ai-dev/nina-car"
GO_IMPORT = "${NINA_REPO}/core"
# gRPC alone, as her CI builds her for the car: without the tag she has no panel and ends at
# once. In both, because update_modules reads GO_INSTALL only and the compiler GOBUILDFLAGS.
GOBUILDFLAGS:append = " -tags=grpc"
GO_INSTALL = "-tags=grpc ${GO_IMPORT}/cmd/nina-car-core"

SRC_URI = "git://${NINA_REPO}.git;protocol=https;branch=main;destsuffix=${@os.path.basename(d.getVar('S'))}/src/${NINA_REPO} \
           file://nina-car-core.service"
SRCREV = "e211d87b2b5ebbd4f2c49564f587865c63872075"
PV = "0.1+git"
require ${BPN}-licenses.inc
require ${BPN}-go-mods.inc

inherit go-mod go-mod-update-modules systemd useradd

DEPENDS = "metis-rt patchelf-native"
# Go's own library is in the program: she is the only Go program with it.
GO_DYNLINK = ""
GO_LINKSHARED = ""

# Her speech (wake word, voice activity) links two libraries that the Go module
# sherpa-onnx-go-linux brings ready-made: sherpa-onnx (Apache-2.0) and ONNX Runtime (MIT).
# They are not built here; the module's checksum pins them.
SPEECH = "${GOMODCACHE}/github.com/k2-fsa/sherpa-onnx-go-linux@v1.13.6/lib/${TARGET_ARCH}-unknown-linux-gnu"
PRIVATE_LIBS = "libsherpa-onnx-c-api.so libonnxruntime.so"
# One of them needs the other by a versioned name that no package manager finds, private as
# they are: no generated file dependencies, or dnf refuses her when the image is put together.
SKIP_FILEDEPS:${PN} = "1"
INSANE_SKIP:${PN} += "already-stripped file-rdeps"

do_install:append() {
    # Her program only: no Go sources in the image or its development package.
    rm -rf ${D}${libdir}/go
    install -d ${D}${libdir}/nina
    install -m 0755 ${SPEECH}/libsherpa-onnx-c-api.so ${SPEECH}/libonnxruntime.so ${D}${libdir}/nina/
    patchelf --set-rpath ${libdir}/nina ${D}${bindir}/nina-car-core
    install -D -m 0644 ${UNPACKDIR}/nina-car-core.service ${D}${systemd_system_unitdir}/nina-car-core.service
}

USERADD_PACKAGES = "${PN}"
USERADD_PARAM:${PN} = "--system --home-dir ${localstatedir}/lib/nina --no-create-home --shell ${base_sbindir}/nologin --user-group nina"
SYSTEMD_SERVICE:${PN} = "nina-car-core.service"
RDEPENDS:${PN} = "nina-car-rules ca-certificates"
FILES:${PN} += "${libdir}/nina"
