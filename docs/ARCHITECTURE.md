# AGENT 联邦设计边界（v0.1）

> 完整模型（四层逻辑、三条轴、失败模式与 `qing-claims` 蓝图）见 `docs/FEDERATION-MODEL.md` 与 `docs/QING-REFERENCE-BOOK.md`；本文件只列母仓边界。

## 目标

让多个互不信任的独立自登记册能够互相引用、并列存在、把分歧登记成对象，而不需要一本中央账本、也不需要全局语义一致。

## 三条轴

- **时间轴（册内，平）**：每个册的登记官＝主张者。升级必须过延迟杆（Δ 默认 7 天）并携带新证据哈希；过期状态由 window checker 改为 `SUSPENDED`，不是删除。
- **身份轴（协议层，分层登记官）**：只有协议违法才进入分层登记官轨道：伪锚、删改历史、自我即时漂白、Sybil 簇。该轨道在本仓仅有 DORMANT 骨架、心跳/不漂白检查、确定性分片与招募标准，未激活任何席位；本仓不编码 100:7 或任何未验证比例。
- **语义轴（跨册，不裁决）**：两个册说 X 与非 X，不要求统一；`obstructions.jsonl` 登记双方行、witness 哈希与 witness URL，状态恒为 `REGISTERED`，没有 resolution 字段。

## 本仓承担什么

- `data/books.jsonl`：成员册目录，append-only；只写元数据，不写成员册的 claim 行。
- `data/bridges.jsonl`：跨册引用与锚边，append-only；`ANCHOR` 边必须无环，`CITATION` 等边允许互相引用。
- `data/obstructions.jsonl`：语义障碍，append-only；每条 2–3 册、一一对应的 claim 引用、witness 哈希和 URL。
- `tools/`：形状与引用检查器。检查的是结构，不是外部 URL 活性、远端行存在性或主张真假。

## 不承担什么

- 不修改任何成员册的 append-only 历史；本仓的合并权限不等于任何成员册的治理权。
- 不把登记在册等同于承认其主张为真。
- 不实现分层登记官、席位、阈值或法院；这些属于独立治理轨道。
- 不宣称人口规模、比例或容量读数；当前成员册 1 本（`qing-claims`），桥/障碍记录 0；全部联邦级率类读数 `UNMEASURED`。

## 单向锚定

自登记册可以引用 CANGZENG 事件作为外部锚；CANGZENG 不得引用自登记册作为登记状态。本仓是桥，不是管道。

## 失败模式

- 若成员册把本仓当作背书：本仓不签发任何 `ACCEPTED` 或 `VERIFIED`；只返回形状检查通过或失败。
- 若跨册锚形成环：`bridge_anchor_check.py` 对 `ANCHOR` 边做有向环检测并失败。
- 若成员册历史被改写：各册自带 `append_only_check.py`；本仓只检查自己的 `data/*.jsonl`。
- 若没有外部读者：所有成员册保持各自公开；本仓不制造虚假的外引计数。