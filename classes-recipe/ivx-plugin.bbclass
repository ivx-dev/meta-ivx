# A plugin's package runs with the base that it was built against and with no other: it requires exactly that build of the
# System UI (ivx-hmi's commit). So a new base alone is refused by the package manager while an old plugin is installed, and
# an old plugin is refused on a new base. All of them together pass (the owner, 25 December 2026: they come as one bundle).
#
# For a recipe outside ivx-hmi: `inherit ivx-plugin`; SRCREV_hmi is the image's own commit of ivx-hmi, as its view needs anyway.
IVX_BASE_BUILD ?= "${SRCREV_hmi}"
RDEPENDS:${PN}:append = " ivx-base (= ${IVX_BASE_BUILD})"
