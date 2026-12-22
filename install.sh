#!/usr/bin/env bash
set -euo pipefail

# miints-rime-preset 一键安装 / 更新脚本 (macOS + Squirrel 鼠须管)
# 支持本地克隆后执行 ./install.sh，或通过 curl 管道一键运行。

REPO_URL="https://github.com/Miint-Sunny/miints-rime-preset.git"
RIME_ICE_ZIP_URL="https://codeload.github.com/iDvel/rime-ice/zip/refs/heads/main"
WANXIANG_ZIP_URL="https://github.com/amzxyz/rime_wanxiang/releases/download/v18.4.1/rime-wanxiang-base.zip"
GRAM_URL="https://github.com/amzxyz/RIME-LMDG/releases/download/LTS/wanxiang-lts-zh-hans.gram"

RIME_DIR="$HOME/Library/Rime"
BIN_DIR="$HOME/.local/bin"
TUI_DIR="$HOME/.local/share/rime-tui"
SQUIRREL_APP="/Library/Input Methods/Squirrel.app"
SQUIRREL_BIN="$SQUIRREL_APP/Contents/MacOS/Squirrel"

SKIP_GRAM=0
CAPS_ABC=0
UPDATE_ONLY=0

for arg in "$@"; do
  case "$arg" in
    --skip-gram) SKIP_GRAM=1 ;;
    --caps-abc) CAPS_ABC=1 ;;
    --update) UPDATE_ONLY=1 ;;
    -h|--help)
      cat <<'EOF'
用法: ./install.sh [选项]

选项:
  --update     仅更新本预设配置、扩展词库与 CLI/TUI（跳过已存在的上游方案与语法模型下载）
  --caps-abc   顺手开启 macOS「使用大写锁定键切换 ABC」（defaults write -g TISRomanSwitchState -int 1）
  --skip-gram  跳过下载 382MB 万象语法模型（网络不便时使用，之后可手动补下）
  -h, --help   显示本帮助
EOF
      exit 0
      ;;
    *)
      echo "未知参数: $arg（使用 --help 查看用法）" >&2
      exit 1
      ;;
  esac
done

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "错误：本预设仅适用于 macOS（鼠须管 Squirrel）。" >&2
  exit 1
fi

TMP_WORK="$(mktemp -d "${TMPDIR:-/tmp}/miints-rime-preset.XXXXXX")"
cleanup() {
  rm -rf "$TMP_WORK"
}
trap cleanup EXIT

# 定位预设源码目录（支持本地运行或 curl | bash）
SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  CANDIDATE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if [[ -d "$CANDIDATE_DIR/rime" && -f "$CANDIDATE_DIR/cli/rime" ]]; then
    SCRIPT_DIR="$CANDIDATE_DIR"
  fi
fi

if [[ -z "$SCRIPT_DIR" ]]; then
  echo "==> 正在克隆预设仓库..."
  git clone --depth 1 "$REPO_URL" "$TMP_WORK/preset"
  SCRIPT_DIR="$TMP_WORK/preset"
fi

echo "==> 1/7 检查鼠须管 (Squirrel)"
HAS_SQUIRREL=0
if [[ -x "$SQUIRREL_BIN" ]]; then
  HAS_SQUIRREL=1
  VER="$(plutil -extract CFBundleVersion raw "$SQUIRREL_APP/Contents/Info.plist" 2>/dev/null || echo unknown)"
  echo "    已安装 Squirrel ($VER)"
else
  echo "    未检测到 /Library/Input Methods/Squirrel.app"
  echo "    请先安装鼠须管：brew install --cask squirrel"
  echo "    或前往 https://github.com/rime/squirrel/releases 下载安装包。"
  echo "    （现在会继续为你准备好配置文件与 rime tui，装完鼠须管后重新部署即可）"
fi

