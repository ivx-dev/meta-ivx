# The IVX System UI is the one shell client of agl-compositor, in place of AGL's
# portrait demo homescreen and launcher (made for a 1080x1920 screen).
RDEPENDS:${PN}:remove = "homescreen launcher"
RDEPENDS:${PN}:append = " ivx-system-ui ivx-audiod"
