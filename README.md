# 🛰️ TailBento

**Tailscale 正在直连，还是走中继？** TailBento 把本机状态与两次快照的差异整理成脱敏 JSON。不会修改 ACL、切换出口节点或上传诊断数据。

[English quick reference](#english-quick-reference) · [Tailscale connection types](https://tailscale.com/docs/reference/connection-types)

## 🚀 60 秒上手：离线跑样例

需要 Git 和 Python 3.9+。Windows 可将下列 `python3` 换成 `py -3`。样例不需要安装 Tailscale，也不会联网。

```sh
git clone https://github.com/BuBuXSY/TailBento.git
cd TailBento
python3 tailbento.py status --input examples/status.json
python3 tailbento.py compare status examples/status.json examples/status-after.json
python3 tailbento.py compare netcheck examples/netcheck.json examples/netcheck-after.json
```

| 想知道什么 | 看什么 |
| --- | --- |
| 现在有多少设备在直连？ | `path_counts`：样例里直连、DERP、设备中继各 1，另外 3 个无法判定。 |
| 调整前后线路发生了什么变化？ | `path_transitions`：样例匹配了 5 个设备，其中 1 个从 `direct` 变为 `derp`。另有 1 个只出现在旧快照、1 个只出现在新快照，不算线路变化。 |
| 到某个 DERP 地区的探测变快了吗？ | `regions`：样例中地区 8 从 27.0 ms 到 25.0 ms，`delta_ms` 为 -2.0；仅一次测到的地区是 `null`，不是 0。 |

## 🔍 检查自己的设备

安装并运行 [Tailscale CLI](https://tailscale.com/docs/reference/tailscale-cli) 后，从本机读取状态：

```sh
python3 tailbento.py status
```

这是本机 daemon 的快照，不额外探测。只有明确运行下列命令时，官方 CLI 才会执行网络探测，可能连接 DERP、STUN，并测试 NAT 或端口映射：

```sh
python3 tailbento.py netcheck
```

### 对比调整前后

仅用于你自己的设备。以下为 Bash 示例，在仓库根目录执行。用私有目录保存原始文件；不要把原始 JSON 上传或提交到 Git。

```bash
(
  set -e
  umask 077
  captures=$(mktemp -d)
  tailscale status --json > "$captures/before.json"
  printf '完成自己的网络调整并产生该设备的正常流量后，按 Enter：'
  read -r _
  tailscale status --json > "$captures/after.json"
  python3 tailbento.py compare status "$captures/before.json" "$captures/after.json"
  printf '原始快照保存在本机私有目录：%s\n' "$captures"
)
```

- `direct`：观察到直连；`derp`：观察到 DERP；`peer-relay`：观察到 Tailscale 设备中继。设备离线、空闲或证据不足时是 `unknown`，不是连接失败。
- 状态对比要求同一台本机。工具只在本地用稳定节点 ID 对齐，输出聚合数量；不会把主机名、端点、节点 ID 或授权链接写入报告。单次快照中的 `peer-1` 等标签不能跨快照对号入座。
- DERP 对比输入来自 `tailscale netcheck --format=json`，两次需使用同一份 DERP 地区映射，尽量保持网络和测试条件一致。它只测本机到 DERP 的探测延迟，不能证明某个设备使用了该地区，也不是设备端到端延迟。上游 netcheck JSON 格式不保证稳定。

## English quick reference

Use `status` for a local, redacted snapshot and `netcheck` for opt-in connectivity probes. Compare two offline captures with `compare status BASELINE CURRENT` or `compare netcheck BASELINE CURRENT`. Status comparison requires the same local Tailscale node; DERP comparison requires the same region map. Unknown paths and missing probes are not failures. Keep raw captures private.

Run the fixture tests: `python3 -m unittest discover -s tests -v`.
