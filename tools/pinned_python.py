# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Small bootstrap shared by scripts that must run in their PEP 723 environment."""

import os
from pathlib import Path
import sys


def uv_script_command(script, arguments, environ=None):
    """The uv re-exec command, or None when uv already launched this script."""
    environ = os.environ if environ is None else environ
    if int(environ.get("UV_RUN_RECURSION_DEPTH", "0")) > 0:
        return None
    return ["uv", "run", "--script", str(Path(script).resolve()), *arguments]


def reexec_uv_script(script, arguments=None):
    """Replace this process with uv's pinned PEP 723 environment when needed."""
    command = uv_script_command(script, sys.argv[1:] if arguments is None else arguments)
    if command is not None:
        os.execvp(command[0], command)
