# IVX additions to the AGL demo image.
# - The IVX Audio Manager's WirePlumber configuration (IVX-AUD).
IMAGE_INSTALL:append = " wireplumber-config-ivx-aud"
# - The communication stack's runtime dependencies (IVX-PLT-002): a single local
#   etcd for Theia's PER, the libraries PER and the Theia runtime link against
#   (so the SDK's sysroot carries them too), and TIPC.
IMAGE_INSTALL:append = " ivx-etcd etcd-cpp-apiv3 grpc protobuf nanopb-runtime kernel-module-tipc"
# The SDK builds Qt Quick code (plugin views): Qt's CMake files need the shader
# compiler, which AGL's SDK leaves out.
TOOLCHAIN_HOST_TASK:append = " nativesdk-qtshadertools-tools"
