# 🛰️ TailBento

Inspect your own Tailscale client locally. No credentials, configuration changes, or automatic uploads. Python 3.9+; the offline commands only need Python.

```sh
python3 tailbento.py status --input examples/status.json
python3 tailbento.py netcheck --input examples/netcheck.json
python3 -m unittest discover -s tests -v
```

- Live status: `python3 tailbento.py status` reads the local daemon through the installed Tailscale CLI. `direct`, `derp`, and `peer-relay` are snapshot observations, not guarantees. Inactive, offline, disconnected, or unobservable peers are `unknown`. Labels are anonymous and aren't stable across a changed peer set.
- Opt-in live connectivity probes: `python3 tailbento.py netcheck`. The official CLI may communicate with DERP/STUN servers and test NAT/port mapping. The results are **client-to-DERP probe latency**, not latency to any peer and not proof traffic used that region. Compare two `netcheck` outputs from the same network and timescale to avoid conflating different networks or transient delays. The Tailscale netcheck JSON interface is not stable.
- Offline: `--input` invokes no external process and sends no network requests. Keep raw captures private; Tailscale includes endpoint addresses, identifiers and hostnames. TailBento does not echo them.

## 中文

查看自己的 Tailscale 连接状态。离线支持脱敏分析，在线 `status` 通过本机 CLI 查询，不修改 ACL、不切路线。只有明确运行 `netcheck` 时才由官方 CLI 主动探测；地区延迟不是设备到设备的延迟。没有可观察证据就标记 `unknown`。

参考：[连接类型](https://tailscale.com/docs/reference/connection-types) · [官方 CLI](https://tailscale.com/docs/reference/tailscale-cli) · [status 输出逻辑](https://github.com/tailscale/tailscale/blob/main/cmd/tailscale/cli/status.go)
