#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Replay checker for CONSTRUCTION-mt_get_key_idx-0x3a-v2.md (mask-bit leak through esp_now_del_peer).

It models, at the granularity the construction needs, the retail v6.1.1 code that touches the ESP-NOW
key masks and counters, and a single-core FreeRTOS scheduler (fixed priorities, preemption, mutex
priority inheritance, xTaskAbortDelay, ready lists ordered as vListInsertEnd / listGET_OWNER_OF_NEXT_ENTRY
order them). The construction's schedule is then replayed: application tasks L, H and A, with two
interrupts per leak cycle. The checker asserts:

  * after the schedule, bits 0..24 are set in the interface masks (any chosen per-index interface);
  * the peer count and encrypted count are the retail-consistent values (one live encrypted peer);
  * one more encrypted esp_now_add_peer passes the peer-count check (P <= 19) and the encrypted-count
    check (E < 7, the default CONFIG_ESP_WIFI_ESPNOW_MAX_ENCRYPT_NUM), and mt_get_key_idx's loop is
    exhausted (every ieee80211_mt_key_is_mask call answers 1 on interface 0, or 0 then 1), returning 0xffff;
  * no modelled assert-hang (mt_add_peer 0x340/0x380/0x3c0/0x42a) fires and no freed node is touched.

