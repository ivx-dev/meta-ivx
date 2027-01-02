SUMMARY = "The SDK that a plugin of IVX is compiled with, for one kind of board"
DESCRIPTION = "The image's own compiler, C library and Qt, and what a plugin may link: by a list, and nothing else. The image's SDK \
(-c populate_sdk) has the whole image in it, with programs that are not everybody's: that one is given to nobody, this one is public."
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COREBASE}/meta/COPYING.MIT;md5=3da9cfbcb788c80a0384361b4de20420"

inherit populate_sdk populate_sdk_qt6_base

# The headers and the static libraries are named one by one below; `dev-pkgs` brings what those ask for in their turn.
SDKIMAGE_FEATURES = "dev-pkgs"

# The whole list of tools for the computer that compiles: not OE's usual group, which has an emulator and with it a desktop's libraries.
# rpmbuild and mender-artifact pack a plugin's release.
TOOLCHAIN_HOST_TASK = "packagegroup-cross-canadian-${MACHINE} nativesdk-sdk-provides-dummy \
    nativesdk-packagegroup-qt6-toolchain-host-essentials nativesdk-qtshadertools-tools \
    nativesdk-cmake nativesdk-ninja nativesdk-pkgconf \
    nativesdk-protobuf-compiler nativesdk-grpc-compiler nativesdk-nanopb-generator nativesdk-capnproto-compiler \
    nativesdk-artheia nativesdk-rpm-build nativesdk-mender-artifact"
TOOLCHAIN_HOST_TASK:remove = "nativesdk-flutter-sdk"

# A view: Qt. A process: Theia's node, nanopb, what it speaks with (gRPC, curl, sd-bus), and what the plugins that there are link besides.
TOOLCHAIN_TARGET_TASK += "qtbase-dev qtdeclarative-dev qtsvg-dev qtshadertools-dev maplibre-native-qt-dev \
    theia-node-dev theia-node-staticdev nanopb-runtime-dev nanopb-runtime-staticdev \
    grpc-dev protobuf-dev abseil-cpp-dev c-ares-dev re2-dev openssl-dev curl-dev zlib-dev \
    nlohmann-json-dev libsqlite3-dev expat-dev boost-dev systemd-dev \
    pipewire-dev gstreamer1.0-dev gstreamer1.0-plugins-base-dev \
    capnproto-dev capnproto-staticdev libusb1-dev ell-dev"

# systemd recommends modules of the kernel, and they bring the kernel: nothing of a plugin's.
PACKAGE_EXCLUDE = "kernel-*"

# The sysroot's /lib is a link to usr/lib. CMake makes prefixes of the PATH too, and of a computer's /bin it makes "/": it then finds a package under
# /lib/cmake, whose own prefix is the sysroot and not its usr, and c-ares (so gRPC) stops for an "include" that is not there. So "/" is no prefix.
SDK_POSTPROCESS_COMMAND:prepend = "ivx_sdk_usr_alone "
ivx_sdk_usr_alone() {
    to=${SDK_OUTPUT}${SDKPATHNATIVE}${prefix_nativesdk}/share/cmake
    [ -f $to/OEToolchainConfig.cmake ] || bbfatal "the SDK has no $to/OEToolchainConfig.cmake"
    install -d $to/OEToolchainConfig.cmake.d
    echo 'list(APPEND CMAKE_IGNORE_PREFIX_PATH "/")' > $to/OEToolchainConfig.cmake.d/ivx-usr-alone.cmake
}

# It is for everybody: no program of IVX, of Nina or of a plugin, no service of Theia's, and no private key. Only then is it packed.
SDK_POSTPROCESS_COMMAND:prepend = "ivx_sdk_is_public "
IVX_SDK_GNUTLS_SELFTEST = "1f1697b4674564f3155dad538ed8953e 5312a2f60e0a7bd51e53920c2fa7c536 55a3bee03ffcc22dfee3d214141da4b9 97b491c6ad5898dfd7d06a956e96996c \
    b12cbee11f4b5b52f94d4ec79965d659 d5a0fb070c33f5a1e029f6d81cf27e5a e86341c0d8acb34ee69465c4a821f422 e96c1d9173c16cd3778a15250ff39ff0"
python ivx_sdk_is_public() {
    import hashlib, re
    with open(d.getVar("SDK_TARGET_MANIFEST")) as f:
        names = {line.split()[0] for line in f if line.strip()}
    ours = sorted(n for n in names if re.match(r"(ivx|nina|agl-ivi)-|theia-(?!node)|kuksa|mender|kernel-", n))
    if ours or "theia-node-staticdev" not in names:
        bb.fatal("the SDK is for everybody, and has %s; or it has not Theia's node" % (", ".join(ours) or "nothing of ours"))
    key = re.compile(rb"-----BEGIN ([A-Z]+ )?PRIVATE KEY-----\s+(Proc-Type[^\n]*\n|DEK-Info[^\n]*\n|\s)*[A-Za-z0-9+/=]{40}[^-]*")
    # GnuTLS tests itself with keys that are printed in its source (lib/crypto-selftests-pk.c): just those, in its library alone.
    known = set(d.getVar("IVX_SDK_GNUTLS_SELFTEST").split())
    found = []
    top = d.getVar("SDK_OUTPUT")
    for folder, _, files in os.walk(top):
        for name in files:
            path = os.path.join(folder, name)
            if os.path.isfile(path) and not os.path.islink(path):
                with open(path, "rb") as f:
                    keys = {hashlib.sha256(b"".join(m.group().split())).hexdigest()[:32] for m in key.finditer(f.read())}
                if keys - (known if name.startswith("libgnutls.so.") else set()):
                    found.append(os.path.relpath(path, top))
    if found:
        bb.fatal("the SDK is for everybody, and has private keys: %s" % ", ".join(sorted(found)))
}
