"""Small bounded OSC 1.0 codec. No dynamic command routing or subscriptions."""

import struct
import math


def string(value):
    encoded = value.encode("utf-8")
    if b"\0" in encoded:
        raise ValueError("Nullbyte")
    return encoded + bytes(4 - len(encoded) % 4)


def message(path):
    return string(path) + string(",")


def decode(payload):
    if not payload or len(payload) % 4:
        raise ValueError("OSC-Länge")
    offset = 0

    def read_string():
        nonlocal offset
        end = payload.index(b"\0", offset)
        start = offset
        offset = (end + 4) & ~3
        if any(payload[end:offset]):
            raise ValueError("OSC-Padding")
        return payload[start:end].decode("utf-8")

    path, tags = read_string(), read_string()
    if not path.startswith("/") or not tags.startswith(",") or len(tags) > 64:
        raise ValueError("OSC-Kopf")
    args = []
    for tag in tags[1:]:
        if tag == "s":
            arg = read_string()
        elif tag in ("i", "f") and offset + 4 <= len(payload):
            arg = struct.unpack_from(">" + tag, payload, offset)[0]
            offset += 4
            if not math.isfinite(arg):
                raise ValueError("OSC-Zahl")
        else:
            raise ValueError("OSC-Typ")
        args.append(arg)
    if offset != len(payload):
        raise ValueError("Zusatzdaten")
    return path, args
