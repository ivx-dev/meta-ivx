# find_package(TheiaNode): what a Theia node is built with.
#   theia::runtime       a process that is a node
#   theia::node_library  a process that also loads view nodes: it holds and exports the whole runtime
#   theia::view_node     a view node's shared library: headers only, the runtime is its process's
#   theia::tombstone     the crash recorder that a generated main.cc installs
#   theia_nanopb(ROOT NAME OUT [IMPORT_ROOT...])   ROOT/NAME.proto and .options -> OUT/NAME.pb.{c,h}
#   theia_generate(MODEL COMPOSITION DIR OUTPUTS)   artheia gen-fc of one composition
include_guard(GLOBAL)
find_program(THEIA_PROTOC protoc REQUIRED)
find_program(THEIA_NANOPB protoc-gen-nanopb REQUIRED)
find_path(NANOPB_INCLUDE pb.h PATH_SUFFIXES nanopb REQUIRED)
find_library(NANOPB_LIBRARY protobuf-nanopb REQUIRED)
find_package(Threads REQUIRED)

function(theia_nanopb root name out)
    set(include -I ${root})
    foreach(other IN LISTS ARGN)
        list(APPEND include -I ${other})
    endforeach()
    get_filename_component(dir ${out}/${name} DIRECTORY)
    file(MAKE_DIRECTORY ${dir})
    add_custom_command(OUTPUT ${out}/${name}.pb.c ${out}/${name}.pb.h
        COMMAND ${THEIA_PROTOC} ${include} --plugin=protoc-gen-nanopb=${THEIA_NANOPB}
            --nanopb_opt=-f${root}/${name}.options --nanopb_opt=--library-include-format=quote
            --nanopb_out=${out} ${root}/${name}.proto
        DEPENDS ${root}/${name}.proto ${root}/${name}.options VERBATIM)
endfunction()

# `model` is the folder with component.art. Writes apps/ and proto/ under `dir`; `outputs` are the
# files of them that the caller compiles, relative to it.
function(theia_generate model composition dir outputs)
    find_program(THEIA_ARTHEIA artheia REQUIRED)
    list(TRANSFORM outputs PREPEND ${dir}/)
    file(GLOB art CONFIGURE_DEPENDS ${model}/*.art)
    file(MAKE_DIRECTORY ${dir})
    add_custom_command(OUTPUT ${outputs}
        COMMAND ${THEIA_ARTHEIA} gen-fc component.art --composition ${composition} --out ${dir}/apps --proto-out ${dir}/proto
        WORKING_DIRECTORY ${model} DEPENDS ${art} VERBATIM)
endfunction()

get_filename_component(theia_root ${CMAKE_CURRENT_LIST_DIR}/../../.. ABSOLUTE)
if(EXISTS ${theia_root}/include/theia/GenServer.hh)
    get_filename_component(theia_lib ${CMAKE_CURRENT_LIST_DIR}/../.. ABSOLUTE)
    set(theia_include ${theia_root}/include/theia ${NANOPB_INCLUDE})
    add_library(theia::runtime STATIC IMPORTED GLOBAL)
    set_target_properties(theia::runtime PROPERTIES IMPORTED_LOCATION ${theia_lib}/libtheia_runtime.a
        INTERFACE_INCLUDE_DIRECTORIES "${theia_include}" INTERFACE_LINK_LIBRARIES "${NANOPB_LIBRARY};Threads::Threads")
    add_library(theia::tombstone STATIC IMPORTED GLOBAL)
    set_target_properties(theia::tombstone PROPERTIES IMPORTED_LOCATION ${theia_lib}/libtheia_tombstone.a
        INTERFACE_INCLUDE_DIRECTORIES "${theia_root}/include/theia" INTERFACE_LINK_LIBRARIES "${CMAKE_DL_LIBS}")
    add_library(theia::node_library STATIC IMPORTED GLOBAL)
    set_target_properties(theia::node_library PROPERTIES IMPORTED_LOCATION ${theia_lib}/libtheia_node_library.a
        INTERFACE_INCLUDE_DIRECTORIES "${theia_include}" INTERFACE_LINK_OPTIONS "-rdynamic"
        INTERFACE_LINK_LIBRARIES "$<LINK_LIBRARY:WHOLE_ARCHIVE,theia::runtime>;${CMAKE_DL_LIBS}")
    add_library(theia::view_node INTERFACE IMPORTED GLOBAL)
    set_target_properties(theia::view_node PROPERTIES INTERFACE_INCLUDE_DIRECTORIES "${theia_include}"
        INTERFACE_COMPILE_OPTIONS "-fno-gnu-unique")
endif()
