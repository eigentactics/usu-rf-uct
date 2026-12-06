#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Install or update the board queue runner on this rig host from a commit of this repo.
#   tools/boardq-install.sh [COMMIT]   (default HEAD; run from the repo on the rig host)
# The runner uses a frozen copy of tools/ so worktree edits never change a running queue.
set -euo pipefail
cd "$(dirname "$0")/.."
commit=$(git rev-parse --short "${1:-HEAD}")
home=${BOARDQ_HOME:-$HOME/.local/share/c3-boardq}
tool="$home/tool/$commit"
if [[ ! -d $tool ]]; then
    mkdir -p "$tool.partial"
    git archive "$commit" analysis | tar -x -C "$tool.partial"
    mv "$tool.partial" "$tool"
fi
ln -sfn "$commit" "$home/tool/current"
[[ -f $home/rigs.json ]] || echo "Create $home/rigs.json (see tools/boardq-rigs.example.json)" >&2
# Lingering keeps /run/user/$UID (the lock directory) when nobody is logged in.
loginctl show-user "$USER" -p Linger | grep -q yes || sudo loginctl enable-linger "$USER"
sed -e "s|@USER@|$USER|" -e "s|@HOME@|$HOME|" -e "s|@UID@|$(id -u)|" tools/boardq.service |
    sudo tee /etc/systemd/system/boardq.service > /dev/null
sudo systemctl daemon-reload
sudo systemctl enable --quiet boardq.service
sudo systemctl restart boardq.service
echo "boardq runner at $commit"
