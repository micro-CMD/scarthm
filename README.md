# scarthm

一个 Scratch / TurboWarp 音乐节奏游戏项目，包含完整谱面、判定、结算与设置系统。

## 版本

| 文件 | 说明 |
| --- | --- |
| `scarthm.sb3` | 扩展版，使用 `scarthmWheel` / `scarthmCrypto` / `scarthmAudio` 三个自定义扩展 |
| `scarthm_concept.sb3` | 概念版，**0 扩展**，全部逻辑用原生积木实现 |

两版设置码格式不同，互不通用：

- 扩展版：`SC2!` 加密格式
- 概念版：`SC1|v1|判定偏移|谱面流速|音乐音量|音效音量|键位1|键位2|键位3|键位4`

## 谱面

游戏内置四首曲目，音符数与满分为：

| 曲目 | 音符数 | 满分 |
| --- | --- | --- |
| CF | 868 | 1,000,000 |
| YX | 1263 | 1,000,000 |
| NUL | 1050 | 1,000,000 |
| RIP | 1156 | 1,000,000 |

## 设置

设置页包含：

- 判定偏移
- 谱面流速
- 音乐音量 / 音效音量
- 四轨键位自定义
- 设置码导入 / 导出

## 历史备份

根目录下的 `*.before_*.sb3`、`*.backup.sb3` 等为开发过程中的历史版本，仅作存档，不是当前发布版本。

## 说明

`.sb3` 为 Scratch 3 项目格式，可用 [TurboWarp](https://github.com/TurboWarp/desktop) 或 [Scratch](https://scratch.mit.edu) 打开。
