# 竞品业态分析报告与交付套件规范

- **单企业基线（默认）**：仅输入单家企业时只输出客观基准事实，不生成竞争总分、域分、排名、领先性或市场份额；`specialty_scores.average` 保持为 `None`。
- **1 vs N 竞品对标套件**（传入 `--competitors` 或 `--discover-peers`）：在同目录同步产出：
  1. `竞品多维横向对标矩阵_<主企>.xlsx`（5-Sheet 含公式对标矩阵 & 逐家 Battlecard）
  2. `竞品多维业态攻防汇报_<主企>.pptx`（9 页 16:9 汇报，严格不虚构缺口、负面舆情单列不抵消）
  3. `竞品雷达对比沙盘_<主企>.html`（离线交互大屏，含静态内嵌 ECharts SVG，零外部 CDN）
  `review_report.py --review` 审核终稿时自动联动重建上述交付套件。

## 一、章节与字段

1. 查询对象与口径：主体、匹配方式、覆盖域、时间、缺口。
2. 数据总览：专利/商标/资质/招投标/舆情事实指标，每项带口径提示。
3. 核心分析：主体、专利、商标、招投标、经营、资质、舆情；空章节整体跳过。
4. 代表性记录：只复述同报告指标，不重新计算。
5. 特征与洞察：证据字段 + 解释 + 不能推断的边界。
6. 数据口径与来源。

## 二、内容整理（原始值 → 标签 → 证据）

| 原始字段 | 规范展示 | 证据位置 | 禁止 |
| --- | --- | --- | --- |
| `patentCount` | 专利总数（上游原值） | `core_analysis.patent` | 与类型字段相加后冒充独立总数 |
| `inventionAppPatentCount` 等 | 发明申请/发明授权/实用新型/外观设计分列 | patent | 把“申请”和“授权”合并成有效专利 |
| `patentTypeAppTimeStat` | “年份：类型 数值”逐项文本 | patent | 输出原始 JSON/数组 |
| `tmCount` / `tmValidNumber` / `tmInvalidNumber` | 总数/有效/无效/本年新增分列 | trademark | 用有效数覆盖总数 |
| `tmTypeList` / `tmStatusList` | 按上游类别与状态逐项列出 | trademark | 擅自合并近似类别 |
| `certificateCount` / `certNumberThisYear` | 证书数与年度获证数 | qualification | 推断资质等级或履约能力 |
| `bidding_total` | 招投标记录总量 | bidding | 当作中标次数或收入 |
| `winbidStatList` 合计 | 中标标的统计合计 | bidding / metrics | 当作市场份额 |
| `newsSentimentStats` | 负面/中立/正面/未知 + 总量 | news | 只报正面占比、隐去负面 |

- 英文 key 必须转为中文标签；数值逐项保留；未知写“未返回”，不得写成 `0`。
- 分类合计必须写明“类型合计”，不得与上游 `patentCount` 混用。
- 金额、比例、日期按上游精度保留；名称不拼接主体。

## 三、语义审校门禁

1. **单主体限制**：没有可比企业或行业分母时，禁止“领先/落后/排名/份额/竞争力强弱”。
2. **主题归类**：专利与商标是两个主题；只有同一字段或明确统计口径支持时才合并为“知识产权布局”，且只描述记录并存。
3. **同义合并**：仅在上游明确别名或至少两条记录指向同一对象时合并；不确定时保留原名。
4. **时间口径**：专利申请/公开年度、商标申请/注册年度、舆情月份分别标注；不同年份不可相加成“当前储备”。
5. **主体口径**：`subject.resolved=false` 时，全部指标标“同名检索线索，不归属该主体”，不得生成归属该主体的洞察。
6. **冲突与置信度**：上游字段冲突时并列展示并标“待核验”；样本/单页数据写“当前展示/样本”，不得称全量。
7. **保留风险**：负面舆情、空维度、未知项不删除；不得用正面声量对冲。

## 四、AI 审校交付门禁（草稿 → final）

`compose_report.py` / `compose_fusion_report.py` 的正常生成与 `--dry-run` 都只产出数据草稿：JSON 标记 `data_source.semantic_review.status=pending`，同时生成的 HTML/Markdown 带“数据草稿（待AI语义审校）”提示，不能作为最终交付。`apply_content_review`、`organize_report` 等确定性整理只做规则清洗，不是语义审校，不能替代当前 AI 的实际阅读。

```bash
python scripts/review_report.py --input output/draft.json --request output/review-request.json
# 当前 AI 阅读 output/review-request.json 的 report 后写 output/ai-review.json
python scripts/review_report.py --input output/draft.json --review output/ai-review.json \
  --output output/final/report.json --report-output output/final/report.html
```

`--request` 只读草稿并生成审校请求，不调用 MCP、外部模型 API 或新增查询；`--review` 应用当前 AI 的逐项判断，写出最终 JSON，并由同一 JSON 渲染 HTML/Markdown（需要 PDF 时加 `--pdf-output`）。两个命令都只允许写入本 Skill 的 `output/` 目录，且不能覆盖原草稿或审校文件。

### 审校响应 JSON

