# IVX additions to the AGL demo image.
# - The IVX Audio Manager's WirePlumber configuration (IVX-AUD).
IMAGE_INSTALL:append = " wireplumber-config-ivx-aud"
# - The communication stack's runtime dependencies (IVX-PLT-002): a single local
#   etcd for Theia's PER, the libraries PER and the Theia runtime link against
#   (so the SDK's sysroot carries them too), and TIPC.
IMAGE_INSTALL:append = " ivx-etcd etcd-cpp-apiv3 grpc protobuf nanopb-runtime kernel-module-tipc"
# The Databroker setting of a service that is not in the image (packagegroup-agl-ivi-services).
IMAGE_INSTALL:remove = "agl-service-hvac-systemd-databroker"
# AGL's own demonstration applications, whose place the System UI and its plugins have, and two tools that nobody uses in a car. By AGL's names:
# "hvac" and "radio" are its programs, not ivx-plugin-climate nor ivx-plugin-web-radio.
IMAGE_INSTALL:remove = "dashboard hvac mediaplayer messaging phone radio settings ondemandnavi camera-gstreamer mc screen"
# No tool that builds in the image. dnf asks for the package rpm-build through python3-rpm, but only for its library: so its programs go and
# the package stays. `rpm -V rpm-build` then names these three.
ROOTFS_POSTPROCESS_COMMAND:append = " ivx_no_build_tools;"
ivx_no_build_tools() {
    for f in rpmbuild rpmspec gendiff; do rm -f ${IMAGE_ROOTFS}${bindir}/$f; done
}
# What the image says of itself, for IVI Core, ivx-audiod and the plugin installer (ivx-hmi
# ivi-core/README.md). IVX_PLUGIN_INSTALL = "1" makes a development image: it carries the
# installer, and plugins in /var/lib/ivx/plugins are loaded. IVX_PLUGIN_LISTING is
# "owner/name commit", the listing it installs from.
IVX_PLUGIN_INSTALL ??= "0"
IVX_PLUGIN_LISTING ??= ""
IMAGE_INSTALL:append = "${@' ivx-plugin-tool' if d.getVar('IVX_PLUGIN_INSTALL') == '1' else ''}"
ROOTFS_POSTPROCESS_COMMAND:append = " ivx_platform_yaml;"
ivx_platform_yaml() {
    qt=$(basename ${IMAGE_ROOTFS}${libdir}/libQt6Core.so.6.*.*)
    out=${IMAGE_ROOTFS}${sysconfdir}/ivx/platform.yaml
    install -d ${IMAGE_ROOTFS}${sysconfdir}/ivx
    # A plugin whose panels are pages runs only where the web engine is.
    web=
    [ ! -e ${IMAGE_ROOTFS}${libdir}/libQt6WebEngineQuick.so.6 ] || web=', web-view/1'
    cat > $out <<EOF
build: ${IMAGE_NAME}
machine: ${TARGET_ARCH}
qt: ${qt#libQt6Core.so.}
facilities: [ivx-view/1, ivx-view/2, audio-focus/1${web}]
EOF
    [ "${IVX_PLUGIN_INSTALL}" = 1 ] || return 0
    install -d ${IMAGE_ROOTFS}${localstatedir}/lib/ivx/plugins
    printf 'plugins:\n  install: true\n' >> $out
    set -- ${IVX_PLUGIN_LISTING}
    [ $# -eq 0 ] || printf '  listing: {repo: %s, commit: %s}\n' "$1" "$2" >> $out
}

# The plugins as IVI Core will read them, held against each other before the image is made: two of one id or one QML module, a
# manifest it would refuse, a half of nina/ missing. The installer's own check, as a program of the build machine.
DEPENDS += "ivx-plugin-tool-native"
ROOTFS_POSTPROCESS_COMMAND:append = " ivx_plugins_check;"
ivx_plugins_check() {
    out=$(${STAGING_BINDIR_NATIVE}/ivx-plugin check ${IMAGE_ROOTFS} 2>&1) || bbfatal "the image's plugins: $out"
    bbnote "$out"
}

# Each of them runs as a user of its own, whose is its token too: so before the tokens.
IVX_PLUGIN_USERS = "${@os.path.normpath(d.getVar('IVX_LAYERDIR') + '/scripts/plugin-users')}"
ROOTFS_POSTPROCESS_COMMAND:append = " ivx_plugin_users;"
ivx_plugin_users() {
    out=$(python3 ${IVX_PLUGIN_USERS} ${IMAGE_ROOTFS} 2>&1) || bbfatal "the plugins' users: $out"
    bbnote "$out"
}
do_rootfs[file-checksums] += "${IVX_PLUGIN_USERS}:True"

# The Databroker trusts a key made for this one image, and only packages that bring an
# /etc/ivx/vehicle/NAME.scope get a token (IVX-VEH). AGL's published tokens open nothing.
# 1: the image keeps the key, for a car that makes the tokens of its updated plugins itself (ivx-bundle). It is a secret then.
IVX_VEHICLE_KEY_ON_UNIT ??= "0"
IVX_MINT = "${@os.path.normpath(d.getVar('IVX_LAYERDIR') + '/scripts/mint-vehicle-tokens')}"
DEPENDS += "openssl-native"
ROOTFS_POSTPROCESS_COMMAND:append = " ivx_vehicle_tokens;"
ivx_vehicle_tokens() {
    python3 ${IVX_MINT} ${IMAGE_ROOTFS} ${IMAGE_NAME} --openssl ${STAGING_BINDIR_NATIVE}/openssl \
        ${@'--keep-key' if d.getVar('IVX_VEHICLE_KEY_ON_UNIT') == '1' else ''}
}
do_rootfs[file-checksums] += "${IVX_MINT}:True"

# The SDK, for every target: IVX's tools, its Qt parts and Theia are built with it.
# Dev packages only and no Flutter. On the host: protoc with the C++ gRPC generator,
# Qt's own generators for Protobuf and gRPC, nanopb's (Python, on the build machine only), and Qt's shader compiler (its CMake files
# ask for it, and AGL's SDK leaves it out).
SDKIMAGE_FEATURES = "dev-pkgs"
TOOLCHAIN_HOST_TASK:remove = "nativesdk-flutter-sdk"
TOOLCHAIN_HOST_TASK:append = " nativesdk-protobuf-compiler nativesdk-grpc-compiler \
    nativesdk-qtgrpc-tools nativesdk-qtgrpc-dev nativesdk-nanopb-generator \
    nativesdk-qtshadertools-tools"
TOOLCHAIN_TARGET_TASK:append = " grpc-dev protobuf-dev abseil-cpp-dev openssl-dev c-ares-dev re2-dev zlib-dev \
    nftables-dev nanopb-dev qtgrpc-dev"
