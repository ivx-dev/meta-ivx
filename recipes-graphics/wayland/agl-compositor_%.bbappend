# 0001: agl_shell version 12, the event app_geometry: the System UI learns where a floating
#       window really is (IVX System UI prototype §6). Checked by agl-shell-check.
# 0002: agl-compositor crashed when a client it had launched ended (agl-shell-grpc-server).
# 0003: a tap on the System UI, which is the background, gives it the keyboard: letters typed on a
#       keyboard reached no field of it (seen in the emulator with the radio's Find).
FILESEXTRAPATHS:prepend := "${THISDIR}/agl-compositor:"
SRC_URI += "file://0001-agl-shell-tell-the-shell-client-where-a-floating-win.patch \
            file://0002-compositor-give-the-SIGCHLD-handler-the-data-it-expe.patch \
            file://0003-desktop-a-tap-on-the-background-gives-it-the-keyboar.patch"