请求包含 `source_sha256`、`report`、`visible_section_keys`、`instructions`、`response_fields`。响应必须是 JSON 对象：

```json
{
  "source_sha256": "<与请求完全一致>",
  "summary": [
    {"text": "逐句摘要中的一句", "sources": ["/core_analysis/..."], "kind": "fact"}
  ],
  "normalizations": [
    {"sources": ["/core_analysis/..."], "category": "语义类别", "normalized": "规范表达", "evidence": "原文摘录", "reason": "归类理由"}
  ],
  "insights": [
    {"feature": "特征", "evidence": "证据摘录", "interpretation": "有依据的解读", "sources": ["/metrics/0"]}
  ]
}
```

- `source_sha256` 必须与请求一致；对不上表示草稿已变化，须重新生成请求，不能沿用旧判断。
- `sources` 使用本报告 JSON Pointer，只能指向实际存在的 `/subject/…`、`/core_analysis/…`、`/metrics/…`、`/caliber/…`、`/data_source/…`、`/analysis_request/…`。`/core_analysis/sections` 与 `/data_source/semantic_review` 只是章节定义/状态，不能作为事实依据；旧 `abstract`/`summary`/`insights` 也不能当事实依据。
- 每项至少一个来源，且不能重复同一路径；同一来源可支持多条判断。不能引用其他企业、其他案例、其他记录或常识来补本记录。
- `summary` 写 3–5 句有信息量的逐句摘要，其 `kind` 只能是 `fact`（有数据的事实）、`interpretation`（可回溯的解释）或 `limitation`（覆盖、口径、未查询限制）。没有数据依据时只能写 `limitation`，不能生成事实或业务解释。
- `normalizations` 是独立视图，不改写原始字段：`normalized` 做语义归类和别名合并，`category` 写类别，`reason` 写逐项理由。`evidence` 必填，由当前 AI 选择简洁可读的原文摘录作为“原文依据”列，并由同项 `sources` 支撑，完整原值仍保留在 draft/request 与来源 SHA 记录中。必须保留来源中的否定、最高、至少、至多、试用期、转正后、仅限、部分、疑似、待定、已失效等限定；不同主体、互斥金额或比例不能合并；没有实际归类需要时可为空。
- `insights` 的 `feature`、`evidence` 和 `interpretation` 都必须由同一 `sources` 支撑；`evidence` 是实际 AI 写的简洁可读证据摘录，保留来源数字、单位与限定；不推断上下游关系、低风险、经营能力或行业地位。
- 文本中的每个数字（含千分位、百分号与原始小数位）必须逐字出现在所引 values 中；`normalized`、`category`、`reason`、`evidence` 和洞察文本同样适用。不得发明派生数字或改变精度；需要派生指标时先在脚本中计算并写入报告，再引用。
- 只使用本次数据；不调用 MCP、外部模型 API，也不新增查询。审校文件是 `output/ai-review.json`，不是最终报告。
- 应用后 `data_source.semantic_review.status=reviewed`，并记录 `source_sha256`、原 `generated_at`、审校时间与判断证据；原查询时间和原件不变。`summary` 写入 `abstract`/`summary`/`executive_summary`，`normalizations` 写入 `core_analysis.ai_normalization`（独立表格），`insights` 写入 `insights`；原始字段不改写。

### 展示与交付核对

- 空板块连标题和目录一起隐藏，但隐藏只为展示：不能从 `quality_report` 的分母抹去未覆盖维度，也不能因此提高覆盖率。真实 `0`/`False` 原样保留；缺失 `-` 与未查询不等于 0；失败或未查询只在口径限制中简述，不补数据、不推断“无风险”。
- AI 标准化与摘要是解释视图，不新增数据来源，也不改变原始字段或源数据覆盖率。
- 最终 JSON 是草稿加实际审校后的新副本；最终 HTML/Markdown 必须从该 JSON 渲染，并核对章节、目录、图表和空板块。只有请求文件、草稿或手工润色件不算完成。

## 五、离线复核

`compose_direct.apply_content_review(report, calls=None)` 对冻结报告做纯本地整理：嵌套专利/商标/招投标/舆情字段转为中文可读文本，`专利类型统计合计` 在存在 `patentCount` 时改为“专利总数”，主体未确认时给指标与洞察追加归属限制。不调用 MCP，不改证据文件。

正常生成 `compose_direct.build_direct_payload`（`compose_fusion_report.py` 默认直连模式）在返回前调用同一函数，JSON/HTML/Markdown 使用同一整理结果；重复调用保持幂等，不会把已整理章节再次当作原始 JSON 覆盖。整理只重算章节填充数并保留构建时声明的章节总数，缺失维度不会被折叠成 100% 覆盖；`data["calls"]` / `_meta["calls"]` 存在时作为既有调用证据传入，不触发二次查询。

审校复核：完整保留有来源的摘要句子及采集层“数据缺口／主体解析受阻”提示；重审不得引用 `/core_analysis/ai_normalization` 等既有 AI 视图作为原始证据。HTML 与 Markdown 应使用一致的样本数量、趋势顺序及数据列，单元格中的竖线和换行不得破坏表格结构。
