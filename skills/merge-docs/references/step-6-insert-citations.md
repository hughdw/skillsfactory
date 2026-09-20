# 步骤六：回填引用与外链

先按 [workflow-checklist.md](workflow-checklist.md) 锁定本步 contract，再根据 `kb-references.md` 把引用标签和底部链接定义写入 `kb-cited-draft.md`。

执行时遵守：

1. 读取 `kb-structured-draft.md` 和 `kb-references.md`
2. 以第 4 步保留下来的原句、原列表项和连续句组为匹配基线
3. 只在能精确定位的对应位置插入引用标签
4. 保留所有底部外部链接定义，统一写到文末
5. 无法精确定位时保留 `待确认`，不要按“语义最接近”强行匹配

## 引用处理方案

统一使用脚注格式 `[^N]`：
- 正文引用：`[^1]`、`[^2]` 等
- 底部定义：`[^1]: URL "标题"`
- 按顺序编号，无需区分来源

插入引用标签后，不改写已对齐 source docs 的正文表述。

将结果保存为 `kb-cited-draft.md`。
