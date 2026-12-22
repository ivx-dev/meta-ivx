#pragma once

#include "ivxapi.pb.h"
#include "pb_decode.h"
#include "pb_encode.h"
#include <QByteArray>

namespace ivx::radio {

using Request = system_ivxapi_ReadRadio;
using Snapshot = system_ivxapi_RadioSnapshot;

// Private SITL pipes. One base64 line per checked nanopb message.
inline QByteArray encode(const pb_msgdesc_t* type, const void* value, size_t limit) {
    QByteArray bytes(limit, Qt::Uninitialized);
    auto stream = pb_ostream_from_buffer(reinterpret_cast<pb_byte_t*>(bytes.data()), limit);
    if (!pb_encode(&stream, type, value)) return {};
    bytes.truncate(stream.bytes_written);
    return bytes.toBase64();
}

inline QByteArray encode(const Request& value) {
    return encode(system_ivxapi_ReadRadio_fields, &value, system_ivxapi_ReadRadio_size);
}

inline QByteArray encode(const Snapshot& value) {
    return encode(system_ivxapi_RadioSnapshot_fields, &value, system_ivxapi_RadioSnapshot_size);
}

inline bool decode(const QByteArray& frame, const pb_msgdesc_t* type, void* value) {
    auto bytes = QByteArray::fromBase64Encoding(frame, QByteArray::AbortOnBase64DecodingErrors);
    if (!bytes || bytes.decoded.isEmpty()) return false;
    auto stream = pb_istream_from_buffer(
        reinterpret_cast<const pb_byte_t*>(bytes.decoded.constData()), bytes.decoded.size());
    return pb_decode(&stream, type, value);
}

inline bool matches(const Request& scope, const Snapshot& sample) {
    return scope.profile_session && scope.provider_session && scope.service_epoch && scope.target &&
           scope.profile_session == sample.profile_session && scope.provider_session == sample.provider_session &&
           scope.service_epoch == sample.service_epoch && scope.target == sample.target;
}

}  // namespace ivx::radio
