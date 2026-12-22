SUMMARY = "ivx-plugin, the plugin installer of development images"
DESCRIPTION = "Installs a plugin from a listing named by commit (IVX-HMI 19.1). Only an image with \
IVX_PLUGIN_INSTALL = "1" has it."
require ivx-hmi-source.inc

inherit qt6-cmake pkgconfig

DEPENDS = "qtbase qtbase-native libyaml"
OECMAKE_SOURCEPATH = "${S}/plugin-tool"
