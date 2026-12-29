# 分层登记官法院互动协议（休眠期）

**状态：DORMANT / 非激活文书。** 本文件与 `court/config.json` 的 `status` 一致：当前没有开席、没有阈值、没有生效比例。`100:7` 是未验证的可调假设，不在此硬编码；任何席位或规则启用都必须走显式修订 PR，并同时更新 schema 版本与检查器。

本协议只约束一件事：**登记官之间不建立对话信道，只通过可复算的 append-only 工件发生关系。** 说出口的解释、私信、会议纪要若未落成此处定义的工件，对账本没有任何效力。

## 1. 与现有文件的对应

| 文件 | 当前 schema（以现有检查器为准） | 本协议的用法 |
|---|---|---|
| `court/config.json` | `schema_version`、`status`、`routing_salt`、`routing_modulus`、`note` | 只提供确定性路由参数；状态保持 `DORMANT` |
| `court/shards.jsonl` | `schema_version`、`shard_id`、`routing_key`、`assigned_at`、`status` | `routing_key -> shard_id` 的确定性分片登记 |
| `court/seats.jsonl` | `seat_id`、`registrar_key`、`shard_id`、`status`、`last_heartbeat`、`renew_by` | 席位是签名端点，不是聊天参与者 |
| `court/rulings.jsonl` | `ruling_id`、`case_id`、`appeal_from`、`decided_by`、`decision`、`lower_row_hash`、`rewrites_lower_history`、`appended_at` | 上级裁定的追加回执；`decision ∈ {UPHOLD, OVERTURN, REMAND}` |

现有的 `court/rulings.jsonl` **不是**逐席位的 verdict 日志：它没有 `verdict`、`rule_id`、`applied`、`ref_sha` 或 `supersedes` 字段。把新字段硬塞进 v0.1 会直接撞上 `court_ruling_check.py` 的 `ALLOWED = REQUIRED` 门。因此本协议只使用现有字段与现有三个检查器，不另造一套并行 schema。

## 2. 分工与单写者

- **分片不协商。** `shard_id` 由现成路由函数计算：`sha256(f"{routing_salt}\\0{routing_key}")` 前 16 个十六进制字符对 `routing_modulus` 取模，格式化为 `S-XXXX`；`court_shard_check.py` 复算校验。分片变更只能走显式修订，不靠席位间商量。
- **席位到分片的绑定只看 `seats.jsonl`。** 一个 `seat_id` 与一个 `registrar_key` 在登记表中唯一；`court_seat_check.py` 拒绝重复席位、重复公钥和过期的 `ACTIVE` 心跳。
- **写-写冲突在物理上消去。** 当前休眠期没有逐席文件；共享的 `court/rulings.jsonl` 只能追加，任何改动都经 PR 审查后合并。未来若启用逐席串（`court/seat.<seat_id>.jsonl`），必须由另一次修订同时定义其 schema 与检查器；本文件**不假装这些文件已经存在**。
- **一份主张只有一个裁定。** 以 `(case_id, lower_row_hash)` 作为同一争议对象的机械键；同一键下不允许出现两条并列生效的裁定，详见第 4 节。

## 3. 互动语法

### 3.1 当前已可执行的唯一交互：追加裁定回执

`court/rulings.jsonl` 的一行就是一次完整交互。它的硬形状由 `court_ruling_check.py` 决定：

- `ruling_id` 格式为 `RUL-0000`，全文件唯一；
- `case_id` 格式为 `CASE-…`；
- `appeal_from` 必须是 `S-0000` 形态的分片号；
- `decided_by` 必须是 `SEAT-0000` 形态的席位号；
- `decision` 只能是 `UPHOLD`、`OVERTURN`、`REMAND`；
- `lower_row_hash` 是 64 位小写十六进制；
- `rewrites_lower_history` 必须为 `false`，否则报 `CROSS_LAYER_LAUNDERING`；
- `appended_at` 必须是带时区的 ISO-8601 时间；它给出 append-only 全序，谁先谁后由字段本身计算，不靠回忆。

### 3.2 预留但未启用的交互类型

对话式争论常被拆成 `objection`、`answer`、`ack`、`heartbeat`、`ruling` 等事件。当前 v0.1 只有 `seats.jsonl` 的心跳字段与 `rulings.jsonl` 的裁定行；**其余 type 没有落盘 schema，不得在文档或数据里冒充已存在。** 将来若启用逐席事件串，必须同时满足：

1. 单写者：每席只追加自己的串，不写别人的串，也不改共享汇总表；
2. 每条事件带 `ref_sha`（或等价的内容寻址引用）与带时区时间戳；
3. `ruling` 必须带可机检的规则引用，`objection`/`answer`/`ack` 分别有固定必填字段；
4. 不允许出现 `discussion`、`chat` 或任何无形状门槛的自由文本 type；
5. 新 type 先改 schema 版本与检查器，再由修订 PR 启用。未满足这些条件前，讨论只能以提案形式留在 PR 文本，不进入账本。

### 3.3 静默原则

对本法院而言，只有通过检查器的 JSONL 字段产生效力。口头、邮件、私信或会议达成的一致若未追加成上述工件，**自动无效**；这不是靠自觉禁言，而是因为账本只读这些字段。

## 4. 冲突判据（`tools/court_conflict_check.py`）

在现有 schema 上，冲突只有三种机械类别，全部由确定性字段计算，不做自由裁量：

| 类别 | 判据 | 输出与处置 |
|---|---|---|
| `DUPLICATE` | 同一 `ruling_id` 出现多次；或同一 `(case_id, lower_row_hash)` 出现多条裁定且 `decision` 全部相同 | `FAIL DUPLICATE ...`；不选边、不删除历史 |
| `CONTESTED` | 同一 `(case_id, lower_row_hash)` 出现多条裁定且 `decision` 不全相同 | `FAIL CONTESTED ...`；争议对象置为未决，不选边 |
| `MISAPPLIED` | `decided_by` 在 `seats.jsonl` 中不存在；或该席位不是 `ACTIVE`；或席位 `renew_by` 早于裁定 `appended_at` | `FAIL MISAPPLIED ...`；该裁定不得视为有效席位动作 |

补充边界：

- 写-写同一文件在单写者/PR 串行化下不构成数据状态，故没有对应的第四类；Git 合并冲突属于工具层，不是账本冲突。
- 规则本身有歧义时，只能提修订 PR 改规则文本并提升 `schema_version`；旧行不追溯改写。这也是现有 `rewrites_lower_history: false` 与跨层不漂白律在法院层的落点。
- `same_operator_bar_l2`（同一操作者不得同时占多席）目前仍只是激活前条件：现有 `seats.jsonl` 没有 operator 字段，本 PR 不假装它已强制；在 schema 修订补上该字段与检查器前，法院保持 `DORMANT`，不得宣称已运行。
- 本检查器只证明形状与冲突读数；不证明外部身份真实、不证明裁定实体正确，也不替代各成员册自己的 verifier。

## 5. 检查

```text
python tools/court_conflict_check.py
python tools/check_all.py
python -m unittest discover -s tests -v
```

`court_conflict_check.py` 读取 `court/config.json`、`court/shards.jsonl`、`court/seats.jsonl`、`court/rulings.jsonl`，先调用现有的 `court_shard_check`、`court_seat_check`、`court_ruling_check` 做形状/路由/心跳/不漂白检查，再输出上述三类冲突；无错误时打印 `PASS court_conflict ...`，否则打印 `FAIL ...` 并以 1 退出。该检查已接入 `tools/check_all.py`，但**不改变**法院的 `DORMANT` 状态。
