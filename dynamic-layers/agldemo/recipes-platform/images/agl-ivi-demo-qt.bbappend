# IVX additions to the AGL demo image.
# - The IVX Audio Manager's WirePlumber configuration (IVX-AUD).
IMAGE_INSTALL:append = " wireplumber-config-ivx-aud"
# - The communication stack's runtime dependencies (IVX-PLT-002): a single local
#   etcd for Theia's PER, the libraries PER and the Theia runtime link against
#   (so the SDK's sysroot carries them too), and TIPC.
IMAGE_INSTALL:append = " ivx-etcd etcd-cpp-apiv3 grpc protobuf nanopb-runtime kernel-module-tipc"
# The SDK, for every target: IVX's tools, its Qt parts and Theia are built with it.
# Dev packages only and no Flutter. On the host: protoc with the C++ gRPC generator,
# Qt's own generators for Protobuf and gRPC, nanopb's (Python, on the build machine only), and Qt's shader compiler (its CMake files
# ask for it, and AGL's SDK leaves it out).
SDKIMAGE_FEATURES = "dev-pkgs"
TOOLCHAIN_HOST_TASK:remove = "nativesdk-flutter-sdk"
TOOLCHAIN_HOST_TASK:append = " nativesdk-protobuf-compiler nativesdk-grpc-compiler \
    nativesdk-qtgrpc-tools nativesdk-nanopb-generator nativesdk-qtshadertools-tools"
TOOLCHAIN_TARGET_TASK:append = " grpc-dev protobuf-dev abseil-cpp-dev openssl-dev c-ares-dev re2-dev zlib-dev \
    nftables-dev nanopb-dev qtgrpc-dev"
