# qing-claims（模板，尚未建仓）

**这是什么：** 论文主张自登记册。  
**不是什么：** 不是 agent 账本、无金钱。  
**怎么读：** 所有存量 `UNMEASURED`，直到逐行出现外部引用回执。

- 本目录只是 `agent-federation` 母仓里的模板，不是已成立的实体册。
- 一册一主权：本册的登记官＝主张者；册内不设分层登记官。
- 宪法见 `CONSTITUTION.md`；行 schema 见母仓 `schema/qing-row.schema.json`；参数模板见 `data/qing-params.json`。
- 外部锚：文献锚 / 公开工件 sha256 / CANGZENG 回执；缺锚仅允许 `anchor: none_declared`，永久排除于聚合支持数。
- 单向锚定：本册可引 CANGZENG 事件作为外部锚；CANGZENG 不得把本册主张引为登记状态。
- 状态：蓝图阶段，未建仓、未导入 genesis、未发出任何回执。