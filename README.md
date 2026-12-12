# scarthm

一个 Scratch / TurboWarp 音乐节奏游戏项目，包含完整谱面、判定、结算与设置系统。

**在线试玩 / 预览：** https://micro-CMD.github.io/scarthm/

## 版本

| 文件 | 说明 |
| --- | --- |
| `scarthm.sb3` | 扩展版，使用 `scarthmWheel` / `scarthmCrypto` / `scarthmAudio` 三个自定义扩展 |
| `scarthm_concept.sb3` | 概念版，**0 扩展**，全部逻辑用原生积木实现 |

两版设置码格式不同，互不通用：

- 扩展版：`SC2!` 加密格式，导出后自动复制到剪贴板
- 概念版：`SC1|v1|判定偏移|谱面流速|音乐音量|音效音量|键位1|键位2|键位3|键位4`，导出后显示在顶部的“设置码”监视器中（原生积木无法访问剪贴板）

概念版由 `tools/build_concept.py` 从扩展版自动生成，二者的玩法脚本保持同步。

## 谱面

游戏内置四首曲目，音符数与满分为：

| ID | 曲名 / 作者 | 难度 | 音符数 | 满分 |
| --- | --- | --- | --- | --- |
| CF | Calamity Fortune / LeaF | Normal 10 | 868 | 1,000,000 |
| YX | イガク / 原口沙輔, 重音テト | Hard 15 | 1263 | 1,000,000 |
| NUL | NULCTRL / Silentroom | Hard 14 | 1050 | 1,000,000 |
| RIP | R.I.P. / eicateve | Insane 22 | 1156 | 1,000,000 |

谱面以逗号分隔的网格字符串保存在 `<song>_chart-text` 变量中，详见
[`docs/chart-format.md`](docs/chart-format.md)。

## 玩法与结算

- Perfect / Good / Bad / Miss 四档判定，连击与最大连击
- AP / FC 指示器
- 结算页：准确率、S/A/B/C/D 评级、四档判定分布、最大连击
- 会话最佳成绩（`best_scores`）与 NEW 记录标记，选曲界面每张曲目卡直接显示 `BEST` 分数
- 判定偏移、谱面流速、音乐 / 音效音量
- 四轨自定义键位
- 判定偏移校准向导
- 设置码导入 / 导出

> Scratch 原生没有持久化存储，最佳成绩仅在本次运行中有效。

## 设置

设置页包含：

- 判定偏移
- 谱面流速
- 音乐音量 / 音效音量
- 四轨键位自定义
- 设置码导入 / 导出

## 开发与发布

```bash
# 从扩展版重新生成 0 扩展概念版
python tools/build_concept.py

# 回归检查：四曲音符数、结算布局、设置码、扩展策略
python tools/verify_project.py
```

`.github/workflows/build.yml` 会在每次推送时重建概念版并运行回归检查；推送
`v*` 标签时会自动创建 Release 并附上两个 `.sb3`。网页预览位于 `docs/`，
由 GitHub Pages 发布。

## 历史备份

根目录 `history/` 下的 `*.sb3` 为开发过程中的历史版本，仅作存档，不是当前发布版本。

## 说明

`.sb3` 为 Scratch 3 项目格式，可用 [TurboWarp](https://github.com/TurboWarp/desktop)
或 [Scratch](https://scratch.mit.edu) 打开。英文说明见
[`README.en.md`](README.en.md)。
