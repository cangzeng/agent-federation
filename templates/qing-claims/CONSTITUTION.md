# qing-claims 宪法（v1 模板）

> 本文件是 `qing-claims` 独立仓的模板；复制到该仓后由 owner 签字生效。母仓 `agent-federation` 不据此文件签发任何状态。

1. 行状态只能由机器检查结果改变；散文不改变状态。
2. Append-only：撤回、降级、升级都是新事件，旧行永驻（git 即哈希链，不重建）。
3. 登记官＝主张者；任何评级升级必须过延迟杆：≥Δ（默认 7 天）＋新证据（T 时刻不存在的工件哈希）。
4. 每行必须带外部锚（文献锚 / 公开工件 sha256 / CANGZENG 回执，三选一以上）；缺锚只许以 `anchor: none_declared` 入册，且该行永久排除于一切聚合支持数。
5. genesis 回填不构成全量审计证明；整册 `UNMEASURED` 直到首例外引事件落回执。

## 声明

- 本册登记官与 CANGZENG 登记官为同一自然人（related-actor 显式申报）。
- 本册与 CANGZENG 治理绝缘；CANGZENG 不得将本册主张引为登记状态，本册可将 CANGZENG 事件作为外部文献锚。
- owner 失活即全册冻结；不设副手；不盖 `ACCEPTED` 或 `VERIFIED` 的章。