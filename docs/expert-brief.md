# Skill Autoresearch 框架评审说明

这份说明给专家快速判断框架结构是否成立。它不是宣传稿，而是评审入口。

`skill-autoresearch` 是一套优化 skill、prompt、reviewer 和 agent workflow 的实验框架。它要解决的问题是，agent skill 经常靠经验手改，改完以后很难证明真的变好了，也很难知道有没有牺牲原本能力。框架把“改 skill”变成有 baseline、有评测、有边界、有记录、有 keep/discard 决策的实验流程。

## 一句话定义

这是一个面向 skill 和 agent workflow 的 bounded optimization loop。它固定评测系统，只允许目标文件在受控边界内变化，每一轮围绕一个失败簇提出假设、修改目标、运行评测、做 keep 或 discard 决策，并把证据写入可复盘的 run bundle。

## 核心模型

框架把优化过程拆成三层。第一层是 target，也就是允许被改的对象。第二层是 harness，也就是判断改动是否可接受的固定评测层。第三层是 program，也就是执行优化循环的控制层。

这个拆法的核心价值在于防止自我批准。target 可以被优化，但 harness 在同一轮优化中必须冻结。如果发现 harness 本身有问题，应该停止当前优化，把 harness 修正作为单独项目处理。

## 它想防住的失败模式

它主要防五类问题：prompt 越写越长但真实能力没提高；评测跟着目标一起漂移；总分提高但 blocker regression 被掩盖；一次实验改太多导致无法归因；同一个模型既写候选又当裁判。

## 标准运行方式

一次 run 应该先冻结 baseline，记录当前已接受版本、当前分数、失败模式、git 状态、模型状态和原始 target contract。然后写 mutation policy，明确哪些文件可改、哪些文件不可改、哪些能力必须保持。每一轮只选择一个 failure cluster，形成一个可检验假设，修改完成后运行固定 harness，再依据结果做 keep、discard、blocked、escalate 或 stop 决策。

一个 keep 不能只是口头决定。它必须有版本标识、snapshot 和 ledger 记录。discard 也要记录原因，避免后续重复踩同一个失败方向。

## 专家最该看的问题

先看 target、harness、program 的分层是否足够硬，是否还有候选顺手改裁判的通道。再看 ledger 和 artifact contract 是否能支撑外部复盘。然后看 bounded autonomy 的停止条件是否真实可执行。最后看这套体系在团队使用时的成本是否过高，是否需要更轻的 profile 和 harness 约定。

## 当前判断

这套框架的强项是边界意识强，能把 skill 优化从手工经验推进到实验工程。弱项是启动成本不低，需要先有靠谱 harness。它更适合用在已有失败样例、回归门和明确能力边界的 skill 上，不适合需求还很模糊时直接开跑。
