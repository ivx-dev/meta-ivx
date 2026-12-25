# The IVX display, one setting per board. AGL's defaults are its portrait demo (HDMI-A-1 and
# Virtual-1 rotated by 90 degrees). Without IVX_DISPLAY_OUTPUT nothing is changed here.
#
#   IVX_DISPLAY_OUTPUT     the DRM connector, e.g. Virtual-1, HDMI-A-1, DSI-1
#   IVX_DISPLAY_MODE       WxH@Hz; empty = the display's own preferred mode. With a size give the
#                          refresh too: without it the compositor takes the highest one offered
#   IVX_DISPLAY_TRANSFORM  normal | rotate-90 | rotate-180 | rotate-270 | flipped...
#   IVX_DISPLAY_SLICE      WxH+X,Y: the part of a larger display that is the product's screen.
#                          The compositor gives the System UI this area, black around it (patch
#                          0004 of agl-compositor). Empty = the whole display
IVX_DISPLAY_OUTPUT ??= ""
IVX_DISPLAY_MODE ??= ""
IVX_DISPLAY_TRANSFORM ??= "normal"
IVX_DISPLAY_SLICE ??= ""

IVX_AGL_DISPLAYS = "hdmi-a-1-90 virtual-0 virtual-90 virtual-180 virtual-270"
WESTON_DISPLAYS:remove = "${@d.getVar('IVX_AGL_DISPLAYS') if d.getVar('IVX_DISPLAY_OUTPUT') else ''}"
WESTON_DISPLAYS:append = "${@' ivx-display' if d.getVar('IVX_DISPLAY_OUTPUT') else ''}"

do_compile:prepend() {
    {
        echo "[output]"
        echo "name=${IVX_DISPLAY_OUTPUT}"
        [ -z "${IVX_DISPLAY_MODE}" ] || echo "mode=${IVX_DISPLAY_MODE}"
        echo "transform=${IVX_DISPLAY_TRANSFORM}"
        [ -z "${IVX_DISPLAY_SLICE}" ] || echo "activation-area=${IVX_DISPLAY_SLICE}"
    } > ${UNPACKDIR}/ivx-display.cfg
}
