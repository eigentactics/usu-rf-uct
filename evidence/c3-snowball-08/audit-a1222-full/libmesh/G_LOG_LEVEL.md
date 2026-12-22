<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# g_log_level's in-domain writers: 3 after esp_wifi_init, 0 or 3 before (a1222-fix ruling 2026-12-22)

Author: a1222-scmesh, 2026-12-22. The coordinator asked whether any public API can change `g_log_level`
after `esp_wifi_init`. Private-header setters don't count.

## Writer set

1. **Stores.** `g_log_level` is a 4-byte `.bss` word, so it is 0 at boot. Its only store is
   `esp_wifi_internal_set_log_level`+0xa (an instruction of kind sw, after a branch when 7 < (unsigned) a0). The relocation census over the
   17 pinned archives is in [audit-a1222/libmesh/README.md](../../audit-a1222/libmesh/README.md) item 1,
   repeated by audit A-1222-full fork mesh1. The other references are `lw`. The C3 ROM linker
   scripts don't name it.
2. **Callers of the writer.** ESP-IDF v6.1.1 (`grep -rn` over `components/`, sources and headers) has
   exactly one call: `components/esp_wifi/src/wifi_init.c:142`, in the `static` function
   `esp_wifi_set_log_level()`. The declaration is in `esp_private/wifi.h:766`, a private header, so it is
   not public API. An objdump relocation scan of every C3 library ESP-IDF links (esp_wifi, esp_phy,
   esp_coex, bt) finds no other `R_RISCV_CALL` to it.
3. **Callers of the static wrapper.** It is called once, from `esp_wifi_init()` (`wifi_init.c:460`),
   before `esp_wifi_init_internal()` installs the OS adapter.
4. **The value.** The wrapper passes a compile-time constant from `CONFIG_LOG_MAXIMUM_LEVEL`. Under
   the default sdkconfig that is `LOG_DEFAULT_LEVEL` (`LOG_MAXIMUM_EQUALS_DEFAULT`, default y), and
   `LOG_DEFAULT_LEVEL` defaults to INFO = 3 (`components/log/Kconfig.level`). So every
   `esp_wifi_init` stores 3.
5. **Runtime log APIs.** `esp_log_level_set("wifi"/"mesh", ...)` (the constructor
   `s_set_default_wifi_log_level`, or an app) changes ESP-IDF's per-tag filter. It never touches
   `g_log_level`.

## Result

| State | Values |
|---|---|
| before the first `esp_wifi_init` | 0 |
| the esp_wifi_init window (log stored, adapter not yet installed) | 3, with a NULL adapter |
| after `esp_wifi_init` (adapter installed; `g_osi_funcs_p` is never cleared) | 3 only |

So once the adapter is installed, the libmesh "level ≤ 2" arms are infeasible in a default build.
Before init, level 0 and 3 occur only with a NULL adapter.

## Screen change

`oracle/rv32/w5x_global_overrides.json` `g_log_level`:
- `values` [0, 3];
- `installed_values` [3], used when the case's `g_osi_funcs_p` is non-NULL;
- `twin` 3.

`targets._w5x_stub_domain` applies the joint rule both in its static check and in the path-sensitive
condition. Controls: `tools/test_w5x_stub_domain.py` `test_log_level_after_init_is_3` and
`test_log_level_before_init_is_0_or_3`. Twins in `domain_overrides.json` that set the level to 1 or 7
with the adapter installed now set 3. Every libmesh override digest was regenerated, and each case's
arguments and bytes were checked unchanged.

Bodies whose "level ≤ 2" arm had only post-init witnesses at levels 0..2 lose that arm. It stays
one-way, unproven debt: an infeasibility proof citing this note would make it count, after review.
The effect on libmesh is listed in the audit-a1222-full README.

libsmartconfig doesn't read `g_log_level` (its own `enable_log`, SnifGlob+24, is screened to {0, 1}).
libnet80211, libespnow and the other archives were not changed here.
