SUMMARY = "Tailscale: the car's private network for its fleet, joined to nothing until its owner joins it"
DESCRIPTION = "One program that is the daemon and the command. Of the image itself, started by systemd and by no one else, so that a car \
that has trouble with its application can still be reached. No key, no tag and no identity is in it: how a car joins is its owner's."
HOMEPAGE = "https://github.com/tailscale/tailscale"
LICENSE = "BSD-3-Clause"
LIC_FILES_CHKSUM = "file://src/${GO_IMPORT}/LICENSE;md5=cadeae10a8856ddfdb129866b75b33e3"
require tailscale-licenses.inc

SRC_URI = "git://github.com/tailscale/tailscale.git;protocol=https;nobranch=1;destsuffix=${GO_SRCURI_DESTSUFFIX} file://tailscaled.service"
SRCREV = "d2641f8fb86254fe12d145ff57e6846603ef0257"
require tailscale-go-mods.inc

GO_IMPORT = "tailscale.com"
GO_INSTALL = "${GO_IMPORT}/cmd/tailscaled"
GO_LINKSHARED = ""
GO_EXTRA_LDFLAGS = "-X tailscale.com/version.longStamp=${PV}-ivx -X tailscale.com/version.shortStamp=${PV}"

# Left out when it is built, so that no setting can turn it on: the update of itself, SSH of its own, logs to its maker's server, serve and
# funnel, files, the web page, packet capture, clouds, routes and exit nodes (offered or used), names (the car's own resolver stays), and
# all that listens for other members. What stays: a private address, the way through a router, and the command.
IVX_WITHOUT = "ace acme advertiseexitnode advertiseroutes androidbin androiddns appconnectors aws bird c2n cachenetmap captiveportal capture \
    cliconndiag clientmetrics clientupdate cloud colorable completion completion_scripts conn25 connreject dbus debug debugeventbus \
    debugportmapper desktop_sessions dns dnsresolvecache doctor drive exitnodehealth favorites flashappliance gro hujsonconf \
    identityfederation kube linkspeed linuxdnsfight listenrawdisco logtail netlog netstack networkmanager oauthkey outboundproxy \
    peerapiclient peerapiserver portlist portmapper posture qrcodes relayserver remoteconfig resolved routecheck runtimemetrics serve \
    serviceclientprefs ssh synology syslog syspolicy systray taildrop tailnetlock tap tpm tundevstats useexitnode useproxy usermetrics \
    useroutes wakeonlan webbrowser webclient"
IVX_TAGS = "ts_include_cli,${@','.join('ts_omit_' + x for x in d.getVar('IVX_WITHOUT').split())}"
GOBUILDFLAGS:prepend = "-tags=${IVX_TAGS} "
export GOFLAGS = "-tags=${IVX_TAGS}"

inherit go-mod systemd

SYSTEMD_SERVICE:${PN} = "tailscaled.service"

do_install() {
    install -D -m 0755 ${B}/${GO_BUILD_BINDIR}/tailscaled ${D}${sbindir}/tailscaled
    install -d ${D}${bindir}
    ln -s ${sbindir}/tailscaled ${D}${bindir}/tailscale
    install -D -m 0644 ${UNPACKDIR}/tailscaled.service ${D}${systemd_system_unitdir}/tailscaled.service
}

FILES:${PN} = "${sbindir}/tailscaled ${bindir}/tailscale ${systemd_system_unitdir}/tailscaled.service"
RDEPENDS:${PN} = "iptables"
RRECOMMENDS:${PN} = "kernel-module-tun kernel-module-xt-mark kernel-module-xt-tcpudp kernel-module-xt-masquerade kernel-module-xt-conntrack"
