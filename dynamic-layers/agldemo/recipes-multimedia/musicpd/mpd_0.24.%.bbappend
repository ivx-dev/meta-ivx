# Internet radio needs mpd's HTTP input, which is libcurl. AGL removes curl from
# DEPENDS (to drop WebDAV), and libcurl was found only because Mesa's elfutils
# happens to bring it into the sysroot. AGL's DEPENDS:remove would also take out
# a curl added here, so the sysroot is given it by task dependency, and the
# option is "enabled": without curl the build fails instead of losing HTTP.
do_prepare_recipe_sysroot[depends] += "curl:do_populate_sysroot"
EXTRA_OEMESON += "-Dcurl=enabled"
