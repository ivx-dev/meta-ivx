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
# gRPC alone. sherpa-onnx is linked in, for her second listener: her name at the head of a sentence said in one breath. Its library and the one
# ONNX runtime are nina-wake's; without the models of it on the unit (nina-wake-models, kws) the first listens alone.
# In both, because update_modules reads GO_INSTALL only and the compiler GOBUILDFLAGS; without grpc she has no panel and ends at once.
# pipewire: her microphone and voice are streams of PipeWire's library; without it she starts deaf.
NINA_TAGS = "-tags=grpc,pipewire"
GOBUILDFLAGS:append = " ${NINA_TAGS}"
# PipeWire's .pc file asks for this flag, and Go takes from a .pc file only the flags on its own list.
export CGO_CFLAGS_ALLOW = "-fno-strict-overflow"
GO_INSTALL = "${NINA_TAGS} ${GO_IMPORT}/cmd/nina-car-core ${GO_IMPORT}/cmd/nina-car-try ${GO_IMPORT}/cmd/nina-car-daynight"

SRC_URI = "git://github.com/ivx-dev/nina-car.git;protocol=https;branch=main;destsuffix=${@os.path.basename(d.getVar('S'))}/src/${NINA_REPO} \
           file://nina.json file://nina.conf file://nina.yaml \
           file://nina-daynight.json file://nina-daynight.scope file://nina-car-core.scope"
SRCREV = "${NINA_CAR}"
PV = "0.1+git"
# r1: her view is a child of her group (PLT-SUP step 2). r2: her port for the view's pages is open (day and night).
# r3: she hears day and night on the vehicle's Databroker, and nina-car-daynight says it there.
# r5: who else can stand in for her is a plugin of the marketplace, ivx-plugin-persona-NAME, found in her folder of plugins; the system brings none.
# r6: her second listener.
# r8: she reads the car on the board too: its conf gives her the Databroker.
# r10: she reads the switch of ivx-audio-capture.
PR = "r10"
require ${BPN}-licenses.inc
require ${BPN}-go-mods.inc
require recipes-nina/nina-car-rules/nina-car-rules-pins.inc

inherit go-mod go-mod-update-modules pkgconfig useradd ivx-rising ivx-notices

# The notices of every module that is linked into each program, from the module cache as it was built.
IVX_NOTICES_GO = "${PN}:${GO_IMPORT}/cmd/nina-car-core nina-car-try:${GO_IMPORT}/cmd/nina-car-try nina-car-daynight:${GO_IMPORT}/cmd/nina-car-daynight"
# Theia's Go module comes out of Theia's own sources, without a licence file, and OE's Go may keep none of its library.
IVX_NOTICES_GO_SAYS = "github.com/perotheia/theia/go=${COMMON_LICENSE_DIR}/Apache-2.0 std=${COMMON_LICENSE_DIR}/BSD-3-Clause"

# "1": a file for each program's log (meta-ivx-emu, theia-rig).
IVX_LOG_FILES ??= ""
# A limit for each file, as Theia 0.3.10 reads it behind the path: ";max=1M;keep=4".
IVX_LOG_LIMIT ??= ""
# "1": the line of a tool's call has its values too, never a place or a secret (nina-car ab80e81's -log-values). For a test unit alone.
NINA_LOG_VALUES ??= ""

# The car's KUKSA Databroker, host:port, its CA's file and the name in its certificate. Empty: this car has none, she hears no day and night,
# and there is no nina-car-daynight.
IVX_VEHICLE_BROKER ??= ""
IVX_VEHICLE_BROKER_CA ??= "/etc/kuksa-val/CA.pem"
IVX_VEHICLE_BROKER_NAME ??= "localhost"

