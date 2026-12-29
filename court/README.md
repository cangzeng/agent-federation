# 分层登记官法院（休眠轨道）

**状态：DORMANT。** 本目录提供分层登记官法院的数据结构、检查器与确定性路由；不激活任何席位或阈值。`100:7` 是未验证假设，不在此硬编码。

- `config.json`：`status: DORMANT`；`routing_salt` 与 `routing_modulus` 定义确定性分片桶，改动须走显式修订。
- `shards.jsonl`：`routing_key -> shard_id` 确定性分片登记，`court_shard_check.py` 复算校验；当前仅 `qing-claims -> S-9408`。
- `seats.jsonl`：席位登记（seat_id / registrar_key / shard_id / status / last_heartbeat / renew_by）；ACTIVE 席位心跳过期即拒收；当前为空（未开席）。
- `rulings.jsonl`：上级裁定以追加回执存在；`rewrites_lower_history` 必须为 `false`，否则 `CROSS_LAYER_LAUNDERING`；当前为空。
- `PROTOCOL.md`：休眠期互动协议——登记官之间不设对话信道，只追加可复算工件；记录现有 schema 边界、三类冲突判据与未启用的预留语法。
- `RECRUITMENT.md`：休眠期席位招募标准与激活前条件。

## 检查

```text
python tools/court_shard_check.py
python tools/court_seat_check.py
python tools/court_ruling_check.py
python tools/court_conflict_check.py
python tools/gluing_check.py
```

`court_conflict_check.py` 只读取现有 `config.json` / `shards.jsonl` / `seats.jsonl` / `rulings.jsonl`，不新增 schema 字段；输出 `DUPLICATE` / `CONTESTED` / `MISAPPLIED` 三类冲突，并给出 PASS/FAIL。

## 仍未接线

`same_operator_bar_l2`（同一操作者跨席位任职的 L2 冲突杆）只保留为数据字段提案，尚未成为启用规则；席位空缺停机证书与首席递归未启用；逐席事件串（`court/seat.<seat_id>.jsonl`）尚不存在。以上均不宣称运行中。