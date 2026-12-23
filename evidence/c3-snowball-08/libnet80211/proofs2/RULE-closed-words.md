<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Rule for review: registered words do not leak through the escape closure ("closed_words")

Author: ctx-fix, 2026-12-22. Status: **for independent review**. The rule is opt-in, one registration
entry at a time (`"closed_words": true` in a dispatch/1 `"registered"` entry). Step 3c uses it for one
entry only: the IPC messages (`ieee80211_ioctl_process+0xa6`).

## 1. The problem it addresses

In step 3b ([CONTEXT-census.md](CONTEXT-census.md) §5), the 106 IPC handlers are registered at their
census writers (the stores to msg+4 in [ipc-census.txt](ipc-census.txt)), and the dispatcher site
resolves to them. They still come out leaky (`ext`). The first-escape trace of a two-pass diagnostic run
of the step-3b configuration (`PTSTO_DEBUG=esctype`, not evidence) shows the mechanism:

- the IPC message type (`--alloc ipc=372:24`) first escapes at `mesh_stop_recv+0x156`, reason
  `recv-stack-unknown`. That site is an OS-adapter queue receive into a stack slot whose item size the
  model does not know, so the received value (which may hold message pointers) goes through ESC;
- ptsto's escape closure then lets every word of the escaped object escape (`field-of-escaped`), the
  handler word msg+4 included, and each handler atom found there becomes leaky.

The other site named in §5, `ieee80211_ioctl+0xb8`, is that function's return: it is an external entry
whose return value (msg+12) the model cannot type, so it escapes there (`return-to-outside`), with the same
closure. Neither site stores a handler. Both are escapes of the message object itself; the handler words
leak only as its contents.

The registration rule of ruling (3) exempts a census writer's own store into an escaped table. It does not
cover a table object whose escape comes after the writers' stores, because the closure is computed at
the escape site, not at a writer.

## 2. The rule

A **registered word** of a `closed_words` table T is a heap word (object, offset) into which one of T's
census writer sites stores at a known offset (`REGWORD` lines in the run). When the model lets atoms
of such a word reach outside code (the escape closure of its object, or a later store into it while the
object is escaped), it drops a function atom g when both hold:

1. g is registered in T (stored by one of T's census writers), and T is not void;
2. no store at a site that is not one of T's writers ever put g into this word (`NONW`, a set that
   only grows; a store that adds g to `NONW` while the object is escaped lets g escape at once,
   even if the word already held it).

Every other atom of the word escapes as before: non-function atoms, unregistered functions, and functions
that also reach the word by other stores. Other words of the object, the object's smear, and copies of a
registered word into any other word are not affected. When T becomes void, its registered functions
leak again (`registration-void`, unchanged).

## 3. Why it is sound (and what it assumes)

The leak being dropped is the possibility that code outside the model reads the registered word and calls
the function it finds there. The rule therefore rests on one assumption about outside code:

**A-REGW.** Code outside the model that can read a registered word of T does not call the value it
reads there, and does not pass it on to something that calls it.

For the IPC messages, the outside code that can hold a message pointer is:

- the OS adapter (queue send and receive, free, semaphores): it copies or frees the item and calls no
  function pointer found in it (to be checked against the OS-adapter arity table and `ext_table.json`;
  question 3 below);
- ROM `ppTask` and `pp_post` (ROM-bound in retail): they hand the message to `g_config_func`, i.e.
  flash `ieee80211_ioctl_process`, the dispatcher; the call through msg+4 happens there, in flash
  (CONTEXT-census.md §5, step 1: `ieee80211_ioctl_process` is ppTask-only from step 1 on);
- ESP-IDF callers of `esp_wifi_ipc_internal` and of `ieee80211_ioctl`'s other external callers: they
  pass their own function and argument, which the registered handler `wifi_ipc_process` reads from
  other words; none of the 128 writer sites stores X, so no outside handler is registered at msg+4
  (step 3b: "106 registered, X replaced by the registered set", not "plus outside handlers").

A-REGW is the IPC case of what ruling (3) already accepts for registration tables ("outside code does not
write or call the table"), applied to the words of an escaped message rather than to a table global. It
is not a general A-EXT premise: it concerns one word per table, named by its writers, and it holds only
while the table is applied (the in-run checks still void it if the dispatcher observes an unregistered
function).

Why conditions 1 and 2 are both needed: the model's object types are merged (every 24-byte zeroing
allocation from OS-adapter slot 372 is `ipc`), so the word ipc+4 also stands for words of other objects. A function
that reaches ipc+4 only through T's writers is, in the program, only in IPC messages (the writer census
says where those stores go). A function stored there by any other site may be in some other object that
outside code calls through, so condition 2 keeps it leaky.

What the rule does not claim: anything about the contexts outside code itself runs in, about copies of
the handler word to other words (they leak as before: control `dcwcopy.S`), or about ROM code reading the
word through a pointer the model has lost (that is the step-2 / `--rom-elf` question, unchanged).

## 4. Controls and mutants

`../pointsto/controls-dispatch/run.sh` (all 36 checks pass; earlier controls unchanged):

| Case | Expected | Result |
|---|---|---|
| `dcw.S` + `cw.json` (writer store, then the message escapes) | r1 `ext,task:task_cw` | ok |
| `dcw.S` + `cw-closed.json` | r1 `task:task_cw` only; `REGWORD msg+4` | ok |
| + `dcwcopy.S` (registered word copied into word +8 of a published object) | r1 `ext,task:task_cw` | ok |
| + `dcwnonw.S` (r1 stored into msg+4 by a non-writer) | r1 `ext,task:task_cw` | ok |
| mutant 3: filter every word and ignore non-writer stores, run on `dcwcopy.S` | must differ | caught (r1 task-only) |
| mutant 4: non-writer stores not recorded, run on `dcwnonw.S` | must differ | caught (r1 task-only) |

## 5. Questions for the reviewer

1. Is A-REGW acceptable for the IPC message word msg+4, given the outside holders listed in §3?
2. Is condition 2 (any non-writer store of g into the word disables the filter for g there) strong
   enough with merged allocation types, or should the rule also require that the word's object type is
   allocated only by the posters (it is not: `ipc` is every 24-byte slot-372 allocation)?
3. The OS-adapter point in §3 is stated, not re-derived here: which adapter slots can receive an IPC
   message pointer, and that none of them calls a function pointer read from it, should be checked against
   the reviewed OS-adapter arity table and `ext_table.json`.