DEPENDS = "metis-rt theia-node pipewire nina-wake"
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
    # sherpa-onnx's Go module has its libraries looked for in the module's own folder, here the build's. In the car they are where every library is.
    # Go unpacks a module when it first needs it, out of what was fetched: here before its line is mended.
    (cd ${S}/src/${GO_IMPORT} && ${GO} list -modcacherw -e -f '{{.Dir}}' github.com/k2-fsa/sherpa-onnx-go-linux)
    for one in ${S}/pkg/mod/github.com/k2-fsa/sherpa-onnx-go-linux@*/build_linux_*.go; do
        chmod u+w $(dirname $one) $one
        sed -i 's/ -Wl,-rpath,[^ ]*$//' $one
        ! grep -q rpath $one || bbfatal "$one still names a folder of the build"
    done
    # Go takes a module for unchangeable and keeps what it read of one, also when it unpacked it just now: it is to read the mended line.
    rm -rf ${B}/.cache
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
    # Day and night (ivx-docs IVX-HMI-DAY): a program that says it, in a group of its own so that its faults are not hers, and she hears it. What each
    # may on the Databroker is in its .scope, from which the image or the updater makes its token.
    if [ -n "${IVX_VEHICLE_BROKER}" ]; then
        sed -i 's|^\( *\)"TMPDIR": "/run/nina/tmp"$|\1"IVX_VEHICLE_BROKER": "@BROKER@",\n\1"IVX_VEHICLE_BROKER_CA": "@BROKER_CA@",\n\1"IVX_VEHICLE_BROKER_NAME": "@BROKER_NAME@",\n\1"IVX_VEHICLE_BROKER_TOKEN": "/etc/ivx/vehicle/nina-car-core.token",\n&|' \
            ${D}${nonarch_libdir}/theia/tree.d/nina.json
        [ "$(grep -c '"IVX_VEHICLE_BROKER' ${D}${nonarch_libdir}/theia/tree.d/nina.json)" = 4 ] || bbfatal "nina.json: no place for the Databroker"
        install -m 0644 ${UNPACKDIR}/nina-daynight.json ${D}${nonarch_libdir}/theia/tree.d/nina-daynight.json
        sed -i -e 's/@VERSION@/${PV}/' -e 's|@BROKER@|${IVX_VEHICLE_BROKER}|' -e 's|@BROKER_CA@|${IVX_VEHICLE_BROKER_CA}|' -e 's|@BROKER_NAME@|${IVX_VEHICLE_BROKER_NAME}|' \
            ${D}${nonarch_libdir}/theia/tree.d/nina.json ${D}${nonarch_libdir}/theia/tree.d/nina-daynight.json
        install -D -m 0644 ${UNPACKDIR}/nina-car-core.scope ${D}${sysconfdir}/ivx/vehicle/nina-car-core.scope
        install -m 0644 ${UNPACKDIR}/nina-daynight.scope ${D}${sysconfdir}/ivx/vehicle/nina-daynight.scope
    else
        rm ${D}${bindir}/nina-car-daynight
    fi
    # Her log and her view's in files of their own, each its user's (/var/log/ivx is theia-rig's).
    if [ "${IVX_LOG_FILES}" = 1 ]; then
        for one in core:nina view:nina.view; do
            sed -i "s,^\( *\)\"name\": \"nina_${one%%:*}\"\,\$,&\n\1\"logger\": \"file:/var/log/ivx/nina-${one%%:*}/nina-${one%%:*}.log${IVX_LOG_LIMIT}\"\,," ${D}${nonarch_libdir}/theia/tree.d/nina.json
            echo "d /var/log/ivx/nina-${one%%:*} 2750 ${one#*:} theia -" >> ${D}${nonarch_libdir}/tmpfiles.d/nina.conf
        done
        [ "$(grep -c '"logger"' ${D}${nonarch_libdir}/theia/tree.d/nina.json)" = 2 ] || bbfatal "nina.json: her two programs were not given their logs"
    fi
    if [ "${IVX_LOG_FILES}" = 1 ] && [ -n "${IVX_VEHICLE_BROKER}" ]; then
        sed -i 's,^\( *\)"name": "nina_daynight"\,$,&\n\1"logger": "file:/var/log/ivx/nina-daynight/nina-daynight.log${IVX_LOG_LIMIT}"\,,' ${D}${nonarch_libdir}/theia/tree.d/nina-daynight.json
        grep -q '"logger"' ${D}${nonarch_libdir}/theia/tree.d/nina-daynight.json || bbfatal "nina-daynight.json: no place for its log"
        echo "d /var/log/ivx/nina-daynight 2750 nina-daynight theia -" > ${D}${nonarch_libdir}/tmpfiles.d/nina-daynight.conf
    fi
    if [ "${NINA_LOG_VALUES}" = 1 ]; then
        sed -i 's,^\( *\)"-pages-group"\, "nina"\,$,&\n\1"-log-values"\,,' ${D}${nonarch_libdir}/theia/tree.d/nina.json
        grep -q '"-log-values"' ${D}${nonarch_libdir}/theia/tree.d/nina.json || bbfatal "nina.json: -log-values has no place"
    fi
    install -D -m 0644 ${UNPACKDIR}/nina.yaml ${D}${sysconfdir}/ivx/services.d/nina.yaml
}

# A question to her typed on a shell, for the emulator and the bench: in no product image.
PACKAGES =+ "nina-car-try nina-car-daynight"
SUMMARY:nina-car-daynight = "Whether it is day or night where the car is, said on the vehicle's Databroker"
FILES:nina-car-daynight = "${bindir}/nina-car-daynight ${nonarch_libdir}/theia/tree.d/nina-daynight.json ${nonarch_libdir}/tmpfiles.d/nina-daynight.conf \
                           ${sysconfdir}/ivx/vehicle/nina-daynight.scope"
FILES:nina-car-try = "${bindir}/nina-car-try"
RDEPENDS:nina-car-try = "${PN}"

# nina.view: her view alone, a user of its own in her group, for her panel's socket and the System UI's for her.
USERADD_PACKAGES = "${PN} ${@'nina-car-daynight' if d.getVar('IVX_VEHICLE_BROKER') else ''}"
USERADD_PARAM:nina-car-daynight = "--system --home-dir /nonexistent --no-create-home --shell ${base_sbindir}/nologin --user-group nina-daynight"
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
# What a board's nina.env may say to her core: 1, -barge-margin and -array-state (nina-car 05f044b or later). An older core
# ends at a flag it does not know, and she is dead: the configuration package that says them asks for this.
RPROVIDES:${PN} += "nina-mic-args (= 1)"
# The highest form of a plugin's nina/ that her core reads (nina-car core/carcore/port, Form): a package of a plugin whose
# tools.yaml is of form 4 or later asks for `nina-plugin-form >= 4` (classes-recipe/ivx-plugin-interface.bbclass, and the
# plugins' packaging/package.sh), so that a car whose Nina is older refuses it before anything is changed.
RPROVIDES:${PN} += "nina-plugin-form (= 4)"
# Her file of the tree reads ivx-audio-capture's switch.
RPROVIDES:${PN} += "ivx-audio-capture-core (= 1)"
