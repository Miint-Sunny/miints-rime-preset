# miints-rime-preset

> **说明**：这是我的**自用 macOS 鼠须管（Squirrel）输入法预设**，顺手打包分享给朋友使用。目标是把开源的 Rime + 雾凇拼音调成**贴近 macOS 原生外观与手感、同时具备高准确度长句、适度拼写容错和现代终端设置面板**的开箱即用方案。

---

## 这套预设包含什么？

### 1. 外观与系统手感对齐 macOS
- **仿 macOS 原生亮 / 暗色自动切换**：紧凑单行横排候选条（`mac_light` / `mac_dark`），系统蓝高亮，圆角无冗余外框，高度 `-7`（可在 TUI 里微调）。
- **中英切换交给系统 ABC**：关闭 Rime 内部 Shift / Caps Lock 抢键，配合 macOS「使用大写锁定键切换 ABC」，短按 `Caps Lock` 切中/英、长按大写锁定，不再出现状态打架。
- **数字后小数点直出**：配置 `punctuator/digit_separator_action: commit`，输完数字敲 `.` `,` `:` 直接上屏（例如 `3.14`、`12:30`），不再挂起等空格；想要中文标点连按两下即可。
- **按应用防退格多删字**：可在 `rime tui` 里对指定浏览器或 Electron 应用一键勾选关闭行内预编辑（`no_inline`）。

### 2. 长句连贯度与低干扰拼写容错
- **万象语法模型**（`wanxiang-lts-zh-hans.gram`，由安装脚本自动从上游拉取）：大幅提升整句准确率。
- **上下文衔接 + 长词记忆保护**：开启 `contextual_suggestions: true` 与 `core_word_length: 4` / `max_word_length: 7`，解决分词输入时「前后不搭」且不把选歪的长句记死。
- **带惩罚权重的温和纠错**（绝不乱抢前排候选）：
  - `librime` 内置邻键 + 编辑距离纠错（`enable_correction: true`）；
  - 6 条高频字母打反规则使用 `/correction`（`1/100` 权重惩罚，不与邻键纠错二次叠加）；
  - 前后鼻音等模糊音使用 `fuzz/`（`50%` 权重惩罚，**仅词组生效、不污染单字**、不与邻键纠错叠加）。

### 3. 预清洗复合简体扩展词库（并入主词库，支持造句与学习）
本仓库直接内置了 4 份已去重、繁转简、按 8105 常用字表过滤生僻字并调低权重的扩展词库（全部可在 `rime tui` 里独立开关与调权重）：

| 词库 | 说明 | 词条数 | 默认权重 |
|---|---|---:|---:|
| `yue_hk` | 粤语常用字（普通话拼音输入，单字自动降权不抢「个/做」）+ 粤语/港式常用词 | 377 | 50（单字 20） |
| `tw` | 台湾常用词（捷运、软体、网路等） | 129 | 50 |
| `moegirl` | 萌娘百科二次元 / 动画 / 角色词库（`outloudvi/mw2fcitx` 清洗版） | 98,108 | 5 |
| `acg` | 动漫 / 游戏 / 音乐 / 影视补充词库（`Iorest/rime-dict` 简繁清洗版） | 37,848 | 5 |

- **简繁自由组合**：启动默认简体；打字时按 **`F4`** 随时切换简/繁；切繁体时默认**台湾繁体 + 台湾用语**（`s2twp.json`），也可以在 TUI 里改成香港繁体、台湾字形或通用繁体。

### 4. 现代多标签交互面板 `rime tui` + CLI
基于 `Textual` 构建的全屏终端设置面板，支持**鼠标点击、滚轮和快捷键**，替代难用的原生选单：
- **1 常规与简繁**：候选数（4–9）、候选条高度、繁体标准、启动默认简繁
- **2 纠错与语境**：上下文衔接、邻键纠错、6 条打反纠错、长词保护、5 组模糊音复选框
- **3 词库与权重**：4 个扩展词库独立开关与权重步进
- **4 应用行内**：带实时搜索框的本机应用多选列表，一键全选 Electron/浏览器防退格误删
- **5 部署与同步**：一键保存部署、跨 Mac SSH 同步、彩色高亮实时日志