Negative controls (each must FAIL to reach the arm, or the checker is not discriminating):
  * the A interrupt lands before the load at ieee80211_mt_key_set_mask 0x16 or after the store at 0x1a;
  * A never aborts H (H waits for the lock, so its delete runs after L's store);
  * a mutant ready-list order that resumes L before H after the abort;
  * purely sequential adds (no concurrency) mask at most 7 indices.

It also re-runs review 70's one-level lost-increment DP (route (a), espnow_max_encrypt_num) for limits 7..9.

  python3 evidence/c3-snowball-08/audit-a1222/libespnow/keyidx_leak_sim.py [--verbose]

Exit status 0 iff the construction reaches the arm and every control behaves as stated.
Retail offsets cited below are section offsets in libespnow.a (manatick.o, espnow.o) and libnet80211.a
(ieee80211_supplicant.o), archive SHA-256 as pinned in sdk/c3-radio-archives.sha256.
"""
import random
import sys
from functools import lru_cache

NKEYS = 25            # mt_get_key_idx scans 24..0 (li s0,24 / li s1,-1)
PEER_MAX_CHECK = 19   # mt_add_peer 0x5c..0x64: li a5,19; bge a5,P -> continue, else ESP_ERR_ESPNOW_FULL
ENC_LIMIT = 7         # g_wifi_menuconfig+80 = cfg+140 = CONFIG_ESP_WIFI_ESPNOW_MAX_ENCRYPT_NUM default 7
NO_KEY = 0xFFFF
ESP_OK, ESP_ERR_ESPNOW_FULL, ESP_ERR_ESPNOW_NOT_FOUND, ESP_ERR_ESPNOW_EXIST = 0, 0x3068, 0x3069, 0x306B


class Hang(Exception):
    pass


class UB(Exception):
    pass


# ---------------------------------------------------------------- retail state model
class Node:
    def __init__(self, mac, ifidx, enc):
        self.mac, self.ifidx, self.enc, self.key, self.freed = mac, ifidx, enc, None, False


class Stack:
    """g_mt (manatick.o .LANCHOR0): +28 head, +32 tail, +36 peer count P, +40 encrypted count E.
    g_ic+456+4*i: ESP-NOW key mask of interface i (ieee80211_mt_key_{is,set,clear}_mask)."""

    def __init__(self, enc_limit=ENC_LIMIT):
        self.peers = []          # list order == g_mt list order
        self.P = 0
        self.E = 0
        self.mask = [0, 0]
        self.enc_limit = enc_limit
        self.is_mask_log = []    # (ifidx, k, answer) of the last mt_get_key_idx
        self.arm_0x3e = 0        # times mt_get_key_idx fell through 0x3a -> 0x3e

    def is_mask(self, i, k):
        return 1 if self.mask[i] >> k & 1 else 0

    def get_key_idx(self):
        """mt_get_key_idx.constprop.0: for k = 24..0, is_mask(0,k) then is_mask(1,k); first k free on both."""
        self.is_mask_log = []
        for k in range(NKEYS - 1, -1, -1):
            a0 = self.is_mask(0, k)
            self.is_mask_log.append((0, k, a0))
            if a0:
                continue
            a1 = self.is_mask(1, k)
            self.is_mask_log.append((1, k, a1))
            if a1:
                continue
            return k
        self.arm_0x3e += 1           # 0x3a bne not taken -> 0x3e
        return NO_KEY


def add_peer(st, mac, ifidx, lock, trace):
    """esp_now_add_peer (espnow.o) -> mt_add_peer (manatick.o) -> mt_set_lmk, encrypted peer.
    Generator: yields scheduler requests; ('pt', label) marks an instruction boundary where an
    interrupt may be taken."""
    ok = yield ('take', lock)                    # esp_now_add_peer 0x7e..0x80: result ignored
    trace.append(('add-take', mac, ok))
    yield ('pt', 'add:locked')
    if not st.P <= PEER_MAX_CHECK:               # mt_add_peer 0x5c
        yield ('give', lock)
        return ESP_ERR_ESPNOW_FULL
    if any(n.mac == mac for n in st.peers):      # mt_is_peer_exist 0x13c
        yield ('give', lock)
        return ESP_ERR_ESPNOW_EXIST
    if not st.E < st.enc_limit:                  # 0x1da..0x1e4 blt E, menuconfig+80
        yield ('give', lock)
        return ESP_ERR_ESPNOW_FULL
    node = Node(mac, ifidx, True)                # +360 alloc 28, +360 alloc 192 key state
    yield ('pt', 'set_lmk:before_key_idx')
    k = st.get_key_idx()                         # mt_set_lmk 0x38
    if k == NO_KEY:                              # mt_set_lmk 0x46 -> 0x140: returns 0x3068
        yield ('give', lock)
        return ESP_ERR_ESPNOW_FULL
    # ieee80211_mt_key_set_mask(ifidx, k): 0x16 lw a1,8(a5); 0x18 or; 0x1a sw a1,8(a5)
    yield ('pt', 'set_mask:0x16')                # interrupt taken before the load (mepc = 0x16)
    w = st.mask[ifidx]                           # lw  0x16
    yield ('pt', 'set_mask:0x18')                # interrupt after the load, before the store
    st.mask[ifidx] = w | (1 << k)                # sw  0x1a
    yield ('pt', 'set_mask:0x1c')                # interrupt after the store
    node.key = k                                 # mt_set_lmk 0x5a/0x5e; ic_set_key 0x110
    # link at 0x2fc: head/tail re-read here (no pointer held across set_lmk)
    if not st.peers:                             # head == 0
        if st.P != 0:                            # 0x342 -> 0x380 hang
            raise Hang('mt_add_peer 0x380: empty list with P != 0')
        if st.E != 0:                            # 0x382 -> 0x3c0 hang
            raise Hang('mt_add_peer 0x3c0: empty list with E != 0')
    st.peers.append(node)
    p = st.P                                     # 0x3d2 lw
    yield ('pt', 'P:0x3d8')
    st.P = p + 1                                 # 0x3da sw
    e = st.E                                     # 0x3e4 lw
    yield ('pt', 'E:0x3e8')
    st.E = e + 1                                 # 0x3ea sw
    yield ('give', lock)                         # esp_now_add_peer 0xdc..0xde
    return ESP_OK


def del_peer(st, mac, lock, trace):
    """esp_now_del_peer (espnow.o) -> mt_del_peer (manatick.o) -> mt_clear_lmk."""
    ok = yield ('take', lock)                    # esp_now_del_peer 0x7e..0x80: result ignored
    trace.append(('del-take', mac, ok))
    for n in st.peers:
        if n.mac == mac:
            break
    else:
        yield ('give', lock)
        return ESP_ERR_ESPNOW_NOT_FOUND
    st.peers.remove(n)                           # 0x8c..0x10c unlink
    if n.key is not None:                        # 0xa4 lw a5,20(s0); beqz
        w = st.mask[n.ifidx]                     # ieee80211_mt_key_clear_mask 0x10 lw
        st.mask[n.ifidx] = w & ~(1 << n.key)     # 0x1e sw
        st.E -= 1                                # 0xc2..0xc6
    n.freed = True
    st.P -= 1                                    # 0xe2..0xe6
    r = yield ('give', lock)                     # non-holder give fails without effect
    trace.append(('del-give', mac, r))
    return ESP_OK


# ---------------------------------------------------------------- FreeRTOS model (single core)
class ReadyList:
    """List_t with xListEnd sentinel and pxIndex; vListInsertEnd inserts before pxIndex;
    listGET_OWNER_OF_NEXT_ENTRY advances pxIndex (skipping the sentinel) and returns its owner."""
    END = object()

    def __init__(self):
        self.items = [self.END]
        self.index = 0

    def insert_end(self, t):
        self.items.insert(self.index, t)
        self.index += 1

    def remove(self, t):
        i = self.items.index(t)
        self.items.pop(i)
        if i < self.index:
            self.index -= 1
        elif i == self.index:        # uxListRemove: pxIndex pointed at t -> t's previous item
            self.index = (i - 1) % len(self.items)

    def next_owner(self):
        assert len(self.items) > 1
        while True:
            self.index = (self.index + 1) % len(self.items)
            if self.items[self.index] is not self.END:
                return self.items[self.index]

    def __contains__(self, t):
        return t in self.items


class Mutex:
    def __init__(self):
        self.holder, self.count, self.waiters = None, 0, []


class Task:
    def __init__(self, name, prio, prog):
        self.name, self.base, self.prio, self.prog = name, prio, prio, prog
        self.state = 'ready'
        self.waiting_on = None
        self.aborted = None        # the Mutex whose wait was aborted, until the task runs again
        self.inherited_from = None
        self.pending = None        # value to send into the generator on resume
        self.done = False


class Kernel:
    def __init__(self, ready_order='freertos'):
        self.ready = {}
        self.current = None
        self.events = {}           # binary semaphores given by app ISRs: name -> (count, waiter)
        self.isr_hooks = []        # (task name, point label, predicate) -> event name
        self.log = []
        self.ready_order = ready_order

    def rl(self, p):
        return self.ready.setdefault(p, ReadyList())

    def make_ready(self, t):
        t.state = 'ready'
        self.rl(t.prio).insert_end(t)

    def unready(self, t):
        self.rl(t.prio).remove(t)

    def set_prio(self, t, p):
        if t.prio == p:
            return
        if t.state == 'ready':
            self.unready(t)
            t.prio = p
            self.rl(p).insert_end(t)
        else:
            t.prio = p

    def select(self):
        for p in sorted(self.ready, reverse=True):
            if len(self.ready[p].items) > 1:
                if self.ready_order == 'mutant-L-first':     # control: wrong order after abort
                    cands = [x for x in self.ready[p].items if x is not ReadyList.END]
                    for x in cands:
                        if x.name == 'L':
                            return x
                return self.ready[p].next_owner()
        return None

    # app ISR: give event `ev` (xSemaphoreGiveFromISR + portYIELD_FROM_ISR)
    def isr_give(self, ev):
        self.log.append(('isr', ev))
        waiter = self.events.get(ev)
        if isinstance(waiter, Task):
            self.events[ev] = None
            waiter.pending = True
            self.make_ready(waiter)
        else:
            self.events[ev] = 1

    def run(self, tasks, max_steps=10**6):
        self.tasks = {t.name: t for t in tasks}
        for t in tasks:
            self.make_ready(t)
        t = self.select()
        steps = 0
        while t is not None:
            steps += 1
            if steps > max_steps:
                raise RuntimeError('step limit')
            if t is not self.current:
                self.log.append(('run', t.name, t.prio))
            self.current = t
            if t.aborted is not None:
                self.resume_take(t)
            try:
                req = t.prog.send(t.pending)
            except StopIteration:
                t.done = True
                self.unready(t)
                t = self.select()
                continue
            t.pending = None
            kind = req[0]
            if kind == 'pt':
                self.log.append((t.name, req[1]))
                for hook in self.isr_hooks:
                    if hook[0] == t.name and hook[1] == req[1] and hook[2]():
                        self.isr_give(hook[3])
                # preemption: a ready task with higher priority than t runs now
                top = max((p for p in self.ready if len(self.ready[p].items) > 1), default=-1)
                if top > t.prio:
                    t = self.select()
                continue
            if kind == 'wait':                     # xSemaphoreTake(ev, portMAX_DELAY) on an app semaphore
                ev = req[1]
                if self.events.get(ev) == 1:
                    self.events[ev] = None
                    t.pending = True
                    continue
                self.events[ev] = t
                t.state = 'blocked'
                self.unready(t)
                t = self.select()
                continue
            if kind == 'abort':                    # xTaskAbortDelay(target)
                target = self.tasks[req[1]]
                ok = target.state == 'blocked' and isinstance(target.waiting_on, Mutex)
                if ok:
                    m = target.waiting_on
                    m.waiters.remove(target)
                    target.waiting_on = None
                    target.aborted = m
                    self.make_ready(target)        # prvAddTaskToReadyList: vListInsertEnd
                self.log.append((t.name, 'abort', req[1], ok))
                t.pending = ok
                if target.prio > t.prio:
                    t = self.select()
                continue
            if kind == 'take':
                m = req[1]
                if m.holder is None or m.holder is t:
                    m.holder, m.count = t, m.count + 1
                    t.pending = True
                    continue
                # block: xTaskPriorityInherit(holder), vTaskPlaceOnEventList
                h = m.holder
                if h.prio < t.prio:
                    self.set_prio(h, t.prio)
                    self.log.append(('inherit', h.name, t.prio))
                m.waiters.append(t)
                t.waiting_on = m
                t.state = 'blocked'
                self.unready(t)
                t = self.select()
                continue
            if kind == 'give':
                m = req[1]
                if m.holder is not t:              # xQueueGiveMutexRecursive: non-holder -> pdFAIL
                    t.pending = False
                    continue
                m.count -= 1
                if m.count == 0:
                    m.holder = None
                    self.set_prio(t, t.base)       # xTaskPriorityDisinherit
                    if m.waiters:
                        w = max(m.waiters, key=lambda x: x.prio)
                        m.waiters.remove(w)
                        w.waiting_on = None
                        m.holder, m.count = w, 1   # waiter retries and obtains it
                        w.pending = True
                        self.make_ready(w)
                t.pending = True
                top = max((p for p in self.ready if len(self.ready[p].items) > 1), default=-1)
                if top > t.prio:
                    t = self.select()
                continue
            raise ValueError(req)
        return self.tasks

    def resume_take(self, t):
        """t runs again inside xQueueSemaphoreTake after an abort: xTaskCheckForTimeOut sees
        ucDelayAborted, the holder is disinherited (vTaskPriorityDisinheritAfterTimeout) in t's own
        context, and the take returns errQUEUE_EMPTY."""
        m = t.aborted
        t.aborted = None
        h = m.holder
        if h is not None:
            hw = max([w.prio for w in m.waiters] + [h.base])
            if h.prio > hw:
                self.set_prio(h, hw)
                self.log.append(('disinherit', h.name, hw))
        t.pending = False


# ---------------------------------------------------------------- the schedule
MAC_A, MAC_B, MAC_Z = 'A', 'B', 'Z'
P_L, P_H, P_A = 5, 6, 7     # any app priorities p < p+1 < p+2 (all below the Wi-Fi task's 23)


def plan(assign):
    """assign[k] in {0,1} for k = 24..0: the interface whose mask word must hold bit k at the end.
    Returns L's operation list: ('add', mac, ifidx, leak) / ('del', mac)."""
    ops = []
    live = None                       # (mac, ifidx) of the one live peer
    nxt = {MAC_A: MAC_B, MAC_B: MAC_A}
    for k in range(NKEYS - 1, -1, -1):
        i = assign[k]
        if live is None:
            ops.append(('add', MAC_A, i, False))
            live = (MAC_A, i)
            continue
        mac, li = live
        if li == i:
            ops.append(('add', nxt[mac], i, True))     # leak cycle: H deletes `mac` inside L's set_mask
            live = (nxt[mac], i)
        else:
            # leak the live peer's bit with a cycle on its own interface, then free the index the
            # cycle's new peer took (plain delete) and take it again on interface i (plain add).
            y = nxt[mac]
            ops.append(('add', y, li, True))
            ops.append(('del', y))
            ops.append(('add', mac, i, False))
            live = (mac, i)
    return ops


def run_schedule(assign, a_point='set_mask:0x18', abort=True, ready_order='freertos', verbose=False):
    st = Stack()
    lock = Mutex()
    trace = []
    k = Kernel(ready_order)
    ops = plan(assign)
    cycle = {'leak': False, 'victim': None, 'h_fired': False, 'a_fired': False}
    results = []

    def L():
        for op in ops:
            if op[0] == 'add':
                _, mac, ifidx, leak = op
                cycle.update(leak=leak, victim=(next(n.mac for n in st.peers) if leak else None),
                             h_fired=False, a_fired=False)
                r = yield from add_peer(st, mac, ifidx, lock, trace)
                cycle['leak'] = False
            else:
                r = yield from del_peer(st, op[1], lock, trace)
            results.append((op, r))
        # the final add: one more encrypted peer on interface 0
        r = yield from add_peer(st, MAC_Z, 0, lock, trace)
        results.append((('add', MAC_Z, 0, False), r))

    def H():
        while True:
            yield ('wait', 'evH')
            victim = cycle['victim']
            r = yield from del_peer(st, victim, lock, trace)
            k.log.append(('H', 'esp_now_del_peer done', victim, r, f'mask0={st.mask[0]:#x}', f'P={st.P}', f'E={st.E}'))

    def A():
        while True:
            yield ('wait', 'evA')
            if abort:
                ok = yield ('abort', 'H')
                trace.append(('A-abort', ok))

    def fire_h():
        if cycle['leak'] and not cycle['h_fired']:
            cycle['h_fired'] = True
            return True
        return False

    def fire_a():
        if cycle['leak'] and cycle['h_fired'] and not cycle['a_fired']:
            cycle['a_fired'] = True
            return True
        return False

    # interrupt 1: while L holds the lock (anywhere after the take; here at its first point)
    k.isr_hooks.append(('L', 'add:locked', fire_h, 'evH'))
    # interrupt 2: L inside ieee80211_mt_key_set_mask between the load (0x16) and the store (0x1a)
    k.isr_hooks.append(('L', a_point, fire_a, 'evA'))
    tasks = [Task('L', P_L, L()), Task('H', P_H, H()), Task('A', P_A, A())]
    k.run(tasks)
    for n in st.peers:
        if n.freed:
            raise UB('freed node still listed')
    if verbose:
        for e in k.log[:60]:
            print('   ', e)
    return st, results, trace


def target_reached(st, results):
    """The final add passed both counter checks and mt_get_key_idx fell through 0x3a -> 0x3e:
    every index answered 1 on interface 0, or 0 on interface 0 then 1 on interface 1."""
    op, r = results[-1]
    if not (op[1] == MAC_Z and r == ESP_ERR_ESPNOW_FULL and st.arm_0x3e == 1):
        return False
    log, j = st.is_mask_log, 0
    for k in range(NKEYS - 1, -1, -1):
        if log[j] == (0, k, 1):
            j += 1
        elif log[j] == (0, k, 0) and log[j + 1] == (1, k, 1):
            j += 2
        else:
            return False
    return j == len(log)


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (': ' + detail if detail else ''))
    return cond


