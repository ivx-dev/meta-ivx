# The one commit of ivx-hmi that the image's programs and the plugin installer are built from.
# ivx's build-image puts its lock's commit in place of this SRCREV.
HOMEPAGE = "https://github.com/ivx-dev/ivx-hmi"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main"
SRCREV = "7887383d976d60caf301fefdfa906baf62fa9674"
PV = "0.1+git"
