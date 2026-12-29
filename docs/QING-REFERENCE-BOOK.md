# qing-claims 参考册蓝图

**状态：参考蓝图 + 已落地实体册。** 本文件把附件中 `qing-claims` 自登记册的宪法、schema、检查器、阶段和治理边界写清；实体仓 `github.com/cangzeng/qing-claims` 已创建并登记于母仓 `data/books.jsonl`（owner key `ed25519:d5c82f5dedb7bf20b783fa5d1810cb1896686265815855ef3393f942678b0640`）。当前 43 条 genesis 簇级行（3 种子 + 40 系列簇），全部 `UNMEASURED`；外引回执 0 条。

## 1. 名称与位置

- 仓名：`github.com/cangzeng/qing-claims`
- 组织：`cangzeng` 下独立仓；与 CANGZENG 治理绝缘，独立 README、独门、独立声誉面、可独立烂掉。
- 与 `agent-federation` 的关系：母仓只登记它的元数据与桥引用；不承载其 claim 行，不改写其历史。
- README 第一屏三句话：
  1. 这是什么：论文主张自登记册。
  2. 不是什么：不是 agent 账本、无金钱。
  3. 怎么读：所有存量 `UNMEASURED`。

## 2. 五行宪法（v1，owner 签字生效）

1. 行状态只能由机器检查结果改变；散文不改变状态。
2. Append-only：撤回、降级、升级都是新事件，旧行永驻（git 即哈希链，不重建）。
3. 登记官＝主张者；任何评级升级必须过延迟杆：`≥Δ`（默认 7 天）＋新证据（T 时刻不存在的工件哈希）。
4. 每行必须带外部锚（文献锚 / 公开工件 sha256 / CANGZENG 回执，三选一以上）；缺锚只许以 `anchor: none_declared` 入册，且该行永久排除于一切聚合支持数。
5. genesis 回填不构成全量审计证明；整册 `UNMEASURED` 直到首例外引事件落回执。

模板文件：`templates/qing-claims/CONSTITUTION.md`。

## 3. 行 schema `aml-qing-row/v1`

关键字段：

- `row_id`：`QING-YYYY-NNNN`
- `claim`：`statement`、`series`、`source_doc`
- `evidence_grade`：系列级默认；AD 系默认 `FRAMEWORK_ANALYSIS`，猜想系默认 `OPEN_PROBLEM`
- `conditional_depth`：`needs[]`、`missing_lemma`
- `external_anchor[]`：`type`、`ref`
- `falsification_window`：`expires_at`、`refresh_rule`
- `readings[]`：`value`、`lineage`、`inherits`、`calibration`
- `status`：`REGISTERED` / `SUSPENDED` / 其他事件化状态
- `events[]`：`type`、`at`、`evidence_hash`

读数四态（结构固定 / 猜想承载 / 参数化 / 已归档）与唯一继承规则、校准声明进入 schema 字段，不写成口号。完整 schema 见 `schema/qing-row.schema.json`。

## 4. 检查器

| 工具 | 职责 | 注毒必拒 |
|---|---|---|
| `delay_bar_check.py` | 升级事件：Δ≥7 天且新证据哈希≠既往任何哈希 | 6 天 23 小时升级；换文件名同内容冒充新证据 |
| `anchor_check.py` | 外部锚存在性 + 工件哈希比对；禁自指 | 锚 404；sha 不匹配；行 A 锚行 B、行 B 锚行 A 的对环 |
| `window_check.py` | 到期自动 `SUSPENDED`（不是 `FAIL`）；续期=新事件 | 原地改 `expires_at`；过期行仍显 `REGISTERED` |
| `receipt_lint.py`（vendor，钉 sha） | 回执形状 | 沿用 math-ledger 注毒集 |
| `append_only_check.py` | git base..HEAD diff 零删除零改写 | 删行、改旧行哈希 |

说明：本母仓的 `tools/` 是**联邦母仓**的检查器；`qing-claims` 的五个检查器已独立落在 `https://github.com/cangzeng/qing-claims/tools/`，含 18+ 注毒测试与远端回执校验（`receipt_lint.py --verify-remote` 抓取工件、校验 sha256 与行号出现）。上表保留为设计规格与验收口径。

## 5. 施工阶段

- **Phase 0（立项后 2~3 天）**：建仓 + 宪法 + vendor + 三个新 checker 注毒全过 + genesis 批导入。genesis 不按 92 篇逐篇入，按主张簇聚合约 30~50 行；系列级默认 grade；全部 `UNMEASURED`；genesis 回执写明“回填≠审计”。CI 先 advisory 一周转 blocking。
- **Phase 1（常态运转）**：每篇新论文**成稿前先注册**；每周窗口扫描出 `SUSPENDED` 回执；升级走延迟杆。每篇新增成本分钟级。
- **Phase 2（桥激活，事件驱动）**：首例外引事件（任何外部工件引用某行）落回执后，该行 `UNMEASURED` 解除——逐行解除，不整册解除；外引计数在 n<10 前一切率类 `UNMEASURED`。

## 6. 治理与例外条款

- 元层（宪法、params）只有 owner 一个签名面；想设副手的那一天＝实验问题变质，正确动作是另开多主权实验仓，不在本册加人。
- owner 失活即全册冻结——自登记随主权死亡，无继承模糊，这是特性。
- 无锚纯思辨允许入册（`none_declared`），但永禁进任何“已支持”聚合。
- Δ 与 grade 跳变规则进 `data/qing-params.json`，修订走修正案，不改正则码。
- 模板参数见 `templates/qing-claims/data/qing-params.json`；比例、阈值未验证者必须明标可调。

## 7. 边界与失败诊断

- 延迟杆防的是“未来的我”被当下的我收买，防不了主权整体自欺。
- 本方案全部构件在别处有原型（延迟杆＝同操作者杆换轴、窗口＝停机证书、genesis 声明抄 PR-C），但“自登记”作为完整制度没有先例样本。
- 首个读数来自 owner 自己的语料；若一年后升级率≈100%（注册即终态），那是虚荣档案馆的确诊回执，整册撤下转 no-go 资产，不局部打补丁。
- 当前落地读数：实体仓已创建并登记；43 条 genesis 为簇级回填（不是 92+ 篇逐篇提炼），全部 `UNMEASURED`；外引回执 0 条，尚无外部引用事件；不宣称已有第三方验证。