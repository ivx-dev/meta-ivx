SUMMARY = "Artheia's generator: a node's C++ from its .art model"
DESCRIPTION = "On the build machine only. Its language server and MCP server are left out, \
and what only they need."
HOMEPAGE = "https://github.com/perotheia/artheia"
require theia-node-source.inc
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/perotheia/artheia.git;protocol=https;branch=main"
SRCREV = "${ARTHEIA_SRCREV}"
PV = "0.3.0+git"

inherit python_setuptools_build_meta native

DEPENDS += "python3-textx-native python3-jinja2-native python3-click-native python3-pyyaml-native"
