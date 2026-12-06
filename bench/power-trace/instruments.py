# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Current instruments for the power referee: thin, swappable, stdlib only.

A CurrentSource yields (t_host_s, current_mA, bus_V or None) on the host's time.monotonic() clock,
the clock referee_capture.py also stamps console lines with. describe() returns the metadata
calibrate.py reads from the CSV header (instrument, conversion_us, shunt, ...).

Implementations:
- ReplaySource: a recorded or synthetic current.csv, optionally paced in real time.
- Ina219: INA219 shunt/bus monitor over an I2CBus.
  - LinuxI2C: /dev/i2c-N via i2c-dev, which covers a Raspberry Pi and USB-I2C adapters with a
    kernel driver (CH341: i2c-ch341-usb; MCP2221: hid-mcp2221; CP2112: hid-cp2112).
  - Adapters without a kernel driver (FT232H/MPSSE) need their own I2CBus with the same two
    methods. Not written yet: we don't know the owner's adapter.
- ScpiScope: SCPI over a raw LAN socket (port 5025 by default). One long single-shot acquisition,
  fetched and converted from shunt volts to mA. The model-specific commands live in a profile
  (PROFILES); "rigol-ds1000z" and "keysight-ieee" are written, others raise until written.

INA219 numbers that matter for the referee:
- shunt LSB is 10 uV, i.e. 0.1 mA with a 0.1 ohm shunt;
- C3 light sleep (~0.13 mA datasheet; boards with a regulator and LED draw more) is then a
  couple of LSBs, so calibrating light sleep well wants a larger shunt, or an INA226 (2.5 uV LSB);
