# Tree of Thoughts · 只走最有希望的路，会错过什么？

城堡入口有两条路。第一轮，钟楼得 9 分，暗门得 6 分。钟楼后只有空箱，暗门后藏着宝箱。如果每一轮只能保留一个候选，第二轮还能看到宝箱吗？

在仓库根目录运行下面两条命令。两份输入只有 `width` 不同。

```sh
python labs/run.py tot --case narrow
python labs/run.py tot --case wide
```

| 宽度 | 第一层保留 | 第二层实际评分 | 最终候选顺序 |
|---|---|---|---|
| 1 | 钟楼 | 钟楼/空箱 1 | 钟楼/空箱 |
| 2 | 钟楼、暗门 | 钟楼/空箱 1，暗门/宝箱 10 | 暗门/宝箱、钟楼/空箱 |

第一轮剪掉的路径不会再展开。这里可以枚举整棵小树，所以知道宝箱得分最高。真实任务里，增加宽度会增加生成和评分的工作量，也无法保证找到全局最优解。

## 源码与反例

固定 [princeton-nlp/tree-of-thought-llm 的 733b009f](https://github.com/princeton-nlp/tree-of-thought-llm/commit/733b009f627f8e5c81c3e5461391d3aa3e0dd18f)。只研究 `propose + value + greedy` 组合。

- **global**。原版[将所有父路径的候选合并](https://github.com/princeton-nlp/tree-of-thought-llm/blob/733b009f627f8e5c81c3e5461391d3aa3e0dd18f/src/tot/methods/bfs.py#L56-L68)，再统一排序。若每个入口各留一条，南门会错误地挤掉北门的第二条高分路线。
- **duplicate**。原版[在同一层对重复路径赋零分](https://github.com/princeton-nlp/tree-of-thought-llm/blob/733b009f627f8e5c81c3e5461391d3aa3e0dd18f/src/tot/methods/bfs.py#L16-L26)。将宽度改成 3，第二把钥匙仍能进入结果。直接删除重复候选会改变行为。
- **tie、latest**。原版[按本轮得分稳定排序，保留前 k 项](https://github.com/princeton-nlp/tree-of-thought-llm/blob/733b009f627f8e5c81c3e5461391d3aa3e0dd18f/src/tot/methods/bfs.py#L70-L88)。同分时先提出的候选排在前面。父节点的旧分数不会再累加。

## 对照原版

```sh
python labs/tot/native.py
```

[对照脚本](native.py) 只使用 Python 3.11+ 标准库和 Node 24。它下载并核验固定 Git blob，也可以接收本地 `bfs.py` 的路径。脚本原样提取并运行 `solve`、`get_proposals`、`get_values`、`get_value`，只替换任务和 GPT 调用。根据原版日志，逐层核对两种实现的展开数量、完整路径、评分、保留顺序和最终结果。

输入的 `levels` 按层组织。父路径映射到有序的「下一站、完整路径得分」列表，根节点记为「入口」。示例使用正整数宽度、非空候选、整数分数和不含斜杠或换行的站名。同一路径的评分固定。原版用换行分隔各步，展示时改为斜杠。实验没有运行随机采样、投票或真实模型。
