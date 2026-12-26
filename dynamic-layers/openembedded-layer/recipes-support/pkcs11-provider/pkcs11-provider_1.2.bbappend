# Only the writing of a key's public half is changed: the curve by its name, not its numbers, which Go and so the update server refuse.
# The provider's own commit 3deadf97; it is in 1.3.0, so this file goes with 1.2.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://3deadf97-export-named-curve.patch"
