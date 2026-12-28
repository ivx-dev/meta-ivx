SUMMARY = "Nina's core in the car"
DESCRIPTION = "nina-car-core: her dialogue, her rules' runtime, her panel on a Unix socket and her port to the \
car's plugins (Theia, TIPC 0xd0495305). A child of Theia's supervisor, in a group of its own with a user of its own: \
a plugin that keeps dying does not end her, and she is started again without end."
HOMEPAGE = "https://github.com/ivx-dev/nina-car"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://src/${NINA_REPO}/LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

# Go's name for her module; where it is fetched from is SRC_URI's.
NINA_REPO = "github.com/nina-ai-dev/nina-car"
GO_IMPORT = "${NINA_REPO}/core"
# gRPC alone, and no speech library linked in: she opens the one for her wake word herself (nina-wake).
# In both, because update_modules reads GO_INSTALL only and the compiler GOBUILDFLAGS; without grpc she has no panel and ends at once.
# pipewire: her microphone and voice are streams of PipeWire's library; without it she starts deaf.
NINA_TAGS = "-tags=grpc,nosherpa,pipewire"
GOBUILDFLAGS:append = " ${NINA_TAGS}"
# PipeWire's .pc file asks for this flag, and Go takes from a .pc file only the flags on its own list.
export CGO_CFLAGS_ALLOW = "-fno-strict-overflow"
GO_INSTALL = "${NINA_TAGS} ${GO_IMPORT}/cmd/nina-car-core ${GO_IMPORT}/cmd/nina-car-try"

SRC_URI = "git://github.com/ivx-dev/nina-car.git;protocol=https;branch=main;destsuffix=${@os.path.basename(d.getVar('S'))}/src/${NINA_REPO} \
           file://nina.json file://nina.conf file://nina.yaml"
SRCREV = "${NINA_CAR}"
PV = "0.1+git"
# r1: her view is a child of her group (PLT-SUP step 2). r2: her port for the view's pages is open (day and night).
PR = "r2"
require ${BPN}-licenses.inc
require ${BPN}-go-mods.inc
require recipes-nina/nina-car-rules/nina-car-rules-pins.inc

inherit go-mod go-mod-update-modules pkgconfig useradd ivx-rising

# "1": a file for each program's log (meta-ivx-emu, theia-rig).
IVX_LOG_FILES ??= ""
# A limit for each file, as Theia 0.3.10 reads it behind the path: ";max=1M;keep=4".
IVX_LOG_LIMIT ??= ""
# "1": the line of a tool's call has its values too, never a place or a secret (nina-car ab80e81's -log-values). For a test unit alone.
NINA_LOG_VALUES ??= ""

DEPENDS = "metis-rt theia-node pipewire"
# Go's own library is in the program: she is the only Go program with it.
GO_DYNLINK = ""
GO_LINKSHARED = ""

# An image was once built with rules of another ontology than hers: she did not start in it (25 December 2026).
do_configure:append() {
    # Theia's Go module out of the Theia that this image is built from, not as the zip that her go.mod names; nothing is fetched for it.
    # Her go.mod is changed in the work folder alone, with a relative path, which Go writes into the program.
    # nina-car-core-go-mods.inc has therefore no line for it: do_update_modules would write one again.
    rm -rf ${S}/src/${NINA_REPO}/theia-go
    cp -r ${STAGING_DATADIR}/theia/go ${S}/src/${NINA_REPO}/theia-go
    (cd ${S}/src/${GO_IMPORT} && ${GO} mod edit -replace github.com/perotheia/theia/go=../theia-go)
    pins=${S}/src/${NINA_REPO}/.github/workflows/ci.yml
    grep -q "PIN_CAR_PERSONALITY: ${NINA_CAR_PERSONALITY}$" $pins && grep -q "PIN_NARRATIVES: ${NINA_NARRATIVES}$" $pins ||
        bbfatal "nina-car-rules-pins.inc is not what nina-car ${SRCREV} was made with: $(grep -E 'PIN_(CAR_PERSONALITY|NARRATIVES)' $pins | tr '\n' ' ')"
}

do_install:append() {
    # Her program only: no Go sources in the image or its development package.
    rm -rf ${D}${libdir}/go
    # What Theia's supervisor starts (IVX-PLT-SUP). Her microphone and her voice she opens herself, through PipeWire: -audio and the name of a part
    # of hers. The board's is the configuration package's word (nina.env); without it the default microphone, with no echo reference.
    install -D -m 0644 ${UNPACKDIR}/nina.json ${D}${nonarch_libdir}/theia/tree.d/nina.json
    sed -i 's/@VERSION@/${PV}/' ${D}${nonarch_libdir}/theia/tree.d/nina.json
    install -D -m 0644 ${UNPACKDIR}/nina.conf ${D}${nonarch_libdir}/tmpfiles.d/nina.conf
    # Her log and her view's in files of their own, each its user's (/var/log/ivx is theia-rig's).
    if [ "${IVX_LOG_FILES}" = 1 ]; then
        for one in core:nina view:nina.view; do
            sed -i "s,^\( *\)\"name\": \"nina_${one%%:*}\"\,\$,&\n\1\"logger\": \"file:/var/log/ivx/nina-${one%%:*}/nina-${one%%:*}.log${IVX_LOG_LIMIT}\"\,," ${D}${nonarch_libdir}/theia/tree.d/nina.json
            echo "d /var/log/ivx/nina-${one%%:*} 2750 ${one#*:} theia -" >> ${D}${nonarch_libdir}/tmpfiles.d/nina.conf
        done
        [ "$(grep -c '"logger"' ${D}${nonarch_libdir}/theia/tree.d/nina.json)" = 2 ] || bbfatal "nina.json: her two programs were not given their logs"
    fi
    if [ "${NINA_LOG_VALUES}" = 1 ]; then
        sed -i 's,^\( *\)"-pages-group"\, "nina"\,$,&\n\1"-log-values"\,,' ${D}${nonarch_libdir}/theia/tree.d/nina.json
        grep -q '"-log-values"' ${D}${nonarch_libdir}/theia/tree.d/nina.json || bbfatal "nina.json: -log-values has no place"
    fi
    install -D -m 0644 ${UNPACKDIR}/nina.yaml ${D}${sysconfdir}/ivx/services.d/nina.yaml
}

# A question to her typed on a shell, for the emulator and the bench: in no product image.
PACKAGES =+ "nina-car-try"
FILES:nina-car-try = "${bindir}/nina-car-try"
RDEPENDS:nina-car-try = "${PN}"

# nina.view: her view alone, a user of its own in her group, for her panel's socket and the System UI's for her.
USERADD_PACKAGES = "${PN}"
USERADD_PARAM:${PN} = "--system --home-dir ${localstatedir}/lib/nina --no-create-home --shell ${base_sbindir}/nologin --user-group nina; \
                       --system --home-dir /nonexistent --no-create-home --shell ${base_sbindir}/nologin --user-group --groups nina nina.view"
# The applications' PipeWire socket is that group's.
GROUPADD_PARAM:${PN} = "--system pipewire"
GROUPMEMS_PARAM:${PN} = "--group pipewire --add nina"
FILES:${PN} += "${nonarch_libdir}/theia/tree.d/nina.json ${nonarch_libdir}/tmpfiles.d/nina.conf"
# nina.json starts her view too, which is that package's.
RDEPENDS:${PN} = "ivx-nina-view nina-car-rules nina-wake ca-certificates pipewire pipewire-tools"
RRECOMMENDS:${PN} += "nina-wake-models"
RPROVIDES:${PN} += "ivx-nina-base (= ${NINA_CAR})"
