<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 81: the g_pm escape addendum (summary)

Reviewer: an independent Claude reviewer (coordinator-run), 2026-12-22. This file paraphrases the
verdict; the reviewer's own notes and runs stay in its scratch directory.

Subject: [ADDENDUM-gpm-escapes.md](ADDENDUM-gpm-escapes.md), which asks to re-approve
`pm_handle_tbtt_interval` 0x24 (review 43, `g_pm`+11) and `pm_coex_tbtt_process` 0x11e (review 46,
`g_pm`+15). Both were on strength_hold "re-review pending: g_pm escape rows (2026-12-22)".

## First pass (claude/gpm-close c35b46e6): CHANGES

The reviewer re-derived the writer sets of +11 and +15 and found no new writer. One defect blocked
approval: the classifier read the wrong register on flash tail-call rows. For a row with the text
`jr rX (tail or switch) aN` it took rX, the call register, as the argument. Every such row therefore
looked not-passed:
- 10 rows were timer objects passed to `_timer_disarm` or `_timer_arm_us` (timer-extent, not
  not-passed);
- one row was open: `pm_beacon_monitor_init` 0x66 passes `&g_pm` as the `parg` of `_timer_setfn`, a
  second timer-argument chain that the addendum did not cover.

The reviewer closed that row by hand and confirmed it with its own full-scope census carrying an extra
seed:
- the id-10 timer path ends in `pm_beacon_monitor_tbtt_timeout_process(&g_pm)`;
- that function reads the argument and does not pass anything derived from it on.

It asked for three things:
- a fixed register parse, with controls;
- the second chain and its seed, with a re-run census;
- corrected counts: not-passed 36, timer-extent 62, timer-arg-chain 2.

The rest it checked and accepted:
- the `--resolve`/`--seed` modelling of gpm_close_flow.py, with its own mutation control;
- the first timer chain, re-derived;
- the ROM entry census, re-run and mutated, plus an independent dead-body check;
- the ROM tail-call rows and their timer slots;
- the empty-stub table census, with a mutation;
- the gpio-debug exclusion;
- the remaining not-passed rows against the C3 slot arities.

## Re-check (claude/gpm-close f9c237f6; claude/romjr 055be64f): APPROVE

- **Register parse.** The fixed parse takes the last token of `jr …` rows and the leading register of
  `aN via rX` rows, and the ROM path uses the same function.
- **Second chain.** The addendum and `TIMER_ARG_CHAINS` describe it as the reviewer derived it.
- **Counts.** The committed counts match the reviewer's own run class for class.
- **Classifier control.** It passes, and it fails when the classifier is mutated back to the old
  parse.
- **claude/romjr.** Its one extra row, `pm_check_state` 0x50, is a stale a0 at slot 400
  `_coex_status_get(void)`, so it is correctly not-passed; 37 is correct there.

Verdict: re-approval of both sites; the holds are lifted.

| Body | Site | Verdict |
|---|---|---|
| `pm_handle_tbtt_interval` | 0x24 (`g_pm`+11) | approved (re-approval) |
| `pm_coex_tbtt_process` | 0x11e (`g_pm`+15) | approved (re-approval) |