def main():
    verbose = '--verbose' in sys.argv
    ok = True

    # 1. the construction: interface 0 everywhere (cases 1, 5, 9), interface 1 everywhere (case 15), mixed
    for label, assign in [('all on interface 0', {k: 0 for k in range(NKEYS)}),
                          ('all on interface 1', {k: 1 for k in range(NKEYS)}),
                          ('alternating 0/1', {k: k & 1 for k in range(NKEYS)})]:
        st, res, trace = run_schedule(assign, verbose=verbose and label.endswith('0'))
        final_ok = target_reached(st, res)
        log = st.is_mask_log
        pattern_ok = []
        j = 0
        for k in range(NKEYS - 1, -1, -1):
            if assign[k] == 0:
                pattern_ok.append(log[j] == (0, k, 1)); j += 1
            else:
                pattern_ok.append(log[j] == (0, k, 0) and log[j + 1] == (1, k, 1)); j += 2
        masked = (st.mask[0] | st.mask[1]) & ((1 << NKEYS) - 1)
        leaks = sum(1 for t in trace if t[0] == 'del-take' and t[2] is False)
        ok &= check(f'construction ({label})',
                    final_ok and all(pattern_ok) and j == len(log) and masked == (1 << NKEYS) - 1,
                    f'masks if0={st.mask[0]:#09x} if1={st.mask[1]:#09x}; before the final add P={st.P} E={st.E} '
                    f'(checks: P<={PEER_MAX_CHECK}, E<{ENC_LIMIT}); final add -> {res[-1][1]:#x}, '
                    f'{len(log)} is_mask calls, arm 0x3a->0x3e taken {st.arm_0x3e}x; aborted deletes {leaks}; '
                    f'esp_now_* calls {len(res)}')

    # random interface assignments
    rnd = random.Random(70)
    allr = True
    for _ in range(200):
        assign = {k: rnd.randrange(2) for k in range(NKEYS)}
        st, res, _t = run_schedule(assign)
        allr &= target_reached(st, res) and all(
            (st.mask[assign[k]] >> k) & 1 for k in range(NKEYS))
    ok &= check('construction (200 random per-index interface assignments)', allr)

    # 2. negative controls: each must NOT reach the arm
    a0 = {k: 0 for k in range(NKEYS)}
    for label, kw in [('interrupt before the load (mepc = set_mask 0x16)', dict(a_point='set_mask:0x16')),
                      ('interrupt after the store (set_mask 0x1c)', dict(a_point='set_mask:0x1c')),
                      ('no xTaskAbortDelay (H waits for the lock)', dict(abort=False)),
                      ('mutant ready order: L resumes before H', dict(ready_order='mutant-L-first'))]:
        try:
            st, res, _t = run_schedule(a0, **kw)
            reached = target_reached(st, res)
            detail = f'final add -> {res[-1][1]:#x}, masked bits {bin(st.mask[0] | st.mask[1]).count("1")}'
        except Hang as e:
            reached, detail = False, f'hang: {e}'
        ok &= check(f'control: {label} does not reach the arm', not reached, detail)

    # sequential bound: no concurrency, adds only
    st = Stack()
    seq = 0
    lock = Mutex()
    for n in range(30):
        g = add_peer(st, f'S{n}', 0, lock, [])
        r = None
        try:
            req = g.send(None)
            while True:
                if req[0] == 'take':
                    lock.holder, lock.count = 'seq', 1
                    req = g.send(True)
                elif req[0] == 'give':
                    lock.holder, lock.count = None, 0
                    req = g.send(True)
                else:
                    req = g.send(None)
        except StopIteration as e:
            r = e.value
        seq += r == ESP_OK
    ok &= check('control: sequential adds mask at most 7 indices', bin(st.mask[0]).count('1') == 7
                and st.arm_0x3e == 0, f'{seq} adds succeeded, {bin(st.mask[0]).count("1")} bits')

    # 3. review 70's one-level lost-increment DP (route (a)), re-run for reference
    for emax in (7, 8, 9):
        @lru_cache(None)
        def best(E, P, emax=emax):
            if E >= emax or P > PEER_MAX_CHECK:
                return 0
            m = 0
            for a in range(0, emax - E + 1):
                if a and P + a - 1 > PEER_MAX_CHECK:
                    break
                for b in range(0, emax - E - a + 1):
                    if b and P + b > PEER_MAX_CHECK:
                        break
                    m = max(m, 1 + a + b + best(E + a + 1, P + 1 + b))
            return m
        print(f'INFO route (a) DP: encrypt limit {emax}: at most {best(0, 0)} adds (26 needed)')

    print('RESULT', 'OK' if ok else 'FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