echo "==> 2/7 备份现有 ~/Library/Rime"
mkdir -p "$RIME_DIR"
if [[ -n "$(ls -A "$RIME_DIR" 2>/dev/null)" ]]; then
  BACKUP_DIR="$HOME/Library/Rime-backup-$(date +%Y%m%d-%H%M%S)"
  cp -a "$RIME_DIR" "$BACKUP_DIR"
  echo "    已备份到: $BACKUP_DIR"
fi

echo "==> 3/7 安装 / 更新上游雾凇拼音 (iDvel/rime-ice)"
if [[ "$UPDATE_ONLY" -eq 1 && -f "$RIME_DIR/rime_ice.schema.yaml" ]]; then
  echo "    --update 模式且已存在雾凇本体，跳过下载。"
else
  curl -fL --progress-bar -o "$TMP_WORK/rime-ice.zip" "$RIME_ICE_ZIP_URL"
  ditto -xk "$TMP_WORK/rime-ice.zip" "$TMP_WORK"
  rsync -a \
    --exclude '*.custom.yaml' \
    --exclude '*.userdb' \
    --exclude 'installation.yaml' \
    --exclude 'user.yaml' \
    --exclude 'custom_phrase.txt' \
    --exclude 'build/' \
    --exclude 'sync/' \
    --exclude '.github/' \
    "$TMP_WORK/rime-ice-main/" "$RIME_DIR/"
  # 首次安装若没有 custom_phrase.txt，也复制一份默认模板
  if [[ ! -f "$RIME_DIR/custom_phrase.txt" && -f "$TMP_WORK/rime-ice-main/custom_phrase.txt" ]]; then
    cp "$TMP_WORK/rime-ice-main/custom_phrase.txt" "$RIME_DIR/custom_phrase.txt"
  fi
fi

echo "==> 4/7 安装 / 更新上游万象拼音标准版 (amzxyz/rime_wanxiang v18.4.1)"
if [[ "$UPDATE_ONLY" -eq 1 && -f "$RIME_DIR/wanxiang.schema.yaml" ]]; then
  echo "    --update 模式且已存在万象本体，跳过下载。"
else
  curl -fL --progress-bar -o "$TMP_WORK/rime-wanxiang-base.zip" "$WANXIANG_ZIP_URL"
  mkdir -p "$TMP_WORK/wanxiang"
  ditto -xk "$TMP_WORK/rime-wanxiang-base.zip" "$TMP_WORK/wanxiang"
  rsync -a \
    --exclude 'AGENTS.md' \
    --exclude 'README.md' \
    --exclude 'default.yaml' \
    --exclude 'weasel.yaml' \
    --exclude 'custom/' \
    --exclude '*.custom.yaml' \
    --exclude '*.userdb' \
    --exclude 'installation.yaml' \
    --exclude 'user.yaml' \
    --exclude 'build/' \
    --exclude 'sync/' \
    "$TMP_WORK/wanxiang/" "$RIME_DIR/"
fi

echo "==> 5/7 下载万象语法模型 (wanxiang-lts-zh-hans.gram, ~382MB)"
GRAM_PATH="$RIME_DIR/wanxiang-lts-zh-hans.gram"
if [[ "$SKIP_GRAM" -eq 1 ]]; then
  echo "    已跳过语法模型下载 (--skip-gram)。"
elif [[ -f "$GRAM_PATH" ]] && [[ "$(stat -f %z "$GRAM_PATH")" -gt 300000000 ]]; then
  echo "    已存在本地语法模型，跳过重复下载。"
else
  curl -fL --progress-bar -o "$GRAM_PATH.part" "$GRAM_URL"
  mv "$GRAM_PATH.part" "$GRAM_PATH"
fi

