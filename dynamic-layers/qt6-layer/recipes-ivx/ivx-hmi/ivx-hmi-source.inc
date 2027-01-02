# The one commit of ivx-hmi that the image's programs and the plugin installer are built from.
# ivx's build-image puts its lock's commit in place of this SRCREV.
HOMEPAGE = "https://github.com/ivx-dev/ivx-hmi"
# MIT: Solarized's palette (NOTICE), and nlohmann/json in the programs.
LICENSE = "Apache-2.0 & MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main"
SRCREV = "1c08bb535f2ecb546c69858927097ad3748cdf00"
PV = "0.1+git"
