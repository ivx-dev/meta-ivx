# Theia's platform/runtime as its BUILD.bazel builds it, for the image's compiler.
#   -DTHEIA=<theia's source tree>
cmake_minimum_required(VERSION 3.25)
project(theia_node LANGUAGES C CXX)
include(${CMAKE_CURRENT_SOURCE_DIR}/TheiaNodeConfig.cmake)
set(rt ${THEIA}/platform/runtime)

# The runtime's own messages. Its header's place is <proto>/platform_runtime/runtime.pb.h.
theia_nanopb(${rt}/proto platform_runtime/runtime ${CMAKE_BINARY_DIR}/proto)
set(pb ${CMAKE_BINARY_DIR}/proto/platform_runtime/runtime.pb)

file(GLOB sources ${rt}/src/*.cc)
file(GLOB headers ${rt}/include/*.hh)
add_library(theia_runtime STATIC ${sources} ${pb}.c)
target_include_directories(theia_runtime PRIVATE ${rt}/include ${CMAKE_BINARY_DIR}/proto ${NANOPB_INCLUDE})

# The id by which a program refuses a view built against another runtime: the same rule as
# platform/runtime/runtime_id.bzl, over the same files.
set(id_header ${CMAKE_BINARY_DIR}/theia_runtime_headers_id.hh)
add_custom_command(OUTPUT ${id_header}
    COMMAND sh -eu -c "out=$1; shift; id=$(for f in \"$@\"; do echo \"$(basename $f) $(sha256sum < $f)\"; done | LC_ALL=C sort | sha256sum | cut -c1-16); printf '#pragma once\\n#define THEIA_RUNTIME_HEADERS_ID \"%s\"\\n' $id > $out"
        sh ${id_header} ${headers} ${pb}.h ${rt}/library/RuntimeId.hh ${NANOPB_INCLUDE}/pb.h
    DEPENDS ${headers} ${pb}.h ${rt}/library/RuntimeId.hh VERBATIM)
add_library(theia_node_library STATIC ${rt}/library/NodeLibrary.cc ${id_header})
target_include_directories(theia_node_library PRIVATE ${rt}/include ${rt}/library ${CMAKE_BINARY_DIR}
    ${CMAKE_BINARY_DIR}/proto ${NANOPB_INCLUDE})

set(ts ${THEIA}/platform/supervisor/tombstone)
add_library(theia_tombstone STATIC ${ts}/src/tombstone.cpp)
target_include_directories(theia_tombstone PRIVATE ${ts}/include)

foreach(t theia_runtime theia_node_library theia_tombstone)
    set_target_properties(${t} PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED ON POSITION_INDEPENDENT_CODE ON)
endforeach()

include(GNUInstallDirs)
install(TARGETS theia_runtime theia_node_library theia_tombstone ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(FILES ${headers} ${rt}/library/RuntimeId.hh ${rt}/library/NodeLibrary.hh ${id_header}
    DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/theia)
install(FILES ${ts}/include/tombstone/tombstone.h DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/theia/tombstone)
install(FILES ${pb}.h DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/theia/platform_runtime)
install(FILES TheiaNodeConfig.cmake DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/TheiaNode)
