# 1.2 writes a curve's numbers into a public key and a certificate request where the token names the curve; Go, and so the update
# server, refuses such a key. To be dropped with a version that has it (theia, 26 December 2026).
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://0001-ec-hand-on-a-named-curve-by-its-name.patch"
