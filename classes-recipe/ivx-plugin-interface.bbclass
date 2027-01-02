# What a plugin that was built apart is built on, as one number: plugins/INTERFACE of ivx-hmi (its scripts/plugin-interface says what is in
# it). The System UI provides `ivx-plugin-interface (= NUMBER)`, and a plugin asks for the number that it was built with. So a plugin is
# released alone, also for a System UI of another commit, as long as what crosses between the two is the same.
#
# The file is there only after the fetch, and BitBake orders the build before it: so the recipe says the bare name, and the number takes its
# place when the packages are made.
IVX_INTERFACE_FILE ?= "${UNPACKDIR}/hmi/plugins/INTERFACE"
inherit ivx-rising

# The keys of a plugin's plugin.yaml that came after the interface had its number: IVI Core refuses a manifest with a key it does not know,
# and the number does not say which it knows. So the System UI provides `ivx-plugin-key(KEY)` for each, read from IVI Core's own list of the
# keys under `system`, and a plugin's package asks for those that it uses: an older car refuses the package before anything is changed.
# services, folders and memory_mb are as old as the number, and go without.
IVX_MANIFEST_READER ?= "${S}/ivi-core/Plugin.cpp"

# "1": a file for each program's log (meta-ivx-emu, theia-rig), a plugin's that Theia's supervisor starts among them (ivx-hmi plugins/tree.cmake). IVX_LOG_LIMIT
# is its limit, as Theia 0.3.10 reads it behind the path: ";max=1M;keep=4".
IVX_LOG_FILES ??= ""
IVX_LOG_LIMIT ??= ""
EXTRA_OECMAKE:append = "${@" -DIVX_PLUGIN_LOG=/var/log/ivx '-DIVX_PLUGIN_LOG_LIMIT=%s'" % d.getVar('IVX_LOG_LIMIT') if d.getVar('IVX_LOG_FILES') == '1' else ''}"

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

def ivx_plugin_keys(text):
    """the same for a plugin: the keys under `system` in its plugin.yaml, without the oldest three; None when that section is not
    written as every plugin's is, a key to a line. (No YAML reader here: a building machine need not have one.)"""
    import re
    keys, inside = [], False
    for line in text.splitlines():
        if re.match(r"\s*(#|$)", line):
            continue
        if not line[0].isspace():
            inside = re.match(r"[\"']?system\b", line) is not None
            if inside and not re.fullmatch(r"system:\s*(#.*)?", line):
                return None
        elif inside:
            depth = len(line) - len(line.lstrip(" "))
            first = depth if not keys else first
            if depth > first:
                continue
            key = re.match(r" +([a-z][a-z0-9_]*):(\s|$)", line)
            if depth < first or not key:
                return None
            keys.append(key[1])
    return sorted("system." + key for key in set(keys) - {"services", "folders", "memory_mb"})

def ivx_plugin_version(text, pkgv, pkgr):
    """a plugin's package has the version of its plugin.yaml, and the commits it was built from in its release: (version, release).
    With a commit in the version rpm orders two builds by their hashes, and an update can be the older one. None: no such version."""
    import re
    said = re.findall(r"^version:\s*([\"']?)([0-9]+\.[0-9]+\.[0-9]+)\1\s*(?:#.*)?$", text, re.M)
    if len(said) != 1:
        return None
    commits = re.search(r"\+git[^+]*\+([0-9a-f_]+)$", pkgv)
    return said[0][1], pkgr + (".g" + commits[1] if commits else "")

def ivx_nina_form(text):
    """the form a plugin's nina/tools.yaml says it is written in, when it is one that her core must be asked for (4 or later), else None"""
    import re
    said = re.search(r"^form: *([0-9]+)", text, re.M)
    return int(said[1]) if said and int(said[1]) >= 4 else None

def ivx_plugin_rights(plugin, scopes):
    """the rights on the vehicle that a plugin is built with, as one word. scopes: {file name: its text}. Order and '#' comments do not
    count, as the updater reads the lists; a right more or less is another word."""
    import hashlib
    lists = {name: sorted({word for line in text.splitlines() for word in line.split("#")[0].split()}) for name, text in scopes.items()}
    said = "".join("%s\n%s" % (name, "".join(" %s\n" % word for word in words)) for name, words in sorted(lists.items()))
    return "ivx-plugin-rights(%s.%s)" % (plugin, hashlib.sha256(said.encode()).hexdigest()[:16])

def ivx_scopes(folder, files):
    """{name: text} of the lists of rights in folder that a package with FILES files has"""
    import fnmatch, glob, os
    found = {}
    for path in sorted(glob.glob(folder + "/etc/ivx/vehicle/*.scope")):
        if any(fnmatch.fnmatchcase(path[len(folder):], one) or path[len(folder):].startswith(one.rstrip("/") + "/") for one in files):
            with open(path) as f:
                found[os.path.basename(path)] = f.read()
    return found

python populate_packages:prepend () {
    import re
    import glob, os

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
    # What each plugin's manifest uses, its package asks for.
    for manifest in glob.glob(d.expand("${D}${datadir}/ivx/plugins/*/plugin.yaml")):
        package = "ivx-plugin-" + os.path.basename(os.path.dirname(manifest)).replace("_", "-")
        with open(manifest) as f:
            text = f.read()
        if package not in d.getVar("PACKAGES").split():
            bb.fatal("%s has no package %s, which would say its version and what it asks of a car" % (manifest, package))
        its = ivx_plugin_version(text, d.getVar("PKGV"), d.getVar("PKGR"))
        if its is None:
            bb.fatal("%s: it needs one line `version: N.N.N`, which is its package's version too" % manifest)
        only = "" if package == d.getVar("PN") else ":" + package     # a recipe's own package: its -dev and -dbg go with it
        d.setVar("PKGV" + only, its[0])
        d.setVar("PKGR" + only, its[1])
        keys = ivx_plugin_keys(text)
        if keys is None:
            bb.fatal("%s: its section `system` can not be read, a key to a line, so what it asks of a car can not be said" % manifest)
        for key in keys:
            d.appendVar("RDEPENDS:" + package, " ivx-plugin-key(%s)" % key)
        # Her part of it, when it is of a form that an older Nina does not read (nina-car-core provides the one that she reads).
        tools = os.path.join(os.path.dirname(manifest), "nina", "tools.yaml")
        if os.path.exists(tools):
            with open(tools) as f:
                form = ivx_nina_form(f.read())
            if form:
                d.appendVar("RDEPENDS:" + package, " nina-plugin-form (>= %d)" % form)
        # Its rights on the vehicle are in ivx-NAME-system, which only a bundle brings. The plugin comes from the depot too: so it asks for just
        # those that it was built with, and a car with others refuses it before anything is changed. What it may set is a package that a car
        # may be without (ivx-NAME-system-set), and is not in the word.
        name = package[len("ivx-plugin-"):]
        system = "ivx-%s-system" % name
        if system in d.getVar("PACKAGES").split():
            scopes = ivx_scopes(d.getVar("D"), (d.getVar("FILES:" + system) or "").split())
            if scopes:
                rights = ivx_plugin_rights(name, scopes)
                d.appendVar("RPROVIDES:" + system, " " + rights)
                d.appendVar("RDEPENDS:" + package, " " + rights)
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
