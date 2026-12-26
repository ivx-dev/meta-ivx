# What a plugin that was built apart is built on, as one number: plugins/INTERFACE of ivx-hmi (its scripts/plugin-interface says what is in
# it). The System UI provides `ivx-plugin-interface (= NUMBER)`, and a plugin asks for the number that it was built with. So a plugin is
# released alone, also for a System UI of another commit, as long as what crosses between the two is the same.
#
# The file is there only after the fetch, and BitBake orders the build before it: so the recipe says the bare name, and the number takes its
# place when the packages are made.
IVX_INTERFACE_FILE ?= "${UNPACKDIR}/hmi/plugins/INTERFACE"

python populate_packages:prepend () {
    import re

    file = d.getVar("IVX_INTERFACE_FILE")
    try:
        with open(file) as f:
            number = f.read().strip()
    except OSError as e:
        bb.fatal("%s: %s. IVX_INTERFACE_FILE names plugins/INTERFACE of the ivx-hmi that this is built with." % (file, e.strerror))
    if not re.fullmatch("[0-9a-f]{16}", number):
        bb.fatal("%s is not the number of a plugin interface" % file)
    for package in d.getVar("PACKAGES").split():
        for kind in ("RPROVIDES", "RDEPENDS"):
            said = bb.utils.explode_dep_versions2(d.getVar("%s:%s" % (kind, package)) or "")
            if "ivx-plugin-interface" in said:
                said["ivx-plugin-interface"] = ["= " + number]
                d.setVar("%s:%s" % (kind, package), bb.utils.join_deps(said, commasep=False))
}
