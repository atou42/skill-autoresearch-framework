# Skill Autoresearch Framework

一套用于优化 AI skill、prompt、reviewer 和 agent workflow 的轻量实验框架。

它解决的不是“怎么写一句更好的 prompt”，而是“怎么证明一次 skill 改动真的变好了，并且没有破坏原本能力”。框架把优化过程拆成固定评测、受控改动、证据记录和保留决策，让每一轮实验都能复盘。

## 核心思想

框架有三层。

`target` 是允许被改的对象，比如 `SKILL.md`、模板、工作流说明、reviewer prompt 或少量校验脚本。

`harness` 是固定评测系统，比如测试集、确定性检查、LLM judge、回归门和 promotion policy。

`program` 是优化循环，负责选择失败簇、生成候选改动、运行评测、读取结果、决定 keep 或 discard。

最重要的纪律是：优化 target 时，harness 必须冻结。发现 harness 不够好时，应该开一个单独的 harness-validation 任务，而不是在同一轮里边改目标边改评分规则。

## 适用场景

适合已经有明确失败样例、回归门或评测标准的 skill 优化。比如某个文档生成 skill 经常漏掉 API 错误响应，某个 reviewer prompt 会放过证据不足的结论，某个 agent workflow 经常在异常路径里吞错。

不适合需求还没想清楚的早期探索。没有 harness 时，先设计评测，再做 autoresearch。

## 快速开始

先初始化一个 run bundle：

```bash
python3 scripts/init_run.py \
  --target-name demo-spec-writer \
  --target-type skill \
  --profile-name demo \
  --output-dir runs/demo-spec-writer
```

这会生成一组可复盘文件，包括 baseline、ledger、mutation policy、promotion policy、profile、iterations、reports 和 patches。

项目里带了一个可运行 demo，可以看到一次失败到保留的完整闭环：

```bash
cp -R examples/demo-spec-writer runs/demo-spec-writer/example

python3 scripts/run_loop.py \
  --run-dir runs/demo-spec-writer \
  --profile-path examples/demo-spec-writer/profile.json \
  --once
```

运行结束后看：

```bash
cat runs/demo-spec-writer/experiment-ledger.tsv
cat runs/demo-spec-writer/iterations/exp-001/results/eval-summary.json
```

## Run Bundle 结构

`baseline.json` 记录当前已接受版本、初始分数、失败模式和冻结评测信息。

`mutation-policy.json` 规定哪些文件能改、哪些不能改、哪些能力必须保持。

`promotion-policy.json` 规定什么情况可以 keep，什么情况必须 discard 或 escalate。

`experiment-ledger.tsv` 是每轮实验的审计账本。每个 keep、discard、blocked、escalate 都应该有证据。

`profiles/` 保存不同目标和评测配置。一个 run 可以有多个 profile，但同一轮只跑一个。

`iterations/` 保存每轮实验的输入、输出、命令日志、评测结果和决策。

`patches/` 保存每轮改动痕迹。

## 一轮实验怎么判断

一次 keep 必须同时满足几件事：blocker gate 没坏，改动符合 mutation policy，有明确证据证明结果更好，或者能力不退步但复杂度、成本、延迟、不确定性下降，并且保留状态有 commit hash 或等价的版本标识。

出现 blocker regression、严重新增失败、证据不足、改动太大无法归因，或者没有记录保留版本时，应该 discard。

如果收益和风险都真实存在，或者边界需要人判断，就 escalate。

## 为什么要保守

AI 生成的优化很容易变成自我批准。候选模型会写出更会讨好评测器的文本，评测器也可能因为表述更顺就给高分。这个框架要求 target、harness 和 judge 边界分开，目的是让“看起来更好”必须变成“证据上更好”。

## 目录说明

`scripts/init_run.py` 用来创建新的 run bundle。

`scripts/run_loop.py` 是可恢复的轻量控制器。

`examples/demo-spec-writer/` 是一个玩具示例，用来演示 target、harness、mutator、decider 如何接在一起。

`docs/expert-brief.md` 是给评审专家看的框架说明。

## 开源边界

这个仓库只包含通用框架和玩具示例。真实业务 case、私有路径、模型账号、内部评测数据、团队工作流不应该进入仓库。

## License

MIT
