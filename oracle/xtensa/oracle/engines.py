# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Engines behind the Machine.  An engine is anything with the `Xt` interface of
../oracle-proto/xtemu.py restricted to the names in INTERFACE; the Machine uses nothing else
(test_oracle.py runs it through a proxy that exposes only these names).

Integrator rule: every packet is graded on BOTH engines, the observation digests must be identical,
and any disagreement blocks.  Until the Unicorn adapter lands (branch agent/s3-unicorn,
oracle/xtensa/oracle-proto/unicorn/ucxt.py) only xtemu is available; receipts then say
engines ["xtemu"] and dual_engine "pending".
"""
import hashlib
import importlib.util
import os
import sys
from pathlib import Path

from . import layout

# What the Machine may touch.  Methods, then attributes.
INTERFACE = dict(
    methods=("mem_map", "mem_write", "mem_read", "load", "store", "hook_mem", "hook_code", "reg", "emu_start"),
    attributes=("ar", "wb", "ws", "callinc", "sar", "lcount", "pc", "icount", "spills", "fills", "seen",
                "unaligned", "unaligned_log"),
)
PENDING = "pending: Unicorn adapter not landed (agent/s3-unicorn); xtemu only"


class EngineUnavailable(RuntimeError):
    pass


def _load(name, path):
    """Import a file under a private module name, so oracle-proto never has to be on sys.path."""
    key = "s3oracle_" + name
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[key] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[key]          # never leave a half-initialised module for the next caller
        raise
    return module


def xtemu():
    return _load("xtemu", layout.PROTO / "xtemu.py")


class Engine:
    """A named engine: `create()` gives a fresh Xt-interface object, `faults` is the exception
    class (or tuple) its runs raise for a CPU fault, `version` identifies the code for receipts."""

    def __init__(self, name, create, faults, version):
        self.name, self.create, self.faults, self.version = name, create, faults, version


def _xtemu_engine():
    module = xtemu()
    digest = hashlib.sha256((layout.PROTO / "xtemu.py").read_bytes()).hexdigest()

    def create():
        xt = module.Xt()
        xt.unaligned = "silicon"        # grading policy (integrator, 2026-12-03): region-aware, measured on board S2
        return xt
    return Engine("xtemu", create, module.XtFault, "xtemu sha256:" + digest[:16])


def _unicorn_engine():
    """The Unicorn adapter, once it lands.  It must offer INTERFACE, including the 'silicon'
    unaligned policy with unaligned_log; missing() says what is still absent."""
    candidates = [layout.PROTO / "unicorn" / "ucxt.py"]
    if os.environ.get("S3_UCXT"):
        candidates.insert(0, Path(os.environ["S3_UCXT"]))
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        raise EngineUnavailable("the Unicorn adapter (oracle-proto/unicorn/ucxt.py on agent/s3-unicorn) is not in this checkout")
    sys.path.insert(0, str(path.parent))
    try:
        try:
            module = _load("ucxt", path)
        except Exception as exc:              # the adapter's own imports (uxt, the Unicorn build) are not ours to fix
            raise EngineUnavailable(f"{path}: {type(exc).__name__}: {exc}") from None
    finally:
        sys.path.remove(str(path.parent))
    fault = xtemu().XtFault
    module.UcXt.Fault = fault

    def create():
        xt = module.UcXt()
        gaps = missing(xt)
        if gaps:
            raise EngineUnavailable(f"Unicorn adapter lacks {', '.join(gaps)}")
        xt.unaligned = "silicon"
        return xt
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return Engine("unicorn", create, fault, "ucxt sha256:" + digest[:16] + build_identity())


def build_identity():
    """Issue 6 (s3-oracle-fix): the libunicorn build the adapter loaded, for the receipt's `emulator` field: the SHA-256
    of libunicorn.so.2 and of BUILD_INFO (the pinned commit, compiler and library digest the build script records), and
    the commit and compiler named there.  Two hosts whose libraries differ in bytes then say so in every receipt."""
    uxt = sys.modules.get("uxt")
    build = getattr(uxt, "BUILD", None)
    if build is None:
        return "; libunicorn build unknown"
    parts = []
    library, info = Path(build) / "libunicorn.so.2", Path(build) / "BUILD_INFO"
    parts.append(f"libunicorn.so.2 sha256:{hashlib.sha256(library.read_bytes()).hexdigest()[:16]}" if library.is_file()
                 else "libunicorn.so.2 missing")
    if info.is_file():
        text = info.read_text(errors="replace")
        fields = dict(line.split(" ", 1) for line in text.splitlines() if " " in line)
        parts.append(f"BUILD_INFO sha256:{hashlib.sha256(text.encode()).hexdigest()[:16]} "
                     f"(commit {fields.get('commit', '?')[:12]}, cc {fields.get('cc', '?').split()[-1]})")
    else:
        parts.append("no BUILD_INFO")
    return "; " + "; ".join(parts)


FACTORIES = {"xtemu": _xtemu_engine, "unicorn": _unicorn_engine}
REQUIRED = ("xtemu", "unicorn")          # the dual-engine rule


def missing(xt):
    """Names of INTERFACE the object does not provide."""
    return [name for group in INTERFACE.values() for name in group if not hasattr(xt, name)]


def get(name):
    if name not in FACTORIES:
        raise EngineUnavailable(f"unknown engine {name!r} (known: {', '.join(FACTORIES)})")
    engine = FACTORIES[name]()
    return engine


def register(name, factory):
    """Add an engine (tests use this for proxies and deliberately wrong engines)."""
    FACTORIES[name] = factory


def select(names=None):
    """The engines to grade on.  `names` None means: every engine of REQUIRED that is available.
    Returns (engines, dual_engine status string for the receipt)."""
    if names:
        engines = [get(name) for name in names]       # an explicit request for a missing engine is an error
    else:
        engines = []
        for name in REQUIRED:
            try:
                engine = get(name)
                engine.create()
                engines.append(engine)
            except EngineUnavailable:
                continue
    if not engines:
        raise EngineUnavailable("no engine available")
    have = {engine.name for engine in engines}
    return engines, ("required" if set(REQUIRED) <= have else PENDING)


def compare_digests(digests):
    """None if every engine produced the same digest, else a description of the disagreement.
    `digests` is {engine name: {key: digest}}; all engines must have the same keys."""
    names = sorted(digests)
    first = digests[names[0]]
    for other in names[1:]:
        if digests[other].keys() != first.keys():
            return dict(engines=[names[0], other], reason="different observation sets")
        for key in first:
            if digests[other][key] != first[key]:
                return dict(engines=[names[0], other], observation=key, digests=[first[key], digests[other][key]])
    return None
