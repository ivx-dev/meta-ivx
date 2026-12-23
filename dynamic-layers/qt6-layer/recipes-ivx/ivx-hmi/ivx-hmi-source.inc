# The one commit of ivx-hmi that the image's programs and the plugin installer are built from.
# ivx's build-image puts its lock's commit in place of this SRCREV.
HOMEPAGE = "https://github.com/ivx-dev/ivx-hmi"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main"
SRCREV = "44e8b30d72676ba2486031ff0272f94ebdceb29a"
PV = "0.1+git"
