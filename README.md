# ddpai · 黑往生 AI 打分实验

用 MAME 运行《怒首领蜂大往生 黑版》VERSION-B (NEW)，1P A-EX。长期目标是寻找可能超越人类高分纪录的整局路线，并检验哪些操作具有足够的容错，能交给玩家练习。

当前采用**进化搜索**。Python 修改控制策略，Lua 从 MAME 读取游戏状态、操作按键，候选只按游戏最终分排名。仓库包含一面完整路线、20 秒分段训练、复测脚本和实验记录。没有神经网络权重。

## Windows 快速开始

1. 下载本仓库 ZIP 并解压，或运行 `git clone https://github.com/losWater/ddpai.git`。建议使用短英文路径，如 `D:\ddpai`。
2. 准备 64 位 Python 3.10 或以上版本。脚本仅用标准库，Mac 测试版本为 Python 3.13。
3. 将 MAME 0.289 完整解压到项目中的 `mame` 目录，把你已有、与模拟器匹配的游戏文件放进 `mame\roms`。仓库不提供模拟器、ROM、BIOS 或存档。
4. **双击 `smoke.cmd`**。看到 `PASS` 就表示两条参考路线和一次重复读档均通过逐帧记录校验。该测试不会开始长时间训练。

默认目录如下。

```text
ddpai/
  smoke.cmd
  ddpai.py
  mame/
    mame.exe
    roms/
      ddpdojblk.zip
      ddp3.zip
      ... 其他由本机 ROM 集决定的依赖
```

已有 MAME 的话，可以在项目根目录打开 PowerShell，直接指定本机路径并在同一窗口运行。根目录下的 `roms` 也可用，优先级高于模拟器旁的 `roms`。

```powershell
$env:DOJ_MAME = 'D:\MAME\mame.exe'
$env:DOJ_ROMS = 'D:\MAME\roms'
py -3 ddpai.py smoke
```

若只有 `python` 命令，把下文的 `py -3` 换成 `python`。macOS 和 Linux 用 `python3`，通过环境变量指定可执行文件与 ROM 路径。

### 自检应该看到什么

| 重放 | 第 3414 帧累计得分 |
|---|---:|
| 普通组 2970 号 | 1,970,570 |
| 蹭环组 1919 号 | 1,893,930 |
| 再次读档跑 2970 号 | 1,970,570 |

每条路线核对第 2230 至 3414 帧共 1,185 行记录，包含分数、击破、残机、位置、HIT、计时器和按键等。校验通过只说明这些字段和 Mac 参考结果相同。Windows 实机效果待验证。

- `py -3 ddpai.py check` 单独检查版本和 ROM。Mac 对照环境也会报告 `ddp3_igs027a.bin` 的 `NO GOOD DUMP KNOWN`，随后显示 `best available` 并通过检查。其他缺失文件请以本机校验结果为准。
- 自检失败先看 `smoke\<本次目录>\mame.log` 和终端输出。训练日志在 `run\0` 至 `run\5`。如果 Lua 找不到文件，检查路径、非英文目录和写入权限。请使用支持 Lua 和内存存读档的 MAME。
- 先用匹配版本自检。不同版本、衍生模拟器或系统架构的回放可能失步。不要使用 Python 的 `-O` 参数，它会关闭验证断言。

## 跑一轮小实验

在根目录执行下列命令。第一条从六条起始路线各跑两次，同时最多开两个 MAME。第二条读取这 12 次的统计。

```powershell
py -3 ddpai.py train --workers 2 --trials 2
py -3 results.py
```

`--workers` 控制并行数（1 至 6）。`--trials` 是每个候选池的**累计目标**（1 至 1000）。普通组和蹭环组分别有三个独立候选池。每条策略可自由切换火力和停火。不会因为击破数、贴脸、无伤或特定操作加分。

复跑完整的两组各 3,000 次实验用下面的命令。它会接续本目录已完成的短测。Mac 历史运行约 49 分钟，训练目录约 471 MiB，Windows 性能需实测。

```powershell
py -3 ddpai.py train --workers 6 --trials 1000
py -3 results.py
```

每个候选池的随机种子固定。不要同时在同一个目录启动两轮训练。想从头开始可使用新副本。短段只比较约 20 秒结束时的累计分，起始分为 380,890。可用 `py -3 verify.py 1` 核对本轮 1 号候选，回放写入 `checks\1\record\stage1.inp`。完整 6,000 次完成后可依次执行 `py -3 duel.py watch` 和 `py -3 exact.py` 统计留敌对照，短测请跳过这两步。

## 一面整关

`py -3 ddpai.py stage1` 会从投币开始运行历史 6185 号策略，核对按键重放与原生 INP 重放。参考成绩为进入二面时 **5,679,910 分**。通过后终端会打印回放路径，用 `py -3 ddpai.py play "回放文件的路径"` 观看。INP 在本机生成。

若要从历史高分继续搜索，下面的示例会从六小时实验保留的 24 条不同分数路线出发，限时 300 秒，同时开两个 MAME。第四个参数指向起始策略目录，输出目录须为新路径。

```powershell
py -3 stage1/continue_train.py 300 2 stage1/runs/win01 stage1/baseline
```

`stage1/runs/win01/status.json` 记录进度，`best.json` 保存最高分策略，`best_clear.json` 保存成功过关的最高分策略。下次可把末尾的 `stage1/baseline` 换成已完成的 `stage1/runs/win01`，同时换一个新输出目录。要从早期起点独立运行，可用 `py -3 stage1/train.py 300 2 stage1/runs/fresh01`。整面搜索的候选顺序受并行完成时间影响。

## 研究记录

- [项目书 v0.1](docs/project.md) 是早期研究计划，其中引用的旧版实验包留在原工作区。
- [计分与 Hyper](docs/scoring.md) 和 [快速存读档测试](docs/savestates.md) 记录机制与性能测量方法。
- [激光计时器](docs/timer.html) 与 [主动停火对照](docs/stopfire.html) 是离线交互报告，下载仓库后用浏览器打开。
- [6,000 次结果](docs/data/attempts.csv)、[512 次补回射击对照](docs/data/controls.csv)、[逐架击破配对](docs/data/pairs.csv) 可独立复查。

主动停火实验中，有 5 种不同输入让小飞机晚死且在延后期间增加了环接触。它们的分数均低于原策略，目标大型机入屏无敌期没有触发双倍 HIT。固定方向补回射击会改变移动速度和位置，无法由此确认策略意图。
