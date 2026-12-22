# Theia's PER uses only the synchronous client (SyncClient, Watcher), which
# the library builds without cpprest (BUILD_ETCD_CORE_ONLY). meta-oe skips
# this recipe solely because cpprest does not build with Boost >= 1.87.
SKIP_RECIPE[etcd-cpp-apiv3] = ""
DEPENDS:remove = "cpprest"
EXTRA_OECMAKE += "-DBUILD_ETCD_CORE_ONLY=ON"
# 0.15.4 asks for cmake_minimum_required(VERSION < 3.5), which CMake 4 refuses;
# the 3.5 policy floor is what CMake itself suggests.
EXTRA_OECMAKE += "-DCMAKE_POLICY_VERSION_MINIMUM=3.5"
