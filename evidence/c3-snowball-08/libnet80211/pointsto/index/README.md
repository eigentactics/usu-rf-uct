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
- under A-TIDX, the load returns only what the 25 slots hold, and `g_ic` no longer escapes at
  `ieee80211_crypto_decap+0x9e`. By the 2026-12-21 ruling, A-TIDX is not a bare premise, so that result is
  diagnostic only (`--tidx-sites all`). In the default configuration this site is refused (see "Results").

## Assumption A-TIDX (ruling 2026-12-21: not a bare premise)

A-TIDX: an index that addresses a declared table stays inside that table. By default it is applied nowhere.
`--tidx-sites FILE` applies it only at the listed sites, each of which needs its own proof; `all` is a diagnostic
mode. Either way, and every site prints a `TIDX site table bounded|applied|refused` line. On the C3 run, the
`g_ic+320` sites are:

| Site | Index | Status |
|---|---|---|
| `ieee80211_get_key`, `ieee80211_set_key`, `clear_ic_key` | parameter, guard `idx <= 24` | bounded (no assumption) |
| `ieee80211_crypto_decap+0x90` | a byte (lbu) | A-TIDX; held (private), see coordinator |
| `cnx_node_alloc+0xd8`, `+0xec`; `cnx_node_remove+0x80`, `+0x96`; `offchan_txop_start+0x1de` | vap byte +308 | A-TIDX |

The vap-byte sites could be proved by a census of the writers of those bytes. That census is a heap-field lemma
about vap, which is itself in ESC (see below), so it cannot be written yet.
The decap site is held (private); see coordinator.
The default (`none`) numbers are the evidence-grade ones. The `all` numbers are diagnostic: they show what the
assumption would buy.

## Results

All runs use the pt-types option set and inputs (`../types/README.md`, "Reproduction"): rev3 ROM bodies,
`--ext-table`, `--merge-writes`, and `--exact-ret --fnptr --entry-refs --auto-alloc --zero-init --copy-exact`.
"Index" adds `--index --gtable g_ic:320:4:25`.

**First escapes** (`PTSTO_DEBUG=esctype`, after two global passes; build host):

| | pt-types | index |
|---|---|---|
| `G-ESC g_ic` | `ieee80211_crypto_decap+0x9e` indirect-unresolved | `hostap_input+0x64` spill-to-escaped-stack |
| vap | `wifi_create_softap+0x4c` global-content-escaped | the same site and reason (now via the hostap_input root) |
| node | `wifi_create_softap+0x6c` field-of-escaped | the same |
| ebd.eb | `ppTxFragmentProc+0x28e` store-through-untracked | `pp_attach+0xe6` store-through-untracked |

The index runs above applied A-TIDX everywhere (the default before the ruling), so the decap result is diagnostic.
The `g_ic`, vap, node and eb first escapes are the same in the default configuration (`none`). The pass-1 first
escapes are identical, and `g_ic` already escapes at `hostap_input+0x64` in pass 1, before decap is reached. Under
`all` the decap call resolves through the key table. Under `none` the byte index is clipped to `g_ic` (offsets
320..756) and is expected to stay unresolved; this was not measured past pass 1. Its new first escape is
`hostap_input+0x64` (`sw a5,24(sp)` with a5 = `&g_ic`). The frame counts as escaped because `sp+40` was passed
at `+0x56` to `wifi_get_macaddr`, an analysed function. The model's existing rule is that a stack address passed
to any callee escapes the whole frame (`stack-escape`, then `spill-to-escaped-stack`). That root belongs to the
stack/channel lanes (pt-channels, pt-arity), not to table precision. vap's and node's first escapes do not move:
they follow `g_ic` from whichever root makes it escape.

**Candidate writers after one global pass** (lower bounds, as in `../types/README.md`):

| Field | pt-types | index | Root escapes only (diag), pt-types | Root escapes only (diag), index |
|---|---|---|---|---|
| vap+312 | 786 | 711 | 398 | 393 |
| vap+324 | 784 | 709 | 396 | 391 |
| node+0 | 723 | 647 | 340 | 332 |
| g_ic+16 | 767 | 523 | 586 | 382 |
| ebd+4 (eb+4) | 1,152 | 898 | 497 | 408 |
| ebd+64 | 1,150 | 897 | 497 | 408 |
| ebd+76 | 1,149 | 895 | 493 | 401 |

The pt-types diag column reproduces `../types/README.md` exactly. Do not read the one-pass index columns as the
table's effect alone: with `--index`, arithmetic on a value not yet reached stays unreached instead of becoming X
(`../CHANGES.md`). After one pass, `ieee80211_crypto_decap` has not been reached yet (no TIDX line for it). The
one-pass diag numbers with `--tidx-sites /dev/null` are identical to those with `all`. Root escape sites of vap
after one pass (diag): 844 with pt-types, 822 with index. indirect-unresolved goes from 209 to 201 and
store-through-untracked from 117 to 105; global-content-escaped goes up, from 89 to 96.

**Fixpoint: not reached.** On a 123 GB build host, under CPython, pass 2 takes about 20 minutes with either configuration
(ESC 202 for pt-types, 199 for index). The index run was still in pass 3 after 45 minutes at 85 GB and was
stopped. Two `--max-passes 2` runs were stopped by a memory guard after pass 2, in the output stage (above 85 GB),
so the pass-2 writer counts are missing; their first escapes are the table above. vap, node and every eb
sub-object are still in ESC from the first pass, so no lemma closes.

## Verdict

Element-level precision works where the guards bound the index (key-table get/set/clear; controls). The decap call
resolves only under A-TIDX, which is diagnostic by ruling. `g_ic`'s first escape is now a stack-model root,
`hostap_input+0x64`, in both configurations. No lemma closes yet. vap and node still enter ESC through `g_ic` at
`wifi_create_softap`, and eb through `pp_attach`. No PROOF file is written. A-TIDX at the five vap-byte sites
would need per-site proofs. The decap site stays held.

## Controls

`controls-index.sh` (`c_idx.S`), 31 checks. Without `--index` all nine table calls are unresolved. With it:

- Positives resolve:
  - `f_guard`: bounds check;
  - `f_mask3`: `andi 3`;
  - `f_loop`: `for i < 4`, which needs the forward-edge non-widening;
  - `f_swap`: base and index swapped between the edges;
  - `f_byte`: byte index; resolves only with A-TIDX applied at its site (listed, or `all`). It stays unresolved by default.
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
`--tidx-sites /dev/null` for the configuration without A-TIDX). Run fixpoints on the largest build host; they take 30 to 55 GB
under CPython.
