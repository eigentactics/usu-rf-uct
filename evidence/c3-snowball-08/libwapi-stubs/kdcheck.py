# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check a host KD-HMAC-SHA256 against retail key_derivation_hmac_sha256 in the emulator: grade the body
and, after every retail case that opted into the real HMAC model, compare retail's output buffer with
the host function of the case's key, data and length."""
import hashlib, hmac, importlib.util, json, os, sys
sys.path.insert(0, "oracle/rv32")
spec = importlib.util.spec_from_file_location("verify_main", "oracle/rv32/verify.py")
vm = importlib.util.module_from_spec(spec); sys.modules["verify_main"] = vm; spec.loader.exec_module(vm)
import wave47_callbacks as w47
def kd(key, data, n):
    out, inp = b"", data
    while n > 31:
        blk = hmac.new(key, inp, hashlib.sha256).digest(); out += blk; inp = blk; n -= 32
    if n > 0:
        out += hmac.new(key, inp, hashlib.sha256).digest()[:n]
    return out
RESULTS = []
_init, _run = vm.Machine.__init__, vm.Machine.run
def init(self, *a, **k):
    self._c3_retail = bool(k.get("track")); _init(self, *a, **k)
def run(self, *a):
    args, memory, index = a[0], a[1], a[2]
    r = _run(self, *a)
    if getattr(self, "_c3_retail", False) and bytes(memory[w47.HMAC_FLAG_OFFSET:w47.HMAC_FLAG_OFFSET + 4]) == b"HMAC":
        key_p, klen, data_p, dlen, out_p, olen = args[:6]
        mem = lambda p, n: bytes(memory[p - sys.modules["verify"].ARENA:p - sys.modules["verify"].ARENA + n])
        if all(sys.modules["verify"].ARENA <= p < sys.modules["verify"].ARENA + len(memory) for p in (key_p, data_p, out_p)) and klen <= 64 and dlen <= 512 and olen <= 256:
            got = bytes(self.cpu.mem_read(out_p, olen))
            want = kd(mem(key_p, klen), mem(data_p, dlen), olen)
            RESULTS.append({"case": index, "klen": klen, "dlen": dlen, "olen": olen, "equal": got == want})
    return r
vm.Machine.__init__, vm.Machine.run = init, run
src = json.load(open("ledger/esp32c3.json"))["entries"]["key_derivation_hmac_sha256"]["source"]
sys.argv = ["verify.py", "key_derivation_hmac_sha256", src, "--receipt", "local/kdcheck-receipt.json"]
try:
    vm.main()
finally:
    json.dump(RESULTS, open("local/kdcheck.json", "w"), indent=1)
    print(json.dumps(RESULTS))
