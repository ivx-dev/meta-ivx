# ivx-hmi with an image's own compiler, Qt, PipeWire and libyaml. No network, no Bazel.
# ivx-hmi's CMake files are used as they are; Bazel gives them its pinned libraries
# as paths, this file gives them the image's. generated/ holds the sources that
# ivx-hmi's Bazel build generates (export-generated.sh).
cmake_minimum_required(VERSION 3.25)
project(ivx_hmi_image LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(HMI "" CACHE PATH "The ivx-hmi checkout")
set(GEN "${CMAKE_CURRENT_SOURCE_DIR}/generated")

find_package(Qt6 6.12 REQUIRED COMPONENTS Core Gui GuiPrivate Network Quick)
find_package(PkgConfig REQUIRED)
pkg_check_modules(PIPEWIRE REQUIRED IMPORTED_TARGET libpipewire-0.3)
pkg_check_modules(YAML REQUIRED IMPORTED_TARGET yaml-0.1)
pkg_check_modules(WAYLAND REQUIRED IMPORTED_TARGET wayland-client)
include(GNUInstallDirs)

# ivx-hmi names these two libraries by their path in a Debian tree.
function(debian_path root library soname)
    find_library(found_${soname} NAMES ${library} REQUIRED)
    file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/${root}/usr/lib/x86_64-linux-gnu" "${CMAKE_BINARY_DIR}/${root}/usr/include")
    file(CREATE_LINK "${found_${soname}}" "${CMAKE_BINARY_DIR}/${root}/usr/lib/x86_64-linux-gnu/${soname}" SYMBOLIC)
endfunction()
debian_path(pipewire-root pipewire-0.3 libpipewire-0.3.so.0)
debian_path(yaml-root yaml libyaml.a)
set(PIPEWIRE_ROOT "${CMAKE_BINARY_DIR}/pipewire-root")
set(YAML_ROOT "${CMAKE_BINARY_DIR}/yaml-root")

# What Bazel builds as plain C++ libraries.
add_library(wire STATIC "${GEN}/radio-backend/ivxapi.pb.c"
    "${GEN}/nanopb/pb_common.c" "${GEN}/nanopb/pb_encode.c" "${GEN}/nanopb/pb_decode.c")
target_include_directories(wire PUBLIC "${GEN}/nanopb" "${GEN}/radio-backend" "${GEN}")
add_library(audio STATIC "${HMI}/audio/Policy.cpp" "${HMI}/audio/Simulated.cpp" "${HMI}/audio/PipeWire.cpp")
target_link_libraries(audio PUBLIC PkgConfig::PIPEWIRE)
add_library(experience STATIC "${HMI}/experience/Reference.cpp")
set(WIRE wire)
set(AUDIO audio)
set(EXPERIENCE experience)
set(IVI_CORE ivi-core)
set(AUDIOD audiod)

# The radio fixture's scaffold in the shape ivx-hmi's feature build expects.
set(RADIO "${CMAKE_BINARY_DIR}/scaffold")
file(COPY "${GEN}/radio-app" "${GEN}/radio-backend" DESTINATION "${RADIO}")
file(COPY_FILE "${GEN}/radio-manifest.json" "${RADIO}/manifest.json")
set(SCAFFOLD "${RADIO}")
set(PANEL "${HMI}/features/radio/RadioPanel.qml")
set(CARD "${HMI}/features/radio/RadioCard.qml")

# Core compiles the hash of the contract in; the scaffold names the one it was generated from.
file(READ "${GEN}/radio-manifest.json" manifest)
string(JSON contract_hash GET "${manifest}" contractSha256)
set(CONTRACT "${GEN}/radio-manifest.json")
add_subdirectory("${HMI}/ivi-core" ivi-core)
set_property(TARGET ivi-core PROPERTY COMPILE_DEFINITIONS "IVX_CONTRACT_HASH=\"${contract_hash}\"")
target_link_libraries(ivi-core PUBLIC PkgConfig::YAML)
add_subdirectory("${HMI}/audiod" audiod)
add_subdirectory("${HMI}/system-ui" system-ui)
add_subdirectory("${HMI}/framework" feature-radio)

# The System UI as agl-compositor's shell client: this layer's part, linked in.
find_program(WAYLAND_SCANNER wayland-scanner REQUIRED)
set(XML "${CMAKE_CURRENT_SOURCE_DIR}/agl-shell.xml" CACHE FILEPATH "agl-compositor's protocol")
add_custom_command(OUTPUT agl-shell-client-protocol.h
    COMMAND "${WAYLAND_SCANNER}" client-header "${XML}" agl-shell-client-protocol.h DEPENDS "${XML}")
add_custom_command(OUTPUT agl-shell-protocol.c
    COMMAND "${WAYLAND_SCANNER}" private-code "${XML}" agl-shell-protocol.c DEPENDS "${XML}")
add_library(agl-shell OBJECT agl-shell.cpp agl-shell-client-protocol.h agl-shell-protocol.c)
target_include_directories(agl-shell PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(agl-shell PRIVATE Qt6::Gui Qt6::GuiPrivate Qt6::Quick PkgConfig::WAYLAND)
target_link_libraries(ivx-system-ui PRIVATE agl-shell Qt6::GuiPrivate PkgConfig::WAYLAND)

set(feature "${CMAKE_INSTALL_FULL_LIBDIR}/ivx/features/radio")
install(TARGETS ivx-system-ui ivx-audiod RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}")
install(TARGETS radio-app LIBRARY DESTINATION "${feature}")
install(TARGETS radio-backend RUNTIME DESTINATION "${feature}")
install(FILES "${GEN}/radio-manifest.json" DESTINATION "${feature}" RENAME manifest.json)
