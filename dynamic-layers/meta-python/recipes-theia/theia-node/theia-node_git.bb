SUMMARY = "Theia's runtime for a node: static library, headers and a CMake package"
DESCRIPTION = "What a program or a plugin's view needs to be a Theia node, compiled by the image's own \
compiler from Theia's sources. Nothing of it is a file of the image: it is linked in. \
find_package(TheiaNode) gives theia::runtime, theia::node_library for a program that loads \
view nodes, theia::view_node for such a view, theia::tombstone, and the functions that call Artheia and nanopb."
HOMEPAGE = "https://github.com/perotheia/theia"
require theia-node-source.inc
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/perotheia/theia.git;protocol=https;branch=main \
           file://CMakeLists.txt file://TheiaNodeConfig.cmake"
SRCREV = "${THEIA_SRCREV}"
PV = "0.3.2+git"

# python3native: nanopb's generator runs with the Python whose protobuf it has.
inherit cmake python3native

DEPENDS = "nanopb-runtime nanopb-generator-native protobuf-native"
OECMAKE_SOURCEPATH = "${UNPACKDIR}"
EXTRA_OECMAKE = "-DTHEIA=${S}"

# The id of the runtime's headers, as this compiler's nanopb makes them (Theia's own golden is of its Bazel build, another number). A program
# refuses a view built with another one: when it moves, every plugin that is installed or released is refused by the next System UI, so it
# moves only on purpose, with every plugin built and released anew before that System UI goes to a car.
THEIA_HEADERS_ID = "42ef2c9cfac9c13d"
do_compile:append() {
    id=$(sed -n 's/^#define THEIA_RUNTIME_HEADERS_ID "\(.*\)"$/\1/p' ${B}/theia_runtime_headers_id.hh)
    [ "$id" = "${THEIA_HEADERS_ID}" ] || bbfatal "the runtime's headers have the id '$id', not ${THEIA_HEADERS_ID}: with it the System UI refuses every plugin view built before. If that is meant, change THEIA_HEADERS_ID and release every plugin first."
}

# Static only.
ALLOW_EMPTY:${PN} = "1"
# Theia's Go module, as it stands in the same tree, for a Go program that is a node (nina-car-core).
do_install:append() {
    install -d ${D}${datadir}/theia
    cp -r --no-preserve=ownership ${S}/go ${D}${datadir}/theia/go
}
FILES:${PN}-dev += "${libdir}/cmake ${datadir}/theia"
