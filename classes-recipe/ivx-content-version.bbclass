# A package's version is a sum of what is in it, not the commit of its repository: 0.1+cSUM, SUM over its files (path, kind, rights,
# owner, bytes), its scripts and what it asks for. So a package that did not change is the same .rpm, byte for byte, whatever else
# changed in the repository, and an update brings only those that did (ivx-bundle compares them; theia and ivx-image, 26 December 2026).
#
# Who must run with exactly the build that he was made with says "NAME (= tied)" for its version. NAME's sum is its package's:
# IVX_TIES names them, and the recipe that has the package. The package itself provides "NAME (= tied)".
IVX_TIES = "ivx-base=ivx-system-ui=ivx-hmi ivx-nina-base=nina-car-core=nina-car-core"
PACKAGEFUNCS += "ivx_content_version"
# The other recipes' sums are read from their package data. IVX_TIED: which of the names this recipe asks another one for.
IVX_TIED ??= ""
do_package[depends] += "${@' '.join(t.split('=')[2] + ':do_packagedata' for t in d.getVar('IVX_TIES').split() if t.split('=')[0] in d.getVar('IVX_TIED').split())}"

def ivx_package_sum(d, package):
    import hashlib, os, stat
    root = os.path.join(d.getVar("PKGDEST"), package)
    sum = hashlib.sha256()
    def add(*parts):
        for p in parts:
            p = p if isinstance(p, bytes) else str(p).encode()
            sum.update(b"%d:" % len(p) + p)
    for here, folders, files in os.walk(root):
        folders.sort()
        for name in sorted(folders + files):
            path = os.path.join(here, name)
            s = os.lstat(path)
            add(os.path.relpath(path, root), s.st_mode, s.st_uid, s.st_gid)
            if stat.S_ISLNK(s.st_mode):
                add(os.readlink(path))
            elif stat.S_ISREG(s.st_mode):
                with open(path, "rb") as f:
                    add(hashlib.sha256(f.read()).digest())
    for var in ("RDEPENDS", "RRECOMMENDS", "RPROVIDES", "RCONFLICTS", "RREPLACES", "CONFFILES", "pkg_preinst", "pkg_postinst", "pkg_prerm", "pkg_postrm"):
        add(var, " ".join((d.getVar(var + ":" + package) or "").split()))
    return sum.hexdigest()[:12]

python ivx_content_version() {
    import oe.packagedata
    packages = d.getVar("PACKAGES").split()
    ties = [t.split("=") for t in d.getVar("IVX_TIES").split()]
    exact = " (= " + d.getVar("EXTENDPKGV") + ")"
    pv = d.getVar("PV").split("+")[0]
    def tied(name, value):
        for var in [v + ":" + p for p in packages for v in ("RDEPENDS", "RPROVIDES")]:
            d.setVar(var, (d.getVar(var) or "").replace(name + " (= tied)", name + " (= " + value + ")"))
    for name, package, recipe in ties:
        if package in packages or name not in d.getVar("IVX_TIED").split():
            continue
        data = oe.packagedata.read_pkgdatafile(d.expand("${WORKDIR_PKGDATA}/runtime/" + package))
        version = data.get("PKGV:" + package) or data.get("PKGV") or ""
        if "+c" not in version:
            bb.fatal("%s has no version by its contents: %r" % (package, version))
        tied(name, version.split("+c")[1])
    versions = {}
    # The one that others are tied to first: it is summed before it says its own sum.
    first = [t[1] for t in ties if t[1] in packages]
    for p in first + [p for p in packages if p not in first]:
        versions[p] = ivx_package_sum(d, p)
        for name in (t[0] for t in ties if t[1] == p):
            tied(name, versions[p])
    for p in packages:
        d.setVar("PKGV:" + p, pv + "+c" + versions[p])
        was = d.getVar("RDEPENDS:" + p) or ""
        if "(= tied)" in was:
            bb.fatal(p + " is tied to something without a sum: " + was)
        for q in packages:      # -dev and the like ask for the very build of their sibling
            was = was.replace(" " + q + exact, " " + q + " (= " + pv + "+c" + versions[q] + "-" + d.getVar("PKGR") + ")")
        d.setVar("RDEPENDS:" + p, was)
}
