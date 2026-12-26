"""Turn the RBA dataset into compact arrays in data/rba/rba.npz. Reads the zip as plain data."""
import zipfile

import numpy as np
import pandas as pd
from common import RESULTS

FOLDER = RESULTS.parent / "data" / "rba"
COLS = {"Login Timestamp": "str", "User ID": "int64", "IP Address": "str", "Country": "str",
        "Browser Name and Version": "str", "Device Type": "str", "Login Successful": "bool", "Is Attack IP": "bool"}
DEVICES = {"desktop": 0, "mobile": 1, "tablet": 2}

if __name__ == "__main__":
    parts, browsers = [], {}
    with zipfile.ZipFile(FOLDER / "rba-dataset.zip") as z, z.open("rba-dataset.csv") as f:
        for c in pd.read_csv(f, usecols=list(COLS), dtype=COLS, chunksize=2_000_000, keep_default_na=False):
            codes, names = pd.factorize(c["Browser Name and Version"])
            lookup = np.array([browsers.setdefault(n, len(browsers)) for n in names], dtype=np.int32)
            t = pd.to_datetime(c["Login Timestamp"], format="ISO8601")
            parts.append({
                "day": ((t - pd.Timestamp("2020-02-03")) // pd.Timedelta(days=1)).to_numpy(np.int16),
                "user": c["User ID"].to_numpy(), "ip": pd.util.hash_array(c["IP Address"].to_numpy(dtype=object)),
                "norway": (c["Country"] == "NO").to_numpy(), "browser": lookup[codes],
                "device": c["Device Type"].map(DEVICES).fillna(3).to_numpy(np.int8),
                "ok": c["Login Successful"].to_numpy(), "listed": c["Is Attack IP"].to_numpy(),
            })
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    ids, d["user"] = np.unique(d["user"], return_inverse=True)
    d["user"] = d["user"].astype(np.int32)
    np.savez(FOLDER / "rba.npz", **d)
    print({k: (v.dtype, v.size) for k, v in d.items()}, "users", ids.size, "browsers", len(browsers))
