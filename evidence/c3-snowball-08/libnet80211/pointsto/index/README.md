<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Indexed global tables (pt-index)

Lane: claude/pt-index, branched from claude/pt-types (4773341c), 2026-12-21. The sibling lane claude/pt-channels
(OS-adapter channels) changes other paths of `ptsto.py`. Every change here is behind `--index` (see
`../CHANGES.md`, "claude/pt-index"). For independent review. Nothing here is in `tools/infeasible_sites.json`,
and there is no PROOF file: see "Verdict".

## What it fixes

pt-types left one root escape that no type could fix. `ieee80211_crypto_decap` loads the key from `g_ic`'s key table at
`g_ic + 4*(80 + idx)` and calls through it (`+0x92 lw s0,0(a5)`, `+0x96 lw a5,160(s0)`, `+0x9c lw a5,20(a5)`,
`+0x9e jalr a5`). An add of an unknown index gave "any offset of g_ic" plus X, so the call was unresolved, its
arguments (including `&g_ic` in a4) escaped, and vap's first escape became `wifi_create_softap+0x4c` (the store of
the new vap into `g_ic+20`).

With `--index --gtable g_ic:320:4:25`:

- the index is a range. Here a byte (`lbu`, 0..255), so the slot address is `g_ic + 320 + 4*i` for 0 <= i <= 255.
- `.L36` receives base and index swapped between its two incoming edges (a5/a4 on one, a4/a5 on the other). The
  add there is evaluated once per edge. Without that, the joined state pairs base with base.
- the range starts at element 0 of the declared key table (`g_ic+320`, 25 words). The table's size comes from the
  `idx <= 24` guards in `ieee80211_get_key`, `ieee80211_set_key` and `clear_ic_key`. The range runs past `g_ic`
  (760 bytes), so it stays inside the table only under A-TIDX at this site.
- the load returns only what the 25 slots hold, and `g_ic` no longer escapes at `ieee80211_crypto_decap+0x9e`.

## Assumption A-TIDX (needs a ruling, per site)

A-TIDX: an index that addresses a declared table stays inside that table. `--tidx-sites FILE` applies it only at
the listed sites, and every site prints a `TIDX site table bounded|applied|refused` line. On the C3 run, the
`g_ic+320` sites are:

| Site | Index | Status |
|---|---|---|
| `ieee80211_get_key`, `ieee80211_set_key`, `clear_ic_key` | parameter, guard `idx <= 24` | bounded (no assumption) |
| `ieee80211_crypto_decap+0x90` | a byte (lbu) | A-TIDX; held (private), see coordinator |
| `cnx_node_alloc+0xd8`, `+0xec`; `cnx_node_remove+0x80`, `+0x96`; `offchan_txop_start+0x1de` | vap byte +308 | A-TIDX |

The vap-byte sites could be proved by a census of the writers of those bytes. That census is a heap-field lemma
about vap, which is itself in ESC (see below), so it cannot be written yet.
The decap site is held (private); see coordinator.
Until a ruling, the `--tidx-sites /dev/null` numbers are the evidence-grade ones. The `all` numbers show what the
assumption would buy.

## Results

RESULTS_PLACEHOLDER

## Controls

`controls-index.sh` (`c_idx.S`), 31 checks. Without `--index` all nine table calls are unresolved. With it:

- Positives resolve:
  - `f_guard`: bounds check;
  - `f_mask3`: `andi 3`;
  - `f_loop`: `for i < 4`, which needs the forward-edge non-widening;
  - `f_swap`: base and index swapped between the edges;
  - `f_byte`: byte index; resolves only with A-TIDX applied at its site.
- Negatives stay unresolved:
  - `f_wrong`: an injected wrong index, the same guard but the base off by 3 elements;
  - `f_inverted`: inverted guard;
  - `f_mask7`: mask too wide;
  - `f_loop5`: `i <= 4`, off by one.
- `TIDX` lines: `f_byte` is refused under `/dev/null` and applied when listed. `f_guard` is bounded.
- An element-set store (`f_store`) is a writer of `g_st+20` and not of `g_st+40`.
- Mutation check: with the per-edge add disabled, `f_swap` and the guarded positives fail (6 FAIL lines).

`../controls/run.sh`, `../node/controls/run.sh`, `../eb/controls-eb.sh`, `../types/controls-types.sh` and
`../ext/run.sh` pass unchanged.

## Reproduction

The same inputs and options as `../types/README.md`, plus `--index --gtable g_ic:320:4:25` (and
`--tidx-sites /dev/null` for the configuration without A-TIDX). Run fixpoints on maldoror; they take 30 to 55 GB
under CPython.