**TUI 快捷键**：`1`–`5` 切页 · `Ctrl+S` 保存并部署 · `Ctrl+Z` 撤销上一步 · `Ctrl+R` 放弃修改 · `q`/`Ctrl+Q` 退出（未保存弹窗确认） · `Ctrl+W` 不保存直接退出。

---

## 一键安装（macOS）

### 前置条件
先安装 **鼠须管（Squirrel >= 1.1.2）**：
```bash
brew install --cask squirrel
```
> 也可以直接从 [rime/squirrel Releases](https://github.com/rime/squirrel/releases) 下载 `.pkg` 安装。**首次安装鼠须管后需要注销并重新登录一次 macOS**，再到「系统设置 → 键盘 → 输入法」里手动添加「鼠须管」。

### 执行安装脚本
```bash
curl -fsSL https://raw.githubusercontent.com/Miint-Sunny/miints-rime-preset/main/install.sh | bash
```
或克隆到本地后运行：
```bash
git clone https://github.com/Miint-Sunny/miints-rime-preset.git
cd miints-rime-preset
./install.sh
```

> - 脚本会自动把你原有的 `~/Library/Rime` 备份到 `~/Library/Rime-backup-<时间戳>`，并保留原有的用户词频（`*.userdb`）与自定义短语（`custom_phrase.txt`）。
> - 脚本会自动从上游拉取最新的雾凇拼音本体（`iDvel/rime-ice`）和 382 MB 万象语法模型（`amzxyz/RIME-LMDG`），首次部署编译约需 30–60 秒。
> - 如果想顺手用命令开启「Caps Lock 切换 ABC」，可加上 `--caps-abc`：`./install.sh --caps-abc`。

---

## 常用 CLI 命令

```bash
rime tui                             # 打开现代多标签设置面板
rime dict                            # 查看扩展词库开关与权重
rime dict moegirl weight 5           # 单独调整某个词库权重
rime trad twp                        # 切繁体标准 (twp / tw / hk / std)
rime page 6                          # 设置每页候选词数量 (4-9)
rime size -7                         # 微调候选条上下边距（越负越扁）
rime inline off "Google Chrome"      # 对指定应用关闭行内预编辑
rime inline on --all                 # 恢复全部应用行内预编辑
rime tuning                          # 查看纠错与模糊音状态
rime sync --set <other-mac-ssh-host> # 绑定另一台 Mac 的 SSH 别名（每台独立保存）
rime sync                            # 同步配置与 TUI 到另一台 Mac 并触发部署
rime log                             # 查看鼠须管最近日志
```

**小技巧**：打字时不小心选错并被记住的词，选中该候选后按 `Shift + Delete`（或 `Control + Delete`）即可从用户学习记录里删掉。

---

## 致谢与上游协议

本仓库仅包含自写的配置补丁、安装脚本、`rime` CLI 与 `rime tui`（MIT License），以及两份清洗过滤后的扩展词表；雾凇本体与语法模型均在安装时直接从上游官方地址下载：

- 输入方案与基础词库：[iDvel/rime-ice](https://github.com/iDvel/rime-ice)（GPL-3.0）
- 语法模型：[amzxyz/RIME-LMDG](https://github.com/amzxyz/RIME-LMDG)（`wanxiang-lts-zh-hans.gram`）
- 萌娘百科词库来源：[outloudvi/mw2fcitx](https://github.com/outloudvi/mw2fcitx)（CC-BY-NC-SA 3.0）
- 动漫/游戏/音乐/影视扩展词库来源：[Iorest/rime-dict](https://github.com/Iorest/rime-dict)
- TUI 框架：[Textual](https://github.com/Textualize/textual)
