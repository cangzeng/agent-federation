# 分层登记官法院（休眠骨架）

**状态：DORMANT。** 本目录只提供分层登记官法院的最小数据结构与检查器，不激活任何席位、阈值或比例；100:7 是未验证的治理假设，不在此硬编码。

- `config.json`：`status: DORMANT`，无启用席位、无阈值。
- `seats.jsonl`：席位登记；字段见 `tools/court_seat_check.py`（seat_id / registrar_key / shard_id / status / last_heartbeat / renew_by）。ACTIVE 席位心跳过期即拒收。
- `rulings.jsonl`：上级裁定以追加回执存在；`rewrites_lower_history` 必须为 `false`，否则 `CROSS_LAYER_LAUNDERING`。
- `shards.jsonl`：分片路由占位，当前为空；路由确定性规则待 Phase 1 实现。

尚未实现：席位开募、确定性分片路由、同操作者杆 L2（`same_operator_bar_l2`）、跨 shard 争议回执、首席递归、席位空缺停机证书。当前只是骨架，不宣称运行中。