SUMMARY = "WebAssembly Micro Runtime: the interpreter that runs a plugin's module"
DESCRIPTION = "Linked into a plugin's process (static). Its fast interpreter only: no compiler, \
no executable memory, no system interface for modules."
HOMEPAGE = "https://github.com/bytecodealliance/wasm-micro-runtime"
LICENSE = "Apache-2.0-with-LLVM-exception"
LIC_FILES_CHKSUM = "file://LICENSE;md5=9bac531f750f8b679d03181996ba09a1"
SRC_URI = "git://github.com/bytecodealliance/wasm-micro-runtime.git;protocol=https;nobranch=1;tag=WAMR-${PV}"
SRCREV = "0fa421193212b3fb45c7f59ec53662cc2851fcc7"
inherit cmake

WAMR_TARGET = "X86_64"
WAMR_TARGET:aarch64 = "AARCH64"
# As shown in ivx-hmi proofs/wire. THREAD_MGR: another thread can end a call that takes too long.
# Bounds are checked in software: the other way takes the SIGSEGV handler that a crash record needs.
EXTRA_OECMAKE = "-DWAMR_BUILD_PLATFORM=linux -DWAMR_BUILD_TARGET=${WAMR_TARGET} \
    -DWAMR_BUILD_INTERP=1 -DWAMR_BUILD_FAST_INTERP=1 -DWAMR_BUILD_BULK_MEMORY=1 -DWAMR_BUILD_THREAD_MGR=1 \
    -DWAMR_BUILD_AOT=0 -DWAMR_BUILD_JIT=0 -DWAMR_BUILD_FAST_JIT=0 -DWAMR_BUILD_LIBC_BUILTIN=0 \
    -DWAMR_BUILD_LIBC_WASI=0 -DWAMR_BUILD_SIMD=0 -DWAMR_BUILD_REF_TYPES=0 -DWAMR_BUILD_MULTI_MODULE=0 \
    -DWAMR_BUILD_MINI_LOADER=0 -DWAMR_DISABLE_HW_BOUND_CHECK=1 -DBUILD_SHARED_LIBS=OFF"

# Its assembly file does not say that it needs no executable stack, and one such object gives
# the whole program an executable stack.
CFLAGS:append = " -Wa,--noexecstack"

# Static only: the image carries nothing of its own from here.
ALLOW_EMPTY:${PN} = "1"
