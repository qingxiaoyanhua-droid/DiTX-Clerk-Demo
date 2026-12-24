# DiTX-Clerk Demo | 会议 Agent 的证据检索与可靠入队

[![Checks](https://github.com/qingxiaoyanhua-droid/DiTX-Clerk-Demo/actions/workflows/checks.yml/badge.svg)](https://github.com/qingxiaoyanhua-droid/DiTX-Clerk-Demo/actions/workflows/checks.yml)

Atlas 项目的负责人从 Lin 变成 Zhou。后来有人提议改为 Chen，但没有确认。此时旧版审批被再次提交，系统应该把任务交给谁？

这个独立编写的教学示例用四条合成记录演示会议 Agent 的两个工程问题。如何根据历史证据确定当前负责人，以及怎样防止旧审批和重复提交造成错误派发。所有输入均为虚构数据，运行过程不联网。

| 想验证的问题 | 可运行的证据 |
|---|---|
| 新提案会覆盖已确认决策吗？ | [版本检索与审批校验](meeting_demo.py) |
| 同一条请求并发提交八次会怎样？ | [独立数据库连接的并发测试](test_demo.py) |
| 路由策略改动后怎样发现退化？ | [逐条回放](replay.py) · [合成评测集](golden.json) |

## 运行

在本目录使用 Python 3.10 或更高版本执行，仅需标准库。

```bash
git clone https://github.com/qingxiaoyanhua-droid/DiTX-Clerk-Demo.git
cd DiTX-Clerk-Demo
python meeting_demo.py
python -m unittest -v
python replay.py
```

第一条 Python 命令的输出

```text
atlas -> Zhou (evidence: M02)
Approval missing or stale
queued
duplicate skipped
```

## 为什么要保留证据版本

| 步骤 | 只取最近提及 | 只取已确认决策 |
|---|---|---|
| 查 Atlas 当前负责人 | Chen，来源 M03，仍在提议中 | Zhou，来源 M02 |
| 回看版本 1 | Lin，来源 M01 | Lin，来源 M01 |
| 版本 2 有两条冲突记录 | 依赖输入顺序 | 停止并请求复核 |
| 六条合成用例完全匹配 | 4/6 | 6/6 |

两种策略共享项目和版本范围。回放逐条输出候选会议、未确认记录、实际结果和预期结果。状态、负责人、来源会议三个字段必须全部匹配。新策略有一条不匹配就会使回归检查失败。这六条手写用例只验证指定行为，无法估计真实会议准确率。

## 设计与边界

1. 按项目隔离，选取已确认的最高版本，保留来源会议。缺少证据或同版本有冲突时停止。
2. 模拟审批结果必须匹配当前决策。真实系统还需要校验审批人身份、授权范围，并在提交时验证决策仍有效。
3. SQLite 主键保证同一操作 ID 仅入队一次。并发测试用独立连接向同一数据库提交八次，并在新连接中重放。相同 ID 携带不同内容会报错。

该示例只覆盖结构化决策和本地入队。没有包含企业源码、录音、模型推理、真实审批服务或外部任务派发。外部系统成功创建任务后响应丢失，仍需通过下游幂等接口或回执对账处理。
