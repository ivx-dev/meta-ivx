# `inherit ivx-notices`: every package of the recipe that has anything carries its licences and notices in
# ${datadir}/licenses/PACKAGE. A package of a bundle comes to a car without the image's licence folder, so it brings its own.
#
# The files are the recipe's own LIC_FILES_CHKSUM (with the NOTICE and THIRD_PARTY files beside each) and IVX_NOTICE_FILES.
# A Go recipe says its programs in IVX_NOTICES_GO, words PACKAGE:IMPORT-PATH: that package gets the notices of every
# module that is linked into that program, out of the module cache, as it was built (scripts/ivx-notices).
#
# Not a plugin's package (ivx-plugin-NAME): the car's installer takes files in the plugin's own folders alone, and
# ivx-hmi's plugins/plugin.cmake lays them there.

IVX_NOTICE_FILES ??= ""
IVX_NOTICES_GO ??= ""
# MODULE=FILE for a linked module that has no licence file of its own.
IVX_NOTICES_GO_SAYS ??= ""
IVX_NOTICES_DIR = "${WORKDIR}/ivx-notices"
IVX_NOTICES_TOOL = "${IVX_LAYERDIR}/scripts/ivx-notices"

def ivx_notice_files(d):
    """the licence files that the recipe's LIC_FILES_CHKSUM names, without those of Go's modules (IVX_NOTICES_GO has them)"""
    import os
    found = []
    for url in (d.getVar("LIC_FILES_CHKSUM") or "").split():
        path = url[len("file://"):].split(";")[0]
        if path.startswith("pkg/mod/"):
            continue
        path = os.path.normpath(os.path.join(d.getVar("S"), path))
        if path not in found:
            found.append(path)
    return " ".join(found + (d.getVar("IVX_NOTICE_FILES") or "").split())

def ivx_notice_package(d, package):
    pn = d.getVar("PN")
    parts = ("-dbg", "-dev", "-src", "-staticdev", "-doc", "-locale")
    plugin = package.startswith("ivx-plugin-") and package != "ivx-plugin-tool"  # the installer itself is none
    return not plugin and package not in [pn + part for part in parts]

IVX_NOTICE_PACKAGES = "${@' '.join(p for p in d.getVar('PACKAGES').split() if ivx_notice_package(d, p))}"

ivx_notices_collect() {
    rm -rf ${IVX_NOTICES_DIR}
    for package in ${IVX_NOTICE_PACKAGES}; do
        ${IVX_NOTICES_TOOL} files ${IVX_NOTICES_DIR}/$package ${@ivx_notice_files(d)}
    done
    for one in ${IVX_NOTICES_GO}; do
        # a program of a package that this build leaves out has nothing to carry
        [ -d ${IVX_NOTICES_DIR}/${one%%:*} ] || continue
        (cd ${S}/src/${GO_IMPORT} && ${GO} list ${GOBUILDFLAGS} -deps -json ${one#*:}) > ${WORKDIR}/ivx-notices.json
        ${IVX_NOTICES_TOOL} go ${IVX_NOTICES_DIR}/${one%%:*} --goroot "$(${GO} env GOROOT)" \
            ${@' '.join('--says ' + w for w in d.getVar('IVX_NOTICES_GO_SAYS').split())} < ${WORKDIR}/ivx-notices.json
    done
}
do_install[postfuncs] += "ivx_notices_collect"
do_install[file-checksums] += "${IVX_NOTICES_TOOL}:True"

# After the split: a package that has nothing stays unmade.
PACKAGESPLITFUNCS:append = " ivx_notices_lay"
python ivx_notices_lay() {
    import os, shutil
    for package in d.getVar("IVX_NOTICE_PACKAGES").split():
        there = os.path.join(d.getVar("PKGDEST"), package)
        ours = os.path.join(d.getVar("IVX_NOTICES_DIR"), package)
        if not os.path.isdir(ours) or not os.path.isdir(there) or not any(files for _, _, files in os.walk(there)):
            continue
        # rpm takes its files from PKGD and only their list from the split: both have them
        for root in (there, d.getVar("PKGD")):
            shutil.copytree(ours, root + d.getVar("datadir") + "/licenses/" + package, dirs_exist_ok=True)
}
