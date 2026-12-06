# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture families: the cases and layout for related bodies.  See ../targets.py."""
import struct


def u8(value):
    return bytes([value & 0xFF])


def u16(value):
    return struct.pack("<H", value & 0xFFFF)


def u32(value):
    return struct.pack("<I", value & 0xFFFFFFFF)


def ptr(key):
    """A pointer to fixture memory: an arena offset or "symbol+offset" (resolved per image)."""
    return ("ptr", key)


def fn(name):
    """The address of a recorded callee: an external, a table slot or a callback `cb_N`."""
    return ("fn", name)


def encode_case(case):
    """A case dict as JSON: bytes become {"hex": ...}, tuples become lists."""
    def convert(value):
        if isinstance(value, (bytes, bytearray)):
            return {"hex": bytes(value).hex()}
        if isinstance(value, dict):
            return {str(key): convert(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [convert(item) for item in value]
        return value
    return convert(case)


def decode_case(case):
    def convert(value, key=None):
        if isinstance(value, dict) and set(value) == {"hex"}:
            return bytes.fromhex(value["hex"])
        if isinstance(value, dict):
            return {(int(k) if k.lstrip("-").isdigit() else k): convert(item) for k, item in value.items()}
        if isinstance(value, list):
            return [convert(item) for item in value]
        return value
    out = convert(case)
    if "args" in out:
        out["args"] = tuple(out["args"])
    return out


def encode_exact(value):
    """A case value as JSON that decode_exact turns back into the same object: tuples, bytes and
    dict keys that are not strings survive (hand-written cases use ("ptr", key) and integer keys)."""
    if isinstance(value, (bytes, bytearray)):
        return {"hex": bytes(value).hex()}
    if isinstance(value, tuple):
        return {"tuple": [encode_exact(item) for item in value]}
    if isinstance(value, list):
        return [encode_exact(item) for item in value]
    if isinstance(value, dict):
        return {"dict": [[encode_exact(key), encode_exact(item)] for key, item in value.items()]}
    if value is None or isinstance(value, (int, str)):
        return value
    raise ValueError(f"a case value of type {type(value).__name__} is not stored")


def decode_exact(value):
    if isinstance(value, list):
        return [decode_exact(item) for item in value]
    if isinstance(value, dict):
        if set(value) == {"hex"}:
            return bytes.fromhex(value["hex"])
        if set(value) == {"tuple"}:
            return tuple(decode_exact(item) for item in value["tuple"])
        return {decode_exact(key): decode_exact(item) for key, item in value["dict"]}
    return value


def argument_limits(spec):
    """Domain limits for the arguments a fixture narrows on caller evidence (arg_basis): {key: text}."""
    out = {}
    for position, (kind, bits) in sorted(spec.get("arg_domains", {}).items()):
        what = f"below 2^{bits}" if kind == "z" else f"a sign-extended {bits}-bit value"
        out[f"arg{position}"] = (f"argument {position} (a{2 + int(position)}) is {what}; cases and survivor classes do not vary its "
                                 f"other bits. Evidence: {spec['arg_basis'][position]}.")
    if sum(kind == "z" for kind, _ in spec.get("arg_domains", {}).values()) > 1:
        out["arguments"] = " ".join(text for key, text in sorted(out.items()))
    for position, (low, high, why) in sorted(spec.get("arg_ranges", {}).items()):
        # round 12: an argument range outside which the retail body's behaviour is not defined by the C (it depends on
        # the frame layout); cases outside it are neither compared nor counted, and the limit is class (b)
        out[f"range{position}"] = (f"argument {position} (a{2 + int(position)}) is {low}..{high}; cases outside are not "
                                   f"compared (beyond domain). {why}")
    return out
