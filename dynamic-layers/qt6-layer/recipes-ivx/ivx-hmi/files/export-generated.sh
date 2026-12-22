#!/bin/sh
# Renew generated/ from a checkout of ivx-hmi at the recipe's SRCREV:
#   files/export-generated.sh /path/to/ivx-hmi
set -eu
hmi=$(cd "$1" && pwd)
out=$(cd "$(dirname "$0")" && pwd)/generated
cd "$hmi"
scripts/bazel build --lockfile_mode=error //features/radio:scaffold //framework:wire
nanopb=$(scripts/bazel info output_base)/external/ivx++http_archive+nanopb
scaffold=bazel-bin/features/radio/scaffold
mkdir -p "$out/nanopb" "$out/radio-app" "$out/radio-backend"
cp -Lf $scaffold/manifest.json "$out/radio-manifest.json"
cp -Lf $scaffold/radio-app/Plugin.cpp "$out/radio-app/"
cp -Lf $scaffold/radio-backend/Projection.h $scaffold/radio-backend/Wire.h $scaffold/radio-backend/Stub.cpp \
    $scaffold/radio-backend/ivxapi.pb.h bazel-bin/external/ivx+/sitl/native/system/ivxapi/ivxapi.pb.c "$out/radio-backend/"
for f in pb.h pb_common.h pb_common.c pb_encode.h pb_encode.c pb_decode.h pb_decode.c LICENSE.txt; do
    cp -Lf "$nanopb/$f" "$out/nanopb/"
done
chmod -R u+w "$out"