echo "==> 6/7 应用预设配置与复合扩展词库"
mkdir -p "$RIME_DIR/extra_dicts" "$RIME_DIR/lua"
cp "$SCRIPT_DIR/rime/default.custom.yaml" "$RIME_DIR/default.custom.yaml"
cp "$SCRIPT_DIR/rime/squirrel.custom.yaml" "$RIME_DIR/squirrel.custom.yaml"
cp "$SCRIPT_DIR/rime/rime_ice.custom.yaml" "$RIME_DIR/rime_ice.custom.yaml"
cp "$SCRIPT_DIR/rime/rime_ice_plus.dict.yaml" "$RIME_DIR/rime_ice_plus.dict.yaml"
cp "$SCRIPT_DIR/rime/wanxiang.custom.yaml" "$RIME_DIR/wanxiang.custom.yaml"
cp "$SCRIPT_DIR/rime/wanxiang_plus.dict.yaml" "$RIME_DIR/wanxiang_plus.dict.yaml"
cp "$SCRIPT_DIR/rime/extra_dicts/"*.dict.yaml "$RIME_DIR/extra_dicts/"
if [[ -d "$SCRIPT_DIR/rime/lua" ]]; then
  cp "$SCRIPT_DIR/rime/lua/"*.lua "$RIME_DIR/lua/"
fi

if [[ ! -f "$RIME_DIR/rime-cli.json" ]]; then
  cp "$SCRIPT_DIR/rime/rime-cli.json" "$RIME_DIR/rime-cli.json"
else
  echo "    保留现有 rime-cli.json（可在 rime tui 中自由微调）"
fi

echo "==> 7/7 安装 rime CLI 与现代多标签 TUI"
mkdir -p "$BIN_DIR" "$TUI_DIR"
cp "$SCRIPT_DIR/cli/rime" "$BIN_DIR/rime"
chmod +x "$BIN_DIR/rime"
cp "$SCRIPT_DIR/tui/app.py" "$TUI_DIR/app.py"
chmod +x "$TUI_DIR/app.py"

if command -v uv >/dev/null 2>&1; then
  echo "    使用 uv 创建 Textual 虚拟环境..."
  uv venv --quiet "$TUI_DIR/.venv"
  uv pip install --quiet --python "$TUI_DIR/.venv/bin/python" textual
elif command -v python3 >/dev/null 2>&1; then
  echo "    使用 python3 创建 Textual 虚拟环境..."
  python3 -m venv "$TUI_DIR/.venv"
  "$TUI_DIR/.venv/bin/pip" install --quiet --upgrade pip textual
else
  echo "    警告：未找到 uv 或 python3，TUI 虚拟环境暂未安装。"
fi

# 确保 ~/.local/bin 在 ~/.zshrc 的 PATH 里
ZSHRC="$HOME/.zshrc"
if [[ ! -f "$ZSHRC" ]] || ! grep -q '\.local/bin' "$ZSHRC"; then
  printf '\n# rime cli\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "$ZSHRC"
  echo "    已将 ~/.local/bin 写入 ~/.zshrc"
fi

if [[ "$CAPS_ABC" -eq 1 ]]; then
  defaults write -g TISRomanSwitchState -int 1
  echo "    已开启「使用大写锁定键切换 ABC」（可能需要注销重新登录后生效）"
fi

if [[ "$HAS_SQUIRREL" -eq 1 ]]; then
  echo "==> 触发鼠须管重新部署（首次编译词库约需 30–60 秒）..."
  "$SQUIRREL_BIN" --reload || true
fi

cat <<'EOF'

==========================================================
安装完成！接下来建议做两步：

1. 让 rime 命令立即生效（或新开一个终端窗口）：
     export PATH="$HOME/.local/bin:$PATH"
     rime tui

2. 建议开启 macOS「使用大写锁定键切换 ABC」，体验与原生一致：
   「系统设置 → 键盘 → 输入法 → 编辑 → 使用大写锁定键切换 ABC」
   或直接执行：
     defaults write -g TISRomanSwitchState -int 1

如果是首次安装鼠须管，请注销并重新登录 macOS，然后在
「系统设置 → 键盘 → 输入法」中手动添加「鼠须管」。
==========================================================
EOF
