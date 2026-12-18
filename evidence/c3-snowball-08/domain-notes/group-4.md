<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh domain notes, group 4 (partial bodies whole after narrowing, 2026-12-18)

Arm tags (LOG, TOPO, MALLOC) as defined in group-3.md. Offsets are retail offsets into the pinned
libmesh.a and libnet80211.a. The osi slots follow ESP-IDF wifi_os_adapter.h:
- +72 _mutex_create
- +80 _mutex_delete
- +92 _queue_create
- +96 _queue_delete
- +124 _event_group_create

Every arm below is counted both ways in the c3-snowball-08 receipts. Each arm's in-domain witness is
named.

## Mechanical only

- esp_mesh_send_rtable_request: 0x14 LOG.
- esp_mesh_get_optlen: 0xc LOG; 0x70 TOPO.
- mesh_malloc_rmv_announcement: 0x20 TOPO; 0x48 MALLOC; 0x68 TOPO.

## esp_mesh_create_mbox (mbox = {+0 queue, +4 mutex, +8 flags})

- 0x16: LOG.
- 0x7e `beqz` on the _queue_create return (osi+92): heap exhaustion (ruling of 2026-12-18).
- 0x86 flags bit 0, the "create a mutex" flag:
  - esp_mesh_start +0x152..+0x164 sets bit 0 on mesh_myself_mbox before its create_mbox call
    (+0x168).
  - mesh_tcpip_mbox (+0x180) and mesh_xmit_state_mbox (+0x198) are .bss. The address-of store
    scan (addrscan.py over mesh.o, the only member that names these mboxes) finds the flags-byte
    writers:
    - the bit-0 set above;
    - esp_mesh_stop's clears (+0x31c, +0x392, +0x4b4);
    - mesh_recv +0xce/+0x11a/+0x17a and esp_mesh_send +0x46c/+0x496, which only `ori 2` / `andi -3`
      (bit 1).
  - So bit 0 is set only on mesh_myself_mbox. esp_mesh_stop clears all three words of each mbox
    (+0x314..+0x31c, +0x38a..+0x392, +0x4ac..+0x4b4).
  - Both arms are in domain on any esp_mesh_start.
- 0x96 `bnez` on the _mutex_create return (osi+72): heap exhaustion.

## esp_mesh_free_mbox

esp_mesh_stop (public) needs only g_is_mesh_inited (+0x1c), not the started flag. From +0x7e to the
free_mbox(mesh_myself_mbox) call at +0x304, the only branches are:
- the _event_group_create result at +0xa6 (osi+124; it succeeds unless the heap is exhausted);
- log guards.

The arms:
- 0x14: LOG.
- 0x6c `beqz` on the queue word (+0):
  - non-NULL after a successful esp_mesh_start;
  - NULL on esp_mesh_init then esp_mesh_stop with no start (the .bss mbox, or one esp_mesh_stop has
    cleared);
  - NULL also when esp_mesh_start's queue create failed (create_mbox stores the NULL return at +0x7a).
- 0x86 flags bit 0: set on mesh_myself_mbox after esp_mesh_start (+0x15a). It is clear on init then
  stop, and on mesh_tcpip_mbox (+0x37a).
- 0x8a `beqz` on the mutex word (+4):
  - non-NULL after a successful start;
  - NULL with bit 0 set when esp_mesh_start's _mutex_create fails:
    1. create_mbox stores the NULL return at +0x94, deletes the queue and zeroes +0 (+0xa4), but
       leaves bit 0 set;
    2. esp_mesh_start returns 0x4007 (+0x170 -> +0x122);
    3. the application calls esp_mesh_stop.
  - The NULL witness depends on heap exhaustion.

## mesh_set_ie_crypto_config (libmesh; called only by libnet80211's two progress functions)

The callers are wifi_mesh_ie_crypto_funcs_set_progress (+0x1e) and wifi_mesh_ie_crypto_key_set_progress
(+0x36), posted by esp_mesh_set_ie_crypto_funcs_internal and esp_mesh_set_ie_crypto_key_internal.
- **funcs path:** the 32-byte key area is zeroed (memset 32), and +32 holds the public
  esp_mesh_set_ie_crypto_funcs argument.
  - esp_mesh.h documents that the argument may be NULL ("mesh IE is no longer encrypted").
  - libmesh's esp_mesh_set_ie_crypto_funcs does not test it.
- **key path:** memset 36 (so +32 is NULL), then a copy of the public esp_mesh_set_ie_crypto_key key.
  - The key is an ASCII key of length 8..64 (esp_mesh.h; checked at +0xc6..+0xd0).
  - Its first byte is not NUL, so strnlen > 0.

The arms:
- 0xe `beqz s1` (+32): non-NULL on the funcs path with functions; NULL on the key path, or on the
  funcs path with NULL.
- 0x2e `beqz` on strnlen(key, 32): 0 on the funcs path; > 0 on the key path.
- 0x5c `bnez s1`: reached only when strnlen is 0, so only on the funcs path. Both arms come from the
  public argument (functions or NULL).

## ieee80211_vnd_mesh_quick_get (libmesh; called only by libnet80211 wifi_mesh_ie_get_progress)

The ioctl is posted by esp_wifi_vnd_mesh_get(ie, a1). The progress function passes ie (+12) and
a1 (+20).
- 0x1e `beqz` on esp_mesh_appie:
  - esp_mesh_appie is defined in libnet80211 ieee80211_mesh_quick.o.
  - ieee80211_mesh_quick_init stores the same allocated pointer to ic+116 (+0xd0) and to
    esp_mesh_appie (+0xee). ieee80211_mesh_quick_deinit zeroes both (+0x56, +0x64).
  - esp_wifi_vnd_mesh_get tests ic+116 in the caller's task (+0x2a), before ieee80211_ioctl runs
    the progress function.
  - So the NULL arm is the deinit race between that test and the progress function. It is in domain
    by the deinit-race ruling. The non-NULL arm is any mesh IE read.
- 0x38: TOPO.
- 0x3a `beqz s0` (a1): the libmesh callers pass 0 (esp_mesh_get_total_node_num +0x14, and nine
  others) or a stack buffer (esp_mesh_ie_monitor +0x1c, esp_mesh_print_route_table +0x14). Both arms
  are in domain.

## Held (not in this group)

- esp_mesh_free_context 0x6e: the context's data word. esp_mesh_create_context never returns a
  context with a NULL data word (it frees and fails at +0x5c..+0x68). The NULL arm needs a writer
  that clears +0 on a live context, which is not yet identified.
- mesh_select_parent_try_rssi and mesh_select_set_ignore: never-executed sites remain.