- a 12-bit conversion takes 532 us; host-polled reads reach about 1-2 kHz.
"""
import csv
import fcntl
import os
import socket
import struct
import time

I2C_SLAVE = 0x0703


class CurrentSource:
    def samples(self):
        raise NotImplementedError

    def describe(self):
        return {}

    def close(self):
        pass


# ---- replay -----------------------------------------------------------------------------------

class ReplaySource(CurrentSource):
    """Yield the samples of a current.csv, with times shifted to start at `start_s` (default:
    the file's own times). With realtime=True, pace them on the monotonic clock."""

    def __init__(self, path, start_s=None, realtime=False):
        self.path, self.start_s, self.realtime = path, start_s, realtime
        self.meta = {}
        with open(path) as stream:
            for line in stream:
                if not line.startswith("#"):
                    break
                key, _, value = line[1:].partition(":")
                self.meta[key.strip()] = value.strip()

    def samples(self):
        with open(self.path) as stream:
            rows = [line for line in stream
                    if line.strip() and not line.startswith("#") and not line[0].isalpha()]
        first = None
        t_wall0 = time.monotonic()
        for row in csv.reader(rows):
            t = float(row[0])
            if first is None:
                first = t
            out_t = t if self.start_s is None else self.start_s + (t - first)
            if self.realtime:
                delay = (t - first) - (time.monotonic() - t_wall0)
                if delay > 0:
                    time.sleep(delay)
            yield out_t, float(row[1]), float(row[2]) if len(row) > 2 and row[2] else None

    def describe(self):
        return dict(self.meta, instrument=self.meta.get("instrument", "replay"), replay_of=str(self.path))


# ---- INA219 -----------------------------------------------------------------------------------

class I2CBus:
    """Register access: 16-bit big-endian registers, as the INA219 uses."""

    def write_reg16(self, addr, reg, value):
        raise NotImplementedError

    def read_reg16(self, addr, reg):
        raise NotImplementedError


class LinuxI2C(I2CBus):
    def __init__(self, bus):
        self.fd = os.open(f"/dev/i2c-{bus}" if isinstance(bus, int) or str(bus).isdigit() else bus, os.O_RDWR)
        self.addr = None

    def _select(self, addr):
        if addr != self.addr:
            fcntl.ioctl(self.fd, I2C_SLAVE, addr)
            self.addr = addr

    def write_reg16(self, addr, reg, value):
        self._select(addr)
        os.write(self.fd, bytes([reg, (value >> 8) & 0xff, value & 0xff]))

    def read_reg16(self, addr, reg):
        self._select(addr)
        os.write(self.fd, bytes([reg]))
        hi, lo = os.read(self.fd, 2)
        return (hi << 8) | lo

    def close(self):
        os.close(self.fd)


class Ina219(CurrentSource):
    """INA219 in continuous shunt+bus mode; the current comes from the shunt voltage register
    (10 uV LSB) and the shunt resistance, so the calibration register is not needed."""
    REG_CONFIG, REG_SHUNT, REG_BUS = 0x00, 0x01, 0x02
    ADC_US = {9: 84, 10: 148, 11: 276, 12: 532}
    ADC_CODE = {9: 0x0, 10: 0x1, 11: 0x2, 12: 0x3}
    PGA = {40: 0b00, 80: 0b01, 160: 0b10, 320: 0b11}     # shunt range in mV

    def __init__(self, bus, addr=0x40, shunt_ohm=0.1, range_mV=80, bits=12, read_bus=True):
        self.bus, self.addr, self.shunt, self.bits, self.read_bus = bus, addr, shunt_ohm, bits, read_bus
        self.range_mV = range_mV
        config = (1 << 13)                                    # bus range 32 V
        config |= self.PGA[range_mV] << 11
        config |= self.ADC_CODE[bits] << 7                     # bus ADC
        config |= self.ADC_CODE[bits] << 3                     # shunt ADC
        config |= 0b111                                        # shunt and bus, continuous
        self.config = config
        bus.write_reg16(addr, self.REG_CONFIG, config)

    @staticmethod
    def shunt_uV(raw):
        return (raw - 0x10000 if raw & 0x8000 else raw) * 10.0

    @staticmethod
    def bus_V(raw):
        return (raw >> 3) * 0.004

    def read(self):
        raw = self.bus.read_reg16(self.addr, self.REG_SHUNT)
        t = time.monotonic()
        current_mA = self.shunt_uV(raw) / 1000.0 / self.shunt
        volts = self.bus_V(self.bus.read_reg16(self.addr, self.REG_BUS)) if self.read_bus else None
        return t, current_mA, volts

    def samples(self, period_s=0.0):
        next_t = time.monotonic()
        while True:
            yield self.read()
            if period_s:
                next_t += period_s
                delay = next_t - time.monotonic()
                if delay > 0:
                    time.sleep(delay)

    def describe(self):
        return {"instrument": "ina219", "i2c_addr": hex(self.addr), "shunt_ohm": self.shunt,
                "range_mV": self.range_mV, "adc_bits": self.bits, "conversion_us": self.ADC_US[self.bits],
                "lsb_mA": round(0.01 / self.shunt, 6), "config": hex(self.config)}


# ---- SCPI scope -------------------------------------------------------------------------------

class Scpi:
    """SCPI over a raw TCP socket: write(), query(), and IEEE 488.2 definite-length blocks."""

    def __init__(self, host, port=5025, timeout=10.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.buf = b""

    def write(self, command):
        self.sock.sendall(command.encode() + b"\n")

    def _fill(self):
        chunk = self.sock.recv(1 << 16)
        if not chunk:
            raise ConnectionError("scope closed the connection")
        self.buf += chunk

    def read_line(self):
        while b"\n" not in self.buf:
            self._fill()
        line, _, self.buf = self.buf.partition(b"\n")
        return line.decode(errors="replace").strip()

    def query(self, command):
        self.write(command)
        return self.read_line()

    def read_block(self):
        """#<n><len digits><data>, then an optional newline."""
        while len(self.buf) < 2:
            self._fill()
        if self.buf[:1] != b"#":
            raise ValueError(f"not a definite-length block: {self.buf[:20]!r}")
        digits = int(self.buf[1:2])
        while len(self.buf) < 2 + digits:
            self._fill()
        length = int(self.buf[2:2 + digits])
        start = 2 + digits
        while len(self.buf) < start + length:
            self._fill()
        data = self.buf[start:start + length]
        self.buf = self.buf[start + length:]
        if self.buf.startswith(b"\n"):
            self.buf = self.buf[1:]
        return data

    def query_block(self, command):
        self.write(command)
        return self.read_block()

    def close(self):
        self.sock.close()


def _preamble(text):
    f = [float(x) for x in text.split(",")]
    return {"format": int(f[0]), "type": int(f[1]), "points": int(f[2]), "count": int(f[3]),
            "xinc": f[4], "xorig": f[5], "xref": f[6], "yinc": f[7], "yorig": f[8], "yref": f[9]}


class RigolDS1000Z:
    """Rigol DS1000Z/MSO1000Z family: :WAV commands, BYTE format, RAW mode read in chunks."""
    name = "rigol-ds1000z"
    chunk = 250_000

    def setup(self, scpi, channel):
        for command in (":STOP", f":WAV:SOUR CHAN{channel}", ":WAV:MODE RAW", ":WAV:FORM BYTE"):
            scpi.write(command)

    def arm(self, scpi):
        scpi.write(":SING")

    def force(self, scpi):
        scpi.write(":TFOR")

    def fetch(self, scpi):
        pre = _preamble(scpi.query(":WAV:PRE?"))
        data = bytearray()
        start = 1
        while start <= pre["points"]:
            stop = min(start + self.chunk - 1, pre["points"])
            scpi.write(f":WAV:STAR {start}")
            scpi.write(f":WAV:STOP {stop}")
            data += scpi.query_block(":WAV:DATA?")
            start = stop + 1
        volts = [(b - pre["yorig"] - pre["yref"]) * pre["yinc"] for b in data]
        times = [(k - pre["xref"]) * pre["xinc"] + pre["xorig"] for k in range(len(volts))]
        return times, volts, pre


class KeysightIeee:
    """Keysight InfiniiVision-style :WAVeform (also the IEEE-ish layout several vendors copy):
    voltage = (code - yref) * yinc + yorig."""
    name = "keysight-ieee"

    def setup(self, scpi, channel):
        for command in (":STOP", f":WAV:SOUR CHAN{channel}", ":WAV:FORM BYTE", ":WAV:POIN:MODE RAW"):
            scpi.write(command)

    def arm(self, scpi):
        scpi.write(":SING")

    def force(self, scpi):
        scpi.write(":TRIG:FORC")

    def fetch(self, scpi):
        pre = _preamble(scpi.query(":WAV:PRE?"))
        data = scpi.query_block(":WAV:DATA?")
        volts = [(b - pre["yref"]) * pre["yinc"] + pre["yorig"] for b in data]
        times = [(k - pre["xref"]) * pre["xinc"] + pre["xorig"] for k in range(len(volts))]
        return times, volts, pre


PROFILES = {p.name: p for p in (RigolDS1000Z, KeysightIeee)}


class ScpiScope(CurrentSource):
    """One long single-shot capture of the shunt voltage, as current samples.

    capture(): arm, force a trigger at a recorded host time, wait, fetch. Sample times are
    trigger host time + the scope's x axis; calibrate.py's edge alignment absorbs the error of
    that trigger stamp (the time from the TFOR write to the acquisition is not known exactly)."""

    def __init__(self, host, profile, channel=1, shunt_ohm=0.1, port=5025, gain=1.0):
        if profile not in PROFILES:
            raise SystemExit(f"no SCPI profile {profile!r} yet (have: {', '.join(PROFILES)}); "
                             "add one in instruments.py: setup/arm/force/fetch")
        self.profile = PROFILES[profile]()
        self.scpi = Scpi(host, port)
        self.idn = self.scpi.query("*IDN?")
        self.channel, self.shunt, self.gain = channel, shunt_ohm, gain
        self.result = None

    def capture(self, seconds, poll_s=0.5):
        self.profile.setup(self.scpi, self.channel)
        self.profile.arm(self.scpi)
        self.scpi.query("*OPC?")
        t_trigger = time.monotonic()
        self.profile.force(self.scpi)
        time.sleep(seconds)
        while self.scpi.query("*OPC?") != "1":
            time.sleep(poll_s)
        times, volts, pre = self.profile.fetch(self.scpi)
        self.result = (t_trigger, times, volts, pre)
        return self.result

    def samples(self):
        t_trigger, times, volts, _ = self.result
        for t, v in zip(times, volts):
            yield t_trigger + t, v / self.gain / self.shunt * 1000.0, None

    def describe(self):
        pre = self.result[3] if self.result else {}
        return {"instrument": f"scpi:{self.profile.name}", "idn": self.idn, "shunt_ohm": self.shunt,
                "gain": self.gain, "conversion_us": round(pre.get("xinc", 0) * 1e6, 3),
                "points": pre.get("points")}

    def close(self):
        self.scpi.close()


def write_csv(path, source, samples, extra_meta=None):
    """Write samples as calibrate.py's current.csv."""
    meta = dict(source.describe(), **(extra_meta or {}))
    with open(path, "w") as stream:
        for key, value in meta.items():
            stream.write(f"# {key}: {value}\n")
        stream.write("t_host_s,current_mA,bus_V\n")
        n = 0
        for t, i, v in samples:
            stream.write(f"{t:.6f},{i:.4f},{'' if v is None else f'{v:.4f}'}\n")
            n += 1
    return n
