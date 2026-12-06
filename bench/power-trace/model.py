# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The power_trace energy model and its coefficients file.

States partition the board's time: RF on (radio powered: esp_phy_enable..esp_phy_disable), light
sleep (esp_light_sleep_start), and the rest (CPU awake, RF off). On top of those:
- a charge per PHY wake-up (phy_wakeup_init, PWR `wake=`);
- extra current during TX airtime (PWR `txair_us`, or per target-power bucket from `txp=`).

    E = V * (i_rf * t_rf + i_cpu * t_rest + i_ls * t_ls + i_tx * t_tx) + V * q_wake * n_wake

Units: currents in mA, times in s, so V * mA * s = mJ; q_wake in uC, so V * uC = uJ.

Coefficients file (JSON): {"model": id, "voltage_V": V, "coefficients": {"i_cpu_mA", "i_rf_mA",
"i_ls_mA", "q_wake_uC", "i_tx_mA", optional "i_tx_mA@<qdBm>" per target-power level}, ...}.
A missing or null coefficient counts as 0 and is listed in Model.missing.
"""
import json
from pathlib import Path

NAMES = ("i_cpu_mA", "i_rf_mA", "i_ls_mA", "q_wake_uC", "i_tx_mA")
DEFAULT = Path(__file__).resolve().parent / "models" / "nominal-v0.json"


class Model:
    def __init__(self, data):
        self.data = data
        self.id = data["model"]
        self.voltage = float(data["voltage_V"])
        coefficients = data["coefficients"]
        self.missing = [n for n in NAMES if coefficients.get(n) is None]
        self.c = {k: float(v) for k, v in coefficients.items() if v is not None}
        self.tx_levels = {int(k.split("@")[1]): v for k, v in self.c.items() if k.startswith("i_tx_mA@")}

    @classmethod
    def load(cls, path=None):
        return cls(json.loads(Path(path or DEFAULT).read_text()))

    def get(self, name):
        return self.c.get(name, 0.0)

    def window_mJ(self, w):
        """Modeled energy of one PWR window (pwrlog.PwrWindow), and its parts."""
        win = w.win_ms / 1000
        rf = w.num("rf_on_ms") / 1000
        ls = w.second("ls") / 1000
        rest = max(win - rf - ls, 0.0)
        wakes = w.num("wake")
        tx_mA_s = 0.0
        if self.tx_levels and w.fields.get("txp", "-") != "-":
            for item in w.fields["txp"].split(","):
                level, _, rest_of = item.partition(":")
                airtime_us = float(rest_of.split("/")[1])
                tx_mA_s += self.tx_levels.get(int(level), self.get("i_tx_mA")) * airtime_us / 1e6
        else:
            tx_mA_s = self.get("i_tx_mA") * w.num("txair_us") / 1e6
        parts = {
            "rf": self.voltage * self.get("i_rf_mA") * rf,
            "cpu": self.voltage * self.get("i_cpu_mA") * rest,
            "ls": self.voltage * self.get("i_ls_mA") * ls,
            "tx": self.voltage * tx_mA_s,
            "wake": self.voltage * self.get("q_wake_uC") * wakes / 1000,
        }
        return sum(parts.values()), parts
