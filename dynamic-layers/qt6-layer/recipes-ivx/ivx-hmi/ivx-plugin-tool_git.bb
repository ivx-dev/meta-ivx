SUMMARY = "ivx-plugin, the plugin installer of development images"
DESCRIPTION = "Installs a plugin from a listing named by commit (IVX-HMI 19.1). Only an image with \
IVX_PLUGIN_INSTALL = "1" has it. Every image's build runs its check, as a program of the build machine."
PR = "r1"
require ivx-hmi-source.inc

inherit qt6-cmake pkgconfig ivx-rising ivx-notices

# ivi-core, which it shares, asks for Qt Quick; the program links Core and Network only.
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native libyaml"
OECMAKE_SOURCEPATH = "${S}/plugin-tool"

# For ivx_plugins_check in the image: the same code, run on the build machine for every target.
BBCLASSEXTEND = "native"
