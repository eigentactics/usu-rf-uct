# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The include closure of a candidate source, for remote grading (issue 5, s3-oracle-fix).

    python3 -B bundle.py CANDIDATE.c OUT.tar      prints the candidate's path inside the tar

remote_grade.sh sends the candidate and every file it includes with quotes (#include "...", resolved from the including
file's directory, transitively) to the grading host, under their paths relative to the common directory of them all, so
the compiler finds them where it would locally.  An include that is not a file, or that lies outside the candidate's
repository, is refused (exit 2) with a message saying to send a self-contained source.  System includes (<...>) are
the toolchain's and are not sent.
"""
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

INCLUDE = re.compile(r'\s*#\s*include\s*"([^"]+)"')


class Refused(Exception):
    pass


def closure(candidate):
    """[candidate, its quoted includes, theirs, ...] as resolved paths; Refused if one is missing or outside the repo."""
    start = Path(candidate).resolve()
    done = subprocess.run(["git", "-C", str(start.parent), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    top = Path(done.stdout.strip()).resolve() if done.returncode == 0 and done.stdout.strip() else start.parent
    seen, work = [], [start]
    while work:
        path = work.pop()
        if path in seen:
            continue
        seen.append(path)
        for line in path.read_text(errors="replace").splitlines():
            found = INCLUDE.match(line)
            if not found:
                continue
            target = (path.parent / found.group(1)).resolve()
            if top not in target.parents:
                raise Refused(f"{path.name} includes \"{found.group(1)}\", which is outside the repository; send a self-contained source")
            if not target.is_file():
                raise Refused(f"{path.name} includes \"{found.group(1)}\", which is not a file; send a self-contained source")
            work.append(target)
    return seen


# Public tree: (this tree, the development tree the grades were recorded in) for repository-root-relative paths.
GRADED_LAYOUT = (("oracle/xtensa/oracle/", "ports/esp32s3/oracle/"), ("oracle/xtensa/oracle-proto/", "ports/esp32s3/oracle-proto/"),
                 ("targets/esp32s3/", "ports/esp32s3/"), ("targets/esp32c3/baseline/", "baseline/"))


def graded_name(rel):
    """REL as it was named when graded (a path relative to the repository root only changes here)."""
    for here, there in GRADED_LAYOUT:
        if rel.startswith(here):
            return there + rel[len(here):]
    return rel


def closure_sha256(candidate):
    """The SHA-256 of the include closure: of each file's path relative to the common directory and its own SHA-256,
    in order of the paths (the ledger's `source_closure_sha256`; the candidate alone if it includes nothing)."""
    import hashlib
    files = closure(candidate)
    root = Path(os.path.commonpath([str(path.parent) for path in files]))
    lines = sorted(f"{graded_name(path.relative_to(root).as_posix())} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"
                   for path in files)
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def write(candidate, out):
    """Write the tar; return the candidate's path inside it."""
    files = closure(candidate)
    root = Path(os.path.commonpath([str(path.parent) for path in files]))
    with tarfile.open(out, "w") as tar:
        for path in files:
            tar.add(str(path), arcname=str(path.relative_to(root)), recursive=False)
    return str(files[0].relative_to(root))


if __name__ == "__main__":
    try:
        print(write(sys.argv[1], sys.argv[2]))
    except Refused as refused:
        print(f"REFUSED: {refused}", file=sys.stderr)
        raise SystemExit(2)
