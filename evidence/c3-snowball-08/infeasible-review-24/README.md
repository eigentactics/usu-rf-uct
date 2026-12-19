<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 24: mesh_add_invalid_rc +0xa, REJECTED (the site stays open)

The proof argued that the NULL arm of `bnez a1` at mesh_add_invalid_rc +0xa is infeasible, from an
invariant on the two parent AP lists (s_parent_idle_list, s_parent_map_list): following next (+112)
from the head reaches at least count non-NULL nodes. mesh_is_last_rc_existing's walk then passes
only non-NULL nodes.

An independent reviewer rejected it on 2026-12-18.
- **Accepted:** the sequential part.
  - The only writers are esp_mesh_ap_enqueue (a fresh node linked at the head, then the count
    incremented, only on the allocation-success path) and esp_mesh_ap_list_clear.
  - The 8-bit count wraps only downward.
- **Not accepted:** the concurrency part. A concurrent clear can leave count > chain length. In
  domain, a list clear can overlap the network task's use of the list without passing through
  undefined behaviour.

Outcome:
- mesh_add_invalid_rc +0xa stays an open (partial) arm.
- "It would fault first" is not an infeasibility basis (coordinator ruling), so the site cannot be
  closed that way either.
- The exclusion of executions through retail undefined behaviour is the coordinator's ruling,
  recorded in COORDINATOR-NOTES.md. It is not a finding of review 22.

The proof and the reviewer's working files are kept outside the repository.
