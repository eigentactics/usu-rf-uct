/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void mesh_clear_parent_candidate(void);

int wifi_mesh_parent_candidate_clear_progress(void *arg)
{
    (void)arg;
    mesh_clear_parent_candidate();
    return 0;
}
