# `inherit ivx-rising`: a package built from git has a version that only goes up: 0.1+git1234+HASH, 1234 the commits its sources have.
# BitBake writes 0.1+git0+HASH without a server that counts, and rpm then orders two builds by their hashes: an update can be the older one.
# It counts on for as long as a recipe's sources stay on one branch each and no source goes; else PV or PE says the step.

def ivx_rising(pkgv, count):
    """the version pkgv with the number of commits where BitBake has none; as it was when it names no commit"""
    import re
    return re.sub(r"\+git(AUTOINC|0|@PRSERV_PV_AUTOINC@)?(?=\+[0-9a-f])", "+git%d" % count, pkgv, count=1)

def ivx_commits(d):
    """how many commits lead to those that the recipe is built from, all its git sources together"""
    import subprocess
    urls = [u for u in (d.getVar("SRC_URI") or "").split() if u.startswith(("git://", "gitsm://"))]
    if not urls:
        bb.fatal("ivx-rising: the version names a commit, and the recipe has no git source")
    fetch = bb.fetch2.Fetch(urls, d)
    total = 0
    # fetch.ud is BitBake's own store: it may hold the recipe's other sources too
    for ud in [fetch.ud[u] for u in urls]:
        # do_package runs under pseudo, for whom the download is another user's
        git = ["git", "-c", "safe.directory=*", "-C", ud.clonedir]
        for args in (["rev-parse", "--is-shallow-repository"], ["rev-list", "--count", ud.revision]):
            r = subprocess.run(git + args, capture_output=True, text=True)
            said = r.stdout.strip()
            if r.returncode or said == "true":
                bb.fatal("ivx-rising: the commits of %s cannot be counted in %s: %s" % (ud.revision, ud.clonedir, r.stderr.strip() or "it is a shallow clone"))
        total += int(said)
    return total

python populate_packages:prepend () {
    was = d.getVar("PKGV")
    now = ivx_rising(was, ivx_commits(d)) if "+git" in was else was
    if "+git" in was and now == was:
        bb.fatal("ivx-rising: no place for the number of commits in the version %s" % was)
    # A package that asks for just this version of another one of the recipe (EXTENDPKGV) asks for the one that it gets.
    for p in (d.getVar("PACKAGES") or "").split():
        asks = d.getVar("RDEPENDS:" + p) or ""
        if now != was and was in asks:
            d.setVar("RDEPENDS:" + p, asks.replace(was, now))
    d.setVar("PKGV", now)
}
