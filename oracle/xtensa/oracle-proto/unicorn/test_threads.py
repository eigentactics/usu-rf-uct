#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Unicorn Xtensa instances on several threads at once.

What the engine promises (README-XTENSA.md, "Threads"): one instance is used by one thread at a
time, as with any Unicorn; different instances may be created, run and closed on different
threads concurrently.  The process-wide parts (the core description's decode tables, the TCG
global handles) are built by the first instance under a lock and are read-only afterwards.

 1. First-instance race: a fresh process starts N threads that all create their first Xtensa
    instance at the same moment and run code on it.  Repeated in many fresh processes.
 2. Concurrent emulation: N threads, an instance each, run the FP torture at the same time
    (the Python binding releases the GIL inside uc_emu_start) while further threads keep
    creating, using and dropping instances.  Every digest set must equal the host's.

Usage: test_threads.py [THREADS] [ROUNDS]
"""
import os, subprocess, sys, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent

RACE = r'''
import sys, threading
sys.path.insert(0, sys.argv[1])
from uxt import *
N = int(sys.argv[2])
CODE = bytes.fromhex("0c82" "0c93" "2a23")              # movi.n a2, 8 ; movi.n a3, 9 ; add.n a2, a3, a2
start, bad = threading.Barrier(N), []
def worker(index):
    try:
        start.wait()
        uc = Uc(UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN)          # for most threads: the process's first instance
        uc.mem_map(0x40380000, 0x1000)
        uc.mem_write(0x40380000, CODE)
        for round in range(50):
            uc.reg_write(UC_XTENSA_REG_A0 + 2, 0)
            uc.emu_start(0x40380000, 0x40380006)
            if uc.reg_read(UC_XTENSA_REG_A0 + 2) != 17:
                bad.append((index, round, uc.reg_read(UC_XTENSA_REG_A0 + 2)))
    except BaseException as error:
        bad.append((index, repr(error)))
threads = [threading.Thread(target=worker, args=(i,)) for i in range(N)]
[t.start() for t in threads]
[t.join() for t in threads]
sys.exit(1 if bad else 0)
'''


def first_instance_race(threads, rounds):
    failed = 0
    for _ in range(rounds):
        done = subprocess.run([sys.executable, "-B", "-c", RACE, str(HERE), str(threads)], capture_output=True, text=True)
        failed += done.returncode != 0
        if done.returncode:
            print("      ", (done.stderr or done.stdout).strip()[-300:])
    return failed


def concurrent(threads, rounds):
    sys.path[:0] = [str(HERE), str(HERE.parent)]
    import ucxt, xtelf
    import run_torture as rt
    from uxt import Uc, UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN
    proto = HERE.parent
    elf = xtelf.Elf(proto / "torture/torture_fp_O2.elf")
    mask = 3 | 4 << 8
    seeds = [1 + 977 * i for i in range(threads)]
    want = {seed: subprocess.check_output([str(proto / "torture/torture_fp_host"), str(seed), str(mask)], text=True).split() for seed in seeds}
    bad, runs, stop = [], [0], threading.Event()
    start = threading.Barrier(threads + 2)

    def runner(seed):
        try:
            start.wait()
            for _ in range(rounds):
                xt = ucxt.UcXt(trace_all=False)
                xt.mem_map(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)
                xt.mem_map(rt.OUT, 0x1000)
                elf.load(xt)
                rt.call(xt, elf.symbols["torture_fp"][0], [seed, rt.OUT, mask], count=2_000_000_000)
                got = [xt.mem_read(rt.OUT + 4 * i, 4)[::-1].hex() for i in range(12)]
                if got != want[seed]:
                    bad.append((seed, got))
                runs[0] += 1
        except BaseException as error:
            bad.append((seed, repr(error)))

    def churn():
        try:
            start.wait()
            while not stop.is_set():
                uc = Uc(UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN)
                uc.mem_map(0x40380000, 0x1000)
                uc.mem_write(0x40380000, bytes.fromhex("0c82" "0c93" "2a23"))
                uc.emu_start(0x40380000, 0x40380006)
                del uc
        except BaseException as error:
            bad.append(("churn", repr(error)))

    workers = [threading.Thread(target=runner, args=(seed,)) for seed in seeds]
    churners = [threading.Thread(target=churn) for _ in range(2)]
    [t.start() for t in workers + churners]
    [t.join() for t in workers]
    stop.set()
    [t.join() for t in churners]
    return bad, runs[0]


def main():
    threads = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    failed = first_instance_race(threads, rounds)
    print(f"{'PASS' if not failed else 'FAIL'}  first-instance race: {rounds} fresh processes x {threads} threads creating their first "
          f"Xtensa instance together and running it 50 times: {rounds - failed} of {rounds} processes clean")
    bad, runs = concurrent(min(threads, os.cpu_count() or 4), 6)
    print(f"{'PASS' if not bad else 'FAIL'}  concurrent emulation: {min(threads, os.cpu_count() or 4)} threads x 6 fresh instances each, FP torture "
          f"(scale 4) at the same time, two more threads creating and closing instances throughout: {runs} runs, "
          f"{runs - len([b for b in bad if b[0] != 'churn'])} digest sets equal the host's" + (f"; {bad[:2]}" if bad else ""))
    print("PASS" if not failed and not bad else "FAIL")
    sys.exit(1 if failed or bad else 0)


if __name__ == "__main__":
    main()
