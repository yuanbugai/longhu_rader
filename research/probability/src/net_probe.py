import os
import time

import requests

print("env proxies:", {k: v for k, v in os.environ.items() if "proxy" in k.lower()})
url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
params = {"secid": "0.002642", "fields1": "f1", "fields2": "f51,f53",
          "klt": 101, "fqt": 1, "beg": "20261215", "end": "20261218"}
for name in ("default", "trust_env_false", "no_proxies"):
    try:
        s = requests.Session()
        if name == "trust_env_false":
            s.trust_env = False
        kw = {"params": params, "timeout": 8,
              "headers": {"Referer": "https://quote.eastmoney.com/", "User-Agent": "Mozilla/5.0"}}
        if name == "no_proxies":
            kw["proxies"] = {"http": None, "https": None}
        t = time.time()
        r = s.get(url, **kw)
        print(name, r.status_code, len(r.text), round(time.time() - t, 2), r.text[:80])
    except Exception as exc:  # noqa: BLE001
        print(name, "ERR", type(exc).__name__, str(exc)[:160])
for name in ("default", "trust_env_false"):
    try:
        s = requests.Session()
        if name == "trust_env_false":
            s.trust_env = False
        r = s.get("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get",
                  params={"param": "sz002642,day,2026-12-15,2026-12-18,5,qfq"}, timeout=8)
        print("tencent", name, r.status_code, len(r.text), r.text[:80])
    except Exception as exc:  # noqa: BLE001
        print("tencent", name, "ERR", type(exc).__name__, str(exc)[:160])
