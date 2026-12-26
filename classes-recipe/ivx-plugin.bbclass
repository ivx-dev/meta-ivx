# A plugin's package outside ivx-hmi: `inherit ivx-plugin`. It runs with every System UI that has the plugin interface it was built with, and
# with no other: the package manager refuses the rest, in both directions. IVX_INTERFACE_FILE says where the recipe has the
# ivx-hmi that it builds with, if not in ${UNPACKDIR}/hmi. Never the image's: another number than what is inside would be no check.
inherit ivx-plugin-interface
RDEPENDS:${PN}:append = " ivx-plugin-interface"
