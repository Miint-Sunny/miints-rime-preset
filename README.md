# miints-rime-preset

> 自用与朋友分享的 **macOS 鼠须管（Squirrel）** 输入法预设：**万象拼音（标准版，默认）** & **雾凇拼音** 双方案一键切换 + 万象 382 MB 原配语法模型 + 预清洗简体扩展词库（粤港 / 台湾 / 萌娘 / ACG）+ 仿 macOS 原生亮暗细条外观 + 现代多标签 `rime tui`。

---

## 快速安装（macOS）

### 1. 安装鼠须管（已装跳过）
```bash
brew install --cask squirrel
```
> 也可从 [rime/squirrel Releases](https://github.com/rime/squirrel/releases) 下载 `.pkg` 安装。**首次安装需注销并重新登录一次 macOS**，再到「系统设置 → 键盘 → 输入法」里手动添加「鼠须管」。

### 2. 一键安装本预设
```bash
curl -fsSL https://raw.githubusercontent.com/Miint-Sunny/miints-rime-preset/main/install.sh | bash
```
> 或克隆后执行：`git clone https://github.com/Miint-Sunny/miints-rime-preset.git && cd miints-rime-preset && ./install.sh`
>
> 安装脚本会自动备份你原有的 `~/Library/Rime`（保留原 `*.userdb` 词频和 `custom_phrase.txt`），拉取上游 **万象拼音标准版（`v18.4.1`）**、`rime-ice` 与 382 MB 万象语法模型，并配置好 `rime` 命令与 `rime tui`。默认启用**万象拼音**，可随时一键切回雾凇拼音。首次部署编译约需 30–60 秒。

### 3. 开启 Caps Lock 切换中/英（强烈推荐）
本预设将中英切换交给系统 `ABC`（彻底避免 Rime 与系统抢键）：
- 在「系统设置 → 键盘 → 输入法 → 编辑」中打开 **「使用大写锁定键切换 ABC」**；
- 或直接在终端执行（加 `--caps-abc` 运行 `./install.sh` 也可自动设置）：
```bash
defaults write -g TISRomanSwitchState -int 1
```
此后短按 `Caps Lock` 切中/英，长按大写锁定。

---

## 日常用法

### 交互式设置面板（推荐）
新开终端窗口后直接运行：
```bash
rime tui
```
支持**鼠标点击、滚轮和键盘**，共 5 个标签页（按 `1`–`5` 或点击切换）：
1. **常规与简繁**：**主方案与主词库切换（万象拼音 ↔ 雾凇拼音）**、每页候选数（4–9，万象自动上限 6）、候选条高度（`-12` 到 `4`）、繁体标准（台湾+词汇 / 台湾字形 / 香港 / 通用）、启动默认简繁
2. **纠错与语境**：跨词上下文衔接、长词保护、5 组模糊音（`fuzz/`），以及雾凇专属的邻键/打反纠错与退让过滤
3. **词库与权重**：`yue_hk` / `tw` / `moegirl` / `acg` 独立开关与权重步进
4. **应用行内**：带实时搜索框的本机应用多选列表，勾选即关闭行内预编辑以防浏览器/Electron 退格多删字
5. **部署与同步**：一键保存部署、跨 Mac SSH 同步、彩色高亮实时日志

**TUI 快捷键**：
| 快捷键 | 作用 |
|---|---|
| `1`–`5` | 切换标签页 |
| `Ctrl+S` | 保存并部署 |
| `Ctrl+Z` | 撤销上一步（最多 50 步） |
| `Ctrl+R` | 放弃本次未保存修改（不退出） |
| `q` / `Ctrl+Q` | 退出（有未保存修改时弹窗确认） |
| `Ctrl+W` | 不保存直接退出 |

### 命令行快捷用法
```bash
rime schema                          # 查看当前主方案与主词库（万象 / 雾凇）
rime schema wanxiang                 # 切换到万象拼音（标准版，也可简写 wx）
rime schema rime_ice                 # 切回雾凇拼音（也可简写 ice）
rime dict                            # 查看扩展词库开关与权重
rime dict moegirl off                # 关闭某个扩展词库并部署
rime dict moegirl weight 5           # 调整词库权重 (1–1000)
rime trad twp                        # 切繁体标准: twp / tw / hk / std
rime trad default simp               # 启动默认简繁: simp / trad / last
rime page 6                          # 设置每页候选数 (4–9)
rime size -7                         # 微调候选条上下边距（越负越扁）
rime inline                          # 查看当前关闭了行内预编辑的应用
rime inline off "Google Chrome"      # 对指定应用关闭行内（防退格多删字）
rime inline on --all                 # 恢复全部应用行内预编辑
rime tuning                          # 查看纠错、上下文衔接与模糊音状态
rime sync --set <other-mac-ssh-host> # 绑定另一台 Mac 的 SSH 别名（每台独立保存）
rime sync                            # 同步配置与 TUI 到另一台 Mac 并触发部署
rime cloud --set ~/Code/my-rime-sync # 绑定个人私有 Git 同步仓库（自动配置 Rime 原生词频合并）
rime cloud / rime cloud pull         # 私有仓库双向同步与词频合并 / 拉取配置并合并词频
rime deploy / rime log               # 重新部署 / 查看最近 40 行日志
```

### 输入小技巧
- **双方案独立词频**：万象（`wanxiang.userdb`）与雾凇（`rime_ice.userdb`）词频互不覆盖，扩展词库（粤/台/萌娘/ACG）与外观/简繁共用，可随时在 `rime tui` 第 1 页或 `rime schema` 切换。
- **简繁切换**：启动默认简体；打字时随时按 **`F4`** 切到繁体（默认台湾繁体 + 台湾用语，如 `软件 → 軟體`）。
- **数字后标点 & 斜杠直出**：输完数字敲 `.` `,` `:` 直接出英文符号（如 `3.14`、`12:30`）；万象下按 `/` 直接上屏不弹命令窗（日期时间仍可用 `orq` / `osj` / `odt`）。
- **声调筛字（万象）**：输入拼音后可按 `7/8/9/0` 对应一二三四声快速筛字。
- **删掉学歪的词**：候选框选中错词后按 `Shift + Delete`（或 `Control + Delete`）即可从用户词频中移除。
- **更新本预设**：在仓库目录执行 `git pull && ./install.sh --update`（只更新配置、扩展词库与 CLI/TUI，不重复下载大文件）。

---

## 预设特性与内置词库

- **仿 macOS 原生外观**：`mac_light` / `mac_dark` 自动跟随系统浅色/深色模式，单行紧凑圆角 + 系统蓝高亮。
- **低干扰拼写容错**：开启 `contextual_suggestions`（跨词衔接）+ `core_word_length=4 / max_word_length=7`（防记错长句）；6 条打反规则使用 `/correction`（`1/100` 权重），模糊音使用 `fuzz/`（`50%` 权重、仅词组生效不污染单字，且不与邻键纠错二次叠加）。
- **4 份预清洗复合扩展词库**（并入主词库，支持造句与学习，已按 8105 字表过滤生僻字并降权）：

| 词库 | 说明 | 词条数 | 默认权重 |
|---|---|---:|---:|
| `yue_hk` | 粤语常用字（普通话拼音输入，单字自动降权）+ 粤语/港式常用词 | 377 | 50（单字 20） |
| `tw` | 台湾常用词（捷运、软体、网路等） | 129 | 50 |
| `moegirl` | 萌娘百科二次元 / 动画 / 角色词库（`outloudvi/mw2fcitx` 清洗版） | 98,108 | 5 |
| `acg` | 动漫 / 游戏 / 音乐 / 影视补充词库（`Iorest/rime-dict` 简繁清洗版） | 37,848 | 5 |

---

## 致谢与协议

本仓库自写的配置补丁、安装脚本、`rime` CLI 与 `rime tui` 采用 MIT License；万象拼音本体、雾凇本体与万象语法模型由脚本在安装时直接从上游官方地址下载，各自遵循上游协议：

- [amzxyz/rime_wanxiang](https://github.com/amzxyz/rime_wanxiang)（CC-BY-4.0）
- [iDvel/rime-ice](https://github.com/iDvel/rime-ice)（GPL-3.0）
- [amzxyz/RIME-LMDG](https://github.com/amzxyz/RIME-LMDG)（`wanxiang-lts-zh-hans.gram`）
- [outloudvi/mw2fcitx](https://github.com/outloudvi/mw2fcitx)（CC-BY-NC-SA 3.0）
- [Iorest/rime-dict](https://github.com/Iorest/rime-dict)
- [Textual](https://github.com/Textualize/textual)
