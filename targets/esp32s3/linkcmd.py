# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Edit an IDF app's link command as an argv list and run it without a shell.

relink_app.py, build_phy.py and build_coex.py relink an IDF app against our archives by taking
the app's own link command (``ninja -t commands APP.elf`` or CMake's link.txt) and swapping
archives, linker scripts and the output name. They used to splice their arguments into that
command string and run it with ``shell=True``, so a target name, output stem or ``-u`` symbol
could inject shell syntax. Here the command is split once with POSIX shell rules (``shlex``),
edited token by token, and run as argv; every value the caller supplies is checked against a
strict allow-list first.
"""
import argparse
import re
import shlex

_STEM = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,127}\Z")
_SYMBOL = re.compile(r"[A-Za-z_.$][A-Za-z0-9_.$]{0,255}\Z")
_VALUE = re.compile(r"(?:0[xX][0-9A-Fa-f]+|[0-9]+|[A-Za-z_.$][A-Za-z0-9_.$]*)(?:[+-](?:0[xX][0-9A-Fa-f]+|[0-9]+))?\Z")


def stem(value):
    """An ELF/output stem: letters, digits, '_', '.', '+', '-'; no path separators or shell syntax."""
    if not isinstance(value, str) or not _STEM.match(value) or value in (".", ".."):
        raise ValueError(f"not a valid file stem: {value!r}")
    return value


def symbol(value):
    """A linker symbol name (C identifier characters plus '.' and '$')."""
    if not isinstance(value, str) or not _SYMBOL.match(value):
        raise ValueError(f"not a valid symbol name: {value!r}")
    return value


def defsym_value(value):
    """The right-hand side of --defsym: a number, a symbol, or symbol+offset."""
    value = str(value)
    if not _VALUE.match(value):
        raise ValueError(f"not a valid --defsym value: {value!r}")
    return value


def arg_type(check):
    """argparse ``type=`` wrapper that turns ValueError into a usage error."""
    def parse(value):
        try:
            return check(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from None
    parse.__name__ = check.__name__
    return parse


def link_argv(command_text, target):
    """argv of the command that writes TARGET.elf.

    Ninja wraps link steps as ``: && LINK ... && :``; CMake's link.txt holds the bare command.
    The last line is taken, split with POSIX rules, cut at the '&&' separators, and the segment
    containing ``-o TARGET.elf`` is returned. Any other shell operator in that segment is refused.
    """
    stem(target)
    line = command_text.strip().splitlines()[-1]
    lex = shlex.shlex(line, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    tokens = list(lex)
    segments, current = [], []
    for tok in tokens:
        if tok == "&&":
            segments.append(current)
            current = []
        else:
            current.append(tok)
    segments.append(current)
    want = f"{target}.elf"
    for seg in segments:
        if any(seg[i] == "-o" and seg[i + 1] == want for i in range(len(seg) - 1)):
            bad = [t for t in seg if t and set(t) <= set(";|&<>()")]
            if bad:
                raise ValueError(f"link command has shell operators {bad}; refusing to run it")
            return seg
    raise ValueError(f"no command writes {want}")


def replace_archive(argv, name, replacement, count=None):
    """Replace each token ending in '/NAME' (an archive path) by the tokens in REPLACEMENT.

    Returns (argv, number replaced). With COUNT, only the first COUNT occurrences change."""
    out, n = [], 0
    for tok in argv:
        if tok.endswith("/" + name) and (count is None or n < count):
            out.extend(str(r) for r in replacement)
            n += 1
        else:
            out.append(tok)
    return out, n


def replace_script(argv, old, new):
    """Swap linker script OLD for NEW in both '-T OLD' and '-TOLD' spellings."""
    out, i = [], 0
    while i < len(argv):
        tok = argv[i]
        if tok == "-T" and i + 1 < len(argv) and argv[i + 1] == old:
            out += ["-T", str(new)]
            i += 2
            continue
        out.append(f"-T{new}" if tok == f"-T{old}" else tok)
        i += 1
    return out


def retarget(argv, target, out, extra=()):
    """'-o TARGET.elf' becomes EXTRA + '-o OUT.elf'; every 'TARGET.map' inside a token becomes 'OUT.map'."""
    stem(target)
    stem(out)
    result, i, found = [], 0, False
    while i < len(argv):
        if argv[i] == "-o" and i + 1 < len(argv) and argv[i + 1] == f"{target}.elf":
            result += [*extra, "-o", f"{out}.elf"]
            i += 2
            found = True
            continue
        result.append(argv[i].replace(f"{target}.map", f"{out}.map"))
        i += 1
    if not found:
        raise ValueError(f"-o {target}.elf not on the link line")
    return result
