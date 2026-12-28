# What a plugin that was built apart is built on, as one number: plugins/INTERFACE of ivx-hmi (its scripts/plugin-interface says what is in
# it). The System UI provides `ivx-plugin-interface (= NUMBER)`, and a plugin asks for the number that it was built with. So a plugin is
# released alone, also for a System UI of another commit, as long as what crosses between the two is the same.
#
# The file is there only after the fetch, and BitBake orders the build before it: so the recipe says the bare name, and the number takes its
# place when the packages are made.
IVX_INTERFACE_FILE ?= "${UNPACKDIR}/hmi/plugins/INTERFACE"

# The keys of a plugin's plugin.yaml that came after the interface had its number: IVI Core refuses a manifest with a key it does not know,
# and the number does not say which it knows. So the System UI provides `ivx-plugin-key(KEY)` for each, read from IVI Core's own list of the
# keys under `system`, and a plugin's package asks for those that it uses: an older car refuses the package before anything is changed.
# services, folders and memory_mb are as old as the number, and go without.
IVX_MANIFEST_READER ?= "${S}/ivi-core/Plugin.cpp"

def ivx_manifest_keys(text):
    """the keys under `system` in IVI Core's reader, without the oldest three; None when its list is not found, or is not one"""
    import re
    # IVI Core's systemKeys() (ivx-hmi 2026-12-28 and later), or the list where the reader takes the section (before)
    lists = re.findall(r'QStringList\s+systemKeys\(\)\s*\{\s*return\s*\{([^{}]*)\}\s*;\s*\}', text) + \
        re.findall(r'object\(\s*root\["system"\]\s*,\s*"system"\s*,\s*\{([^{}]*)\}\s*\)', text)
    if len(lists) != 1 or not re.fullmatch(r'\s*"[a-z][a-z0-9_]*"(\s*,\s*"[a-z][a-z0-9_]*")*\s*', lists[0]):
        return None
    keys = re.findall(r'"([a-z0-9_]+)"', lists[0])
    first = {"services", "folders", "memory_mb"}
    return sorted("system." + key for key in set(keys) - first) if first <= set(keys) else None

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
    if "ivx-system-ui" in d.getVar("PACKAGES").split():
        reader = d.getVar("IVX_MANIFEST_READER")
        try:
            with open(reader) as f:
                keys = ivx_manifest_keys(f.read())
        except OSError as e:
            bb.fatal("%s: %s. IVX_MANIFEST_READER names IVI Core's reader of plugin.yaml." % (reader, e.strerror))
        if keys is None:
            bb.fatal("%s: its list of the keys under `system` is not found, so what this System UI knows can not be said" % reader)
        for key in keys:
            d.appendVar("RPROVIDES:ivx-system-ui", " ivx-plugin-key(%s)" % key)
}
