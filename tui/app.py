#!/usr/bin/env python3
"""Modern multi-tab Textual TUI for Squirrel / Rime configuration."""

from __future__ import annotations

import asyncio
import copy
import importlib.machinery
import importlib.util
import socket
import sys
from pathlib import Path

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Footer,
    Input,
    Label,
    RadioButton,
    RadioSet,
    RichLog,
    SelectionList,
    Static,
    Switch,
    TabbedContent,
    TabPane,
)
from textual.widgets.selection_list import Selection


def load_rime_core():
    rime_path = Path.home() / ".local" / "bin" / "rime"
    loader = importlib.machinery.SourceFileLoader("rime_core", str(rime_path))
    spec = importlib.util.spec_from_loader("rime_core", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


core = load_rime_core()


class QuitConfirmModal(ModalScreen[str]):
    """Modal asking what to do with unsaved changes on quit."""

    BINDINGS = [Binding("escape", "cancel", "取消")]

    def compose(self) -> ComposeResult:
        with Container(id="modal-box"):
            yield Static("有尚未保存的配置更改", id="modal-title")
            yield Static("退出前要保存并重新部署鼠须管吗？", id="modal-desc")
            with Horizontal(id="modal-actions"):
                yield Button("保存并退出", variant="primary", id="btn-save-quit")
                yield Button("放弃修改", variant="error", id="btn-discard-quit")
                yield Button("取消", id="btn-cancel-quit")

    def action_cancel(self) -> None:
        self.dismiss("cancel")

    @on(Button.Pressed, "#btn-save-quit")
    def _save(self) -> None:
        self.dismiss("save")

    @on(Button.Pressed, "#btn-discard-quit")
    def _discard(self) -> None:
        self.dismiss("discard")

    @on(Button.Pressed, "#btn-cancel-quit")
    def _cancel(self) -> None:
        self.dismiss("cancel")


class RimeTuiApp(App[None]):
    """Sleek modern multi-tab TUI for managing Rime / Squirrel."""

    TITLE = "Rime Console"

    CSS = """
    Screen {
        background: #111318;
        color: #e6edf3;
    }

    #topbar {
        height: 3;
        background: #161922;
        border-bottom: solid #262c3a;
        padding: 0 2;
        align: left middle;
    }

    #brand {
        color: #f0f6fc;
        text-style: bold;
        width: auto;
    }

    #host-pill {
        color: #8b949e;
        margin-left: 2;
        width: auto;
    }

    #dirty-pill {
        dock: right;
        width: auto;
        padding: 0 1;
        text-style: bold;
    }

    #dirty-pill.clean {
        color: #3fb950;
    }

    #dirty-pill.dirty {
        color: #d29922;
    }

    TabbedContent {
        height: 1fr;
    }

    ContentSwitcher {
        height: 1fr;
    }

    TabPane {
        padding: 1 2;
        height: 1fr;
    }

    Tabs {
        background: #141720;
        border-bottom: solid #262c3a;
    }

    Tab {
        color: #8b949e;
        padding: 0 2;
    }

    Tab.-active {
        color: #58a6ff;
        text-style: bold;
    }

    Underline > .underline--bar {
        color: #58a6ff;
        background: #262c3a;
    }

    .card {
        background: #171b24;
        border: round #2a3142;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }

    .card-title {
        color: #58a6ff;
        text-style: bold;
        margin-bottom: 1;
    }

    .hint {
        color: #8b949e;
        margin-bottom: 1;
    }

    .row {
        height: auto;
        align: left middle;
        margin-bottom: 1;
    }

    .row-last {
        height: auto;
        align: left middle;
        margin-bottom: 0;
    }

    .row-info {
        width: 1fr;
        height: auto;
        padding-right: 2;
    }

    .row-title {
        color: #e6edf3;
        text-style: bold;
        width: 100%;
    }

    .row-sub {
        color: #8b949e;
        width: 100%;
    }

    .stepper {
        width: auto;
        height: 1;
        align: right middle;
        margin-top: 0;
    }

    .step-btn {
        min-width: 3;
        width: 3;
        height: 1;
        border: none;
        padding: 0;
        margin: 0;
        background: #252b38;
        color: #c9d1d9;
    }

    .step-btn:hover {
        background: #333c4e;
        color: #ffffff;
    }

    .step-btn:focus {
        background: #388bfd;
        color: #ffffff;
        text-style: bold;
    }

    .step-val {
        width: 5;
        height: 1;
        content-align: center middle;
        color: #f0f6fc;
        text-style: bold;
    }

    .wt-label {
        width: auto;
        height: 1;
        color: #8b949e;
        margin-right: 1;
        content-align: right middle;
    }

    .two-col {
        height: auto;
    }

    .col {
        width: 1fr;
        margin-right: 1;
        height: auto;
    }

    .col-right {
        width: 1fr;
        height: auto;
    }

    RadioSet {
        background: #131720;
        border: solid #262c3a;
        padding: 0 1;
        width: 100%;
    }

    SelectionList {
        background: #131720;
        border: solid #262c3a;
        height: 1fr;
    }

    #fuzzy-list {
        height: 9;
    }

    #inline-toolbar {
        height: 3;
        margin-bottom: 1;
        align: left middle;
    }

    #app-search {
        width: 1fr;
        margin-right: 1;
        background: #131720;
        border: solid #2a3142;
    }

    .toolbar-btn {
        margin-left: 1;
    }

    #sync-actions {
        height: 3;
        margin-bottom: 1;
    }

    #sync-actions Button {
        margin-right: 1;
    }

    #log-view {
        height: 1fr;
        background: #0d1016;
        border: round #262c3a;
        padding: 0 1;
    }

    #dict-weight-bar {
        width: auto;
        height: 3;
        align: right middle;
    }

    .dict-meta {
        width: 1fr;
        height: auto;
    }

    .dict-switch {
        margin-right: 2;
    }

    QuitConfirmModal {
        align: center middle;
        background: rgba(0, 0, 0, 0.65);
    }

    #modal-box {
        width: 56;
        height: auto;
        background: #181c26;
        border: round #3a445c;
        padding: 1 2;
    }

    #modal-title {
        color: #f0f6fc;
        text-style: bold;
        margin-bottom: 1;
    }

    #modal-desc {
        color: #8b949e;
        margin-bottom: 1;
    }

    #modal-actions {
        height: 3;
        align: right middle;
    }

    #modal-actions Button {
        margin-left: 1;
    }

    Footer {
        background: #161922;
        color: #8b949e;
    }
    """

    BINDINGS = [
        Binding("ctrl+s", "save_deploy", "保存并部署", priority=True),
        Binding("ctrl+z", "undo_step", "撤销上一步", priority=True),
        Binding("ctrl+r", "discard_changes", "放弃修改", priority=True),
        Binding("ctrl+w", "force_quit", "不保存并退出", priority=True),
        Binding("ctrl+q", "quit_prompt", "退出", priority=True, show=False),
        Binding("q", "request_quit", "退出"),
        Binding("1", "switch_tab('tab-general')", "1 常规", show=False),
        Binding("2", "switch_tab('tab-tuning')", "2 纠错", show=False),
        Binding("3", "switch_tab('tab-dicts')", "3 词库", show=False),
        Binding("4", "switch_tab('tab-inline')", "4 应用", show=False),
        Binding("5", "switch_tab('tab-sync')", "5 同步", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.orig_state: dict = core.load_state()
        self.state: dict = copy.deepcopy(self.orig_state)
        heights = core.read_border_heights()
        self.orig_height: int = heights[0] if heights else -6
        self.border_height: int = self.orig_height
        self.has_last: bool = core.has_save_traditionalization()
        self.peer_host: str | None = core.detect_peer_host()
        self.cloud_repo: Path | None = core.detect_cloud_repo()
        self.all_apps: list[tuple[str, str, str]] = core.discover_all_apps()
        self.selected_no_inline: set[str] = set(self.state["no_inline"])
        self.undo_stack: list[tuple[dict, int, set[str]]] = []
        self._suppress_events: bool = False
        self._dict_counts: dict[str, int] = {k: core.count_dict_entries(k) for k in core.DICT_ORDER}

    def _push_undo(self) -> None:
        self.undo_stack.append(
            (copy.deepcopy(self.state), self.border_height, set(self.selected_no_inline))
        )
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)

    def _host_pill_text(self) -> str:
        host = socket.gethostname().split(".")[0]
        peer_str = f"对端: {self.peer_host}" if self.peer_host else "未配置对端 SSH"
        sc = self.state.get("schema", "rime_ice")
        sc_label = core.SCHEMA_SHORT_LABELS.get(sc, sc)
        return f"{host} · {sc_label} · {peer_str}"

    def _page_hint_text(self) -> str:
        if self.state.get("schema") == "wanxiang":
            return "支持 4–9 个（万象方案因 7/8/9/0 用于声调，自动上限为 6），按 - / = 翻页"
        return "支持 4–9 个，按 - / = 翻页"

    def _refresh_schema_labels(self) -> None:
        self.query_one("#host-pill", Static).update(self._host_pill_text())
        self.query_one("#sub-page-size", Static).update(self._page_hint_text())

    def _sync_widgets_from_state(self) -> None:
        self._suppress_events = True
        try:
            cur_schema = self.state.get("schema", "rime_ice")
            for key in core.SCHEMA_ORDER:
                self.query_one(f"#rb-schema-{key}", RadioButton).value = (cur_schema == key)
            self._refresh_schema_labels()

            self.query_one("#val-page", Static).update(str(self.state["page_size"]))
            self.query_one("#val-height", Static).update(str(self.border_height))

            for key in core.TRAD_STANDARD_ORDER:
                self.query_one(f"#rb-std-{key}", RadioButton).value = (
                    self.state["trad_standard"] == key
                )
            td_order = ["simp", "trad", "last"] if self.has_last else ["simp", "trad"]
            for key in td_order:
                self.query_one(f"#rb-def-{key}", RadioButton).value = (
                    self.state["trad_default"] == key
                )

            t = self.state["tuning"]
            self.query_one("#sw-contextual", Switch).value = t["contextual_suggestions"]
            self.query_one("#sw-correction", Switch).value = t["enable_correction"]
            self.query_one("#sw-extra-typo", Switch).value = t["extra_typo_rules"]
            self.query_one("#sw-demote-corr", Switch).value = t["demote_correction"]
            self.query_one("#sw-word-guard", Switch).value = t["word_length_guard"]

            fuzzy_list = self.query_one("#fuzzy-list", SelectionList)
            fuzzy_list.deselect_all()
            for fk in core.FUZZY_ORDER:
                if t["fuzzy"].get(fk, False):
                    fuzzy_list.select(fk)

            for key in core.DICT_ORDER:
                self.query_one(f"#sw-dict-{key}", Switch).value = self.state["dicts"].get(key, True)
                self.query_one(f"#val-wt-{key}", Static).update(str(self.state["dict_weights"][key]))

            q = self.query_one("#app-search", Input).value
            app_list = self.query_one("#app-list", SelectionList)
            app_list.clear_options()
            app_list.add_options(self._build_app_selections(q))
        finally:
            self._suppress_events = False
        self.refresh_dirty_pill()

    def is_dirty(self) -> bool:
        cur_inline = sorted(self.selected_no_inline)
        orig_inline = sorted(self.orig_state["no_inline"])
        s_now = copy.deepcopy(self.state)
        s_now["no_inline"] = cur_inline
        s_orig = copy.deepcopy(self.orig_state)
        s_orig["no_inline"] = orig_inline
        return s_now != s_orig or self.border_height != self.orig_height

    def refresh_dirty_pill(self) -> None:
        pill = self.query_one("#dirty-pill", Static)
        if self.is_dirty():
            pill.update("● 未保存 (Ctrl+S 保存部署)")
            pill.set_classes("dirty")
        else:
            pill.update("✓ 已保存")
            pill.set_classes("clean")

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static("◈ Rime Console", id="brand")
            yield Static(self._host_pill_text(), id="host-pill")
            yield Static("✓ 已保存", id="dirty-pill", classes="clean")

        with TabbedContent(initial="tab-general", id="tabs"):
            # Tab 1: General & Traditional
            with TabPane("1 常规与简繁", id="tab-general"):
                with VerticalScroll():
                    with Container(classes="card"):
                        yield Static("主方案与词库切换（按 Ctrl+S 保存并重新部署生效）", classes="card-title")
                        cur_schema = self.state.get("schema", "rime_ice")
                        with RadioSet(id="radio-schema"):
                            for key in core.SCHEMA_ORDER:
                                installed = (core.RIME_DIR / f"{key}.schema.yaml").exists()
                                suffix = "" if installed else " [未安装]"
                                yield RadioButton(
                                    f"{core.SCHEMA_LABELS[key]}{suffix}  —  {core.SCHEMA_DESCRIPTIONS[key]}",
                                    value=(cur_schema == key),
                                    id=f"rb-schema-{key}",
                                    disabled=(not installed),
                                )
                        yield Static(
                            "两套方案各自保留独立词频库（wanxiang.userdb / rime_ice.userdb），扩展词库与外观/简繁配置共用。",
                            classes="hint",
                        )

                    with Container(classes="card"):
                        yield Static("外观与候选条", classes="card-title")
                        with Horizontal(classes="row"):
                            with Vertical(classes="row-info"):
                                yield Static("每页候选词数量", classes="row-title")
                                yield Static(self._page_hint_text(), id="sub-page-size", classes="row-sub")
                            with Horizontal(classes="stepper"):
                                yield Button("−", id="btn-page-dec", classes="step-btn", compact=True)
                                yield Static(str(self.state["page_size"]), id="val-page", classes="step-val")
                                yield Button("+", id="btn-page-inc", classes="step-btn", compact=True)
                        with Horizontal(classes="row-last"):
                            with Vertical(classes="row-info"):
                                yield Static("候选条上下边距 (border_height)", classes="row-title")
                                yield Static("范围 -12 到 4，数字越小候选条越扁（当前字体 15pt 推荐 -6）", classes="row-sub")
                            with Horizontal(classes="stepper"):
                                yield Button("−", id="btn-height-dec", classes="step-btn", compact=True)
                                yield Static(str(self.border_height), id="val-height", classes="step-val")
                                yield Button("+", id="btn-height-inc", classes="step-btn", compact=True)

                    with Horizontal(classes="two-col"):
                        with Container(classes="card col"):
                            yield Static("繁体转换标准（按 F4 切到繁时生效）", classes="card-title")
                            with RadioSet(id="radio-trad-std"):
                                for key in core.TRAD_STANDARD_ORDER:
                                    cfg, label = core.TRAD_STANDARDS[key]
                                    yield RadioButton(
                                        f"{label}  ({key} · {cfg})",
                                        value=(self.state["trad_standard"] == key),
                                        id=f"rb-std-{key}",
                                    )
                        with Container(classes="card col-right"):
                            yield Static("启动默认简繁", classes="card-title")
                            td_order = ["simp", "trad", "last"] if self.has_last else ["simp", "trad"]
                            with RadioSet(id="radio-trad-def"):
                                for key in td_order:
                                    yield RadioButton(
                                        f"{core.TRAD_DEFAULT_LABELS[key]}  ({key})",
                                        value=(self.state["trad_default"] == key),
                                        id=f"rb-def-{key}",
                                    )
                            yield Static("打字时随时按 F4 可临时切换 简/繁。", classes="hint")

            # Tab 2: Tuning & Fuzzy
            with TabPane("2 纠错与语境", id="tab-tuning"):
                with VerticalScroll():
                    t = self.state["tuning"]
                    with Container(classes="card"):
                        yield Static("语境连贯性与拼写容错", classes="card-title")
                        with Horizontal(classes="row"):
                            with Vertical(classes="row-info"):
                                yield Static("跨词上下文衔接 (contextual_suggestions)", classes="row-title")
                                yield Static("结合前文已选词重排后续候选，显著改善分词输入时「前后不搭」", classes="row-sub")
                            yield Switch(value=t["contextual_suggestions"], id="sw-contextual")
                        with Horizontal(classes="row"):
                            with Vertical(classes="row-info"):
                                yield Static("内置邻键与编辑距离纠错 (enable_correction · 仅雾凇)", classes="row-title")
                                yield Static("容忍 QWERTY 同行左右误触与漏打/多打 1 个字母（万象自带 35+ 打反与错音词库）", classes="row-sub")
                            yield Switch(value=t["enable_correction"], id="sw-correction")
                        with Horizontal(classes="row"):
                            with Vertical(classes="row-info"):
                                yield Static("额外 6 条高频字母打反纠错 (/correction 低权 · 仅雾凇)", classes="row-title")
                                yield Static("自动纠正 dna→dan、qai→qia、rne→ren、qni→qin、qnu→qun、ain→ian", classes="row-sub")
                            yield Switch(value=t["extra_typo_rules"], id="sw-extra-typo")
                        with Horizontal(classes="row"):
                            with Vertical(classes="row-info"):
                                yield Static("纠错温和退让（生词精确匹配优先 · 仅雾凇）", classes="row-title")
                                yield Static("精确全拼/简拼优先占前 6 位，邻键与打反纠错自动退后；真拼错时仍排第 1", classes="row-sub")
                            yield Switch(value=t["demote_correction"], id="sw-demote-corr")
                        with Horizontal(classes="row-last"):
                            with Vertical(classes="row-info"):
                                yield Static("长词记忆保护 (core=4, max=7)", classes="row-title")
                                yield Static("按 4 字内词段学习，防止用户词库把选歪的长句永久记死", classes="row-sub")
                            yield Switch(value=t["word_length_guard"], id="sw-word-guard")

                    with Container(classes="card"):
                        yield Static("模糊音（低权 fuzz 模式：仅词组生效、不污染单字、不与邻键纠错叠加）", classes="card-title")
                        fuzzy_items = [
                            Selection(core.FUZZY_META[fk][0], fk, t["fuzzy"].get(fk, False))
                            for fk in core.FUZZY_ORDER
                        ]
                        yield SelectionList[str](*fuzzy_items, id="fuzzy-list")

            # Tab 3: Dicts & Weights
            with TabPane("3 词库与权重", id="tab-dicts"):
                with VerticalScroll():
                    yield Static(
                        "扩展词库已并入主词库，支持整句造句与词频学习。萌娘/ACG 建议保持低权重（1–5），避免压过日常词。",
                        classes="hint",
                    )
                    for key in core.DICT_ORDER:
                        enabled = self.state["dicts"].get(key, True)
                        weight = self.state["dict_weights"].get(key, core.DICT_DEFAULT_WEIGHTS[key])
                        cnt = self._dict_counts[key]
                        extra_note = "（单字自动降半，不抢「个/做」等高频字）" if key == "yue_hk" else ""
                        with Container(classes="card"):
                            with Horizontal(classes="row-last"):
                                with Vertical(classes="dict-meta"):
                                    yield Label(f"{core.DICT_LABELS[key]}  ({key})", classes="row-title")
                                    yield Label(f"{cnt:,} 条词目{extra_note}", classes="row-sub")
                                yield Switch(value=enabled, id=f"sw-dict-{key}", classes="dict-switch")
                                with Horizontal(id=f"wt-box-{key}", classes="stepper"):
                                    yield Static("权重", classes="wt-label")
                                    yield Button("−", id=f"btn-wt-dec-{key}", classes="step-btn", compact=True)
                                    yield Static(str(weight), id=f"val-wt-{key}", classes="step-val")
                                    yield Button("+", id=f"btn-wt-inc-{key}", classes="step-btn", compact=True)

            # Tab 4: Per-App Inline Settings
            with TabPane("4 应用行内", id="tab-inline"):
                yield Static(
                    "勾选的应用将关闭行内预编辑 (no_inline)，把拼音移到候选框上方以防止退格多删字；取消勾选恢复原生行内。",
                    classes="hint",
                )
                with Horizontal(id="inline-toolbar"):
                    yield Input(placeholder="搜索应用名或 Bundle ID...", id="app-search")
                    yield Button("全选 Electron/浏览器", id="btn-inline-all-off", classes="toolbar-btn")
                    yield Button("全部恢复行内", id="btn-inline-all-on", classes="toolbar-btn")
                yield SelectionList[str](*self._build_app_selections(""), id="app-list")

            # Tab 5: Deploy, Sync & Logs
            with TabPane("5 部署与同步", id="tab-sync"):
                sync_label = f"SSH 同步→{self.peer_host}" if self.peer_host else "SSH 同步(未配置)"
                has_cloud = self.cloud_repo is not None
                with Horizontal(id="sync-actions"):
                    yield Button("保存并部署", variant="primary", id="btn-save-deploy")
                    yield Button("放弃修改", id="btn-discard-all")
                    yield Button(
                        sync_label,
                        variant="success",
                        id="btn-sync-peer",
                        disabled=(self.peer_host is None),
                    )
                    yield Button("云端推送", id="btn-cloud-push", disabled=(not has_cloud))
                    yield Button("云端拉取", id="btn-cloud-pull", disabled=(not has_cloud))
                    yield Button("刷新日志", id="btn-refresh-log")
                yield RichLog(id="log-view", highlight=True, markup=True, wrap=True)

        yield Footer()

    def on_mount(self) -> None:
        self._load_logs_into_view()

    def _build_app_selections(self, query: str) -> list[Selection[str]]:
        q = query.strip().lower()
        known_bids = {bid for bid, _, _ in self.all_apps}
        rows: list[tuple[int, str, str, str]] = []
        for bid, name, tag in self.all_apps:
            selected = bid in self.selected_no_inline
            if q and q not in name.lower() and q not in bid.lower() and q not in tag.lower():
                continue
            rank = 0 if selected else (1 if tag else 2)
            rows.append((rank, name.lower(), bid, f"{name}  [{tag}]  ({bid})" if tag else f"{name}  ({bid})"))
        for bid in sorted(self.selected_no_inline - known_bids):
            if q and q not in bid.lower():
                continue
            rows.append((0, bid.lower(), bid, f"{bid}  [自定义]"))
        rows.sort(key=lambda r: (r[0], r[1]))
        return [Selection(label, bid, bid in self.selected_no_inline) for _, _, bid, label in rows]

    def _refresh_app_list(self, query: str) -> None:
        app_list = self.query_one("#app-list", SelectionList)
        self._suppress_events = True
        try:
            app_list.clear_options()
            app_list.add_options(self._build_app_selections(query))
        finally:
            self._suppress_events = False

    def _load_logs_into_view(self) -> None:
        log_view = self.query_one("#log-view", RichLog)
        log_view.clear()
        text, err_names = core.get_recent_logs(40)
        if err_names:
            log_view.write(f"[bold red]发现错误日志: {', '.join(err_names)}[/bold red]")
        for line in text.splitlines():
            if line.startswith("E") or "ERROR" in line:
                log_view.write(f"[red]{line}[/red]")
            elif line.startswith("W") or "WARNING" in line:
                log_view.write(f"[yellow]{line}[/yellow]")
            elif line.startswith("==="):
                log_view.write(f"[bold cyan]{line}[/bold cyan]")
            else:
                log_view.write(line)

    # --- Actions ---

    def action_switch_tab(self, tab_id: str) -> None:
        if isinstance(self.focused, Input):
            return
        tabs = self.query_one("#tabs", TabbedContent)
        self.set_focus(None)
        tabs.active = tab_id

    def action_refresh_logs(self) -> None:
        self._load_logs_into_view()
        self.notify("已刷新鼠须管日志")

    def action_save_deploy(self) -> None:
        self._do_save_and_deploy()

    def action_undo_step(self) -> None:
        if not self.undo_stack:
            self.notify("没有可撤销的步骤", severity="warning")
            return
        self.state, self.border_height, self.selected_no_inline = self.undo_stack.pop()
        self._sync_widgets_from_state()
        self.notify("已撤销上一步")

    def action_discard_changes(self) -> None:
        if not self.is_dirty():
            self.notify("当前没有未保存的修改")
            return
        self._push_undo()
        self.state = copy.deepcopy(self.orig_state)
        self.border_height = self.orig_height
        self.selected_no_inline = set(self.orig_state["no_inline"])
        self._sync_widgets_from_state()
        self.notify("已放弃所有未保存修改（按 Ctrl+Z 可撤回）")

    def action_force_quit(self) -> None:
        self.exit()

    def action_quit_prompt(self) -> None:
        if self.is_dirty():
            def on_choice(choice: str | None) -> None:
                if choice == "save":
                    self._do_save_and_deploy(exit_after=True)
                elif choice == "discard":
                    self.exit()

            self.push_screen(QuitConfirmModal(), on_choice)
        else:
            self.exit()

    def action_request_quit(self) -> None:
        if isinstance(self.focused, Input):
            return
        self.action_quit_prompt()

    # --- Widget Event Handlers ---

    @on(Button.Pressed, "#btn-page-dec")
    def _page_dec(self) -> None:
        if self.state["page_size"] > 4:
            self._push_undo()
            self.state["page_size"] -= 1
            self.query_one("#val-page", Static).update(str(self.state["page_size"]))
            self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-page-inc")
    def _page_inc(self) -> None:
        if self.state["page_size"] < 9:
            self._push_undo()
            self.state["page_size"] += 1
            self.query_one("#val-page", Static).update(str(self.state["page_size"]))
            self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-height-dec")
    def _height_dec(self) -> None:
        if self.border_height > -12:
            self._push_undo()
            self.border_height -= 1
            self.query_one("#val-height", Static).update(str(self.border_height))
            self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-height-inc")
    def _height_inc(self) -> None:
        if self.border_height < 4:
            self._push_undo()
            self.border_height += 1
            self.query_one("#val-height", Static).update(str(self.border_height))
            self.refresh_dirty_pill()

    @on(RadioSet.Changed, "#radio-schema")
    def _schema_changed(self, event: RadioSet.Changed) -> None:
        if self._suppress_events:
            return
        if event.pressed and event.pressed.id and event.pressed.id.startswith("rb-schema-"):
            val = event.pressed.id.removeprefix("rb-schema-")
            if val != self.state.get("schema"):
                self._push_undo()
                self.state["schema"] = val
                self._refresh_schema_labels()
                self.refresh_dirty_pill()

    @on(RadioSet.Changed, "#radio-trad-std")
    def _trad_std_changed(self, event: RadioSet.Changed) -> None:
        if self._suppress_events:
            return
        if event.pressed and event.pressed.id and event.pressed.id.startswith("rb-std-"):
            val = event.pressed.id.removeprefix("rb-std-")
            if val != self.state["trad_standard"]:
                self._push_undo()
                self.state["trad_standard"] = val
                self.refresh_dirty_pill()

    @on(RadioSet.Changed, "#radio-trad-def")
    def _trad_def_changed(self, event: RadioSet.Changed) -> None:
        if self._suppress_events:
            return
        if event.pressed and event.pressed.id and event.pressed.id.startswith("rb-def-"):
            val = event.pressed.id.removeprefix("rb-def-")
            if val != self.state["trad_default"]:
                self._push_undo()
                self.state["trad_default"] = val
                self.refresh_dirty_pill()

    @on(Switch.Changed)
    def _switch_changed(self, event: Switch.Changed) -> None:
        if self._suppress_events:
            return
        sid = event.switch.id or ""
        t = self.state["tuning"]
        self._push_undo()
        if sid == "sw-contextual":
            t["contextual_suggestions"] = event.value
        elif sid == "sw-correction":
            t["enable_correction"] = event.value
        elif sid == "sw-extra-typo":
            t["extra_typo_rules"] = event.value
        elif sid == "sw-demote-corr":
            t["demote_correction"] = event.value
        elif sid == "sw-word-guard":
            t["word_length_guard"] = event.value
        elif sid.startswith("sw-dict-"):
            key = sid.removeprefix("sw-dict-")
            if key in self.state["dicts"]:
                self.state["dicts"][key] = event.value
        self.refresh_dirty_pill()

    @on(SelectionList.SelectedChanged, "#fuzzy-list")
    def _fuzzy_changed(self, event: SelectionList.SelectedChanged) -> None:
        if self._suppress_events:
            return
        selected = set(event.selection_list.selected)
        new_fuzzy = {fk: (fk in selected) for fk in core.FUZZY_ORDER}
        if new_fuzzy != self.state["tuning"]["fuzzy"]:
            self._push_undo()
            self.state["tuning"]["fuzzy"] = new_fuzzy
            self.refresh_dirty_pill()

    @on(Button.Pressed)
    def _dynamic_buttons(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid.startswith("btn-wt-dec-"):
            key = bid.removeprefix("btn-wt-dec-")
            cur = self.state["dict_weights"][key]
            lower = [p for p in core.WEIGHT_PRESETS if p < cur]
            nxt = lower[-1] if lower else core.WEIGHT_PRESETS[0]
            if nxt != cur:
                self._push_undo()
                self.state["dict_weights"][key] = nxt
                self.query_one(f"#val-wt-{key}", Static).update(str(nxt))
                self.refresh_dirty_pill()
        elif bid.startswith("btn-wt-inc-"):
            key = bid.removeprefix("btn-wt-inc-")
            cur = self.state["dict_weights"][key]
            higher = [p for p in core.WEIGHT_PRESETS if p > cur]
            nxt = higher[0] if higher else core.WEIGHT_PRESETS[-1]
            if nxt != cur:
                self._push_undo()
                self.state["dict_weights"][key] = nxt
                self.query_one(f"#val-wt-{key}", Static).update(str(nxt))
                self.refresh_dirty_pill()

    @on(Input.Changed, "#app-search")
    def _search_changed(self, event: Input.Changed) -> None:
        self._refresh_app_list(event.value)

    @on(SelectionList.SelectedChanged, "#app-list")
    def _app_list_changed(self, event: SelectionList.SelectedChanged) -> None:
        if self._suppress_events:
            return
        sl = event.selection_list
        visible_bids = {sl.get_option_at_index(i).value for i in range(sl.option_count)}
        checked_visible = set(sl.selected)
        nxt = (self.selected_no_inline - visible_bids) | checked_visible
        if nxt != self.selected_no_inline:
            self._push_undo()
            self.selected_no_inline = nxt
            self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-inline-all-off")
    def _inline_all_off(self) -> None:
        self._push_undo()
        for bid, _ in core.discover_electron_and_chromium_apps():
            self.selected_no_inline.add(bid)
        q = self.query_one("#app-search", Input).value
        self._refresh_app_list(q)
        self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-inline-all-on")
    def _inline_all_on(self) -> None:
        self._push_undo()
        self.selected_no_inline.clear()
        q = self.query_one("#app-search", Input).value
        self._refresh_app_list(q)
        self.refresh_dirty_pill()

    @on(Button.Pressed, "#btn-save-deploy")
    def _btn_save_deploy(self) -> None:
        self._do_save_and_deploy()

    @on(Button.Pressed, "#btn-discard-all")
    def _btn_discard_all(self) -> None:
        self.action_discard_changes()

    @on(Button.Pressed, "#btn-redeploy-only")
    def _btn_redeploy_only(self) -> None:
        self._run_redeploy_worker()

    @on(Button.Pressed, "#btn-sync-peer")
    def _btn_sync_peer(self) -> None:
        if self.is_dirty():
            self.notify("检测到未保存修改，将先保存本机再同步...", severity="information")
        self._run_sync_worker()

    @on(Button.Pressed, "#btn-cloud-push")
    def _btn_cloud_push(self) -> None:
        self._run_cloud_worker("both")

    @on(Button.Pressed, "#btn-cloud-pull")
    def _btn_cloud_pull(self) -> None:
        self._run_cloud_worker("pull")

    @on(Button.Pressed, "#btn-refresh-log")
    def _btn_refresh_log(self) -> None:
        self.action_refresh_logs()

    # --- Workers ---

    @work(exclusive=True, thread=True)
    def _do_save_and_deploy(self, exit_after: bool = False) -> None:
        log_view = self.query_one("#log-view", RichLog)
        self.call_from_thread(log_view.write, "[bold cyan]>>> 正在保存配置并触发鼠须管部署...[/bold cyan]")

        self.state["no_inline"] = sorted(self.selected_no_inline)
        changed_weights = {
            k
            for k in core.DICT_ORDER
            if self.state["dict_weights"][k] != self.orig_state["dict_weights"][k]
        }
        inline_changed = sorted(self.state["no_inline"]) != sorted(self.orig_state["no_inline"])
        bh = self.border_height if self.border_height != self.orig_height else None

        ok, msg = core.apply_full_state(
            self.state,
            border_height=bh,
            update_weights_keys=changed_weights,
            update_inline=inline_changed,
            do_deploy=True,
        )
        if ok:
            self.orig_state = copy.deepcopy(self.state)
            self.orig_height = self.border_height
            self.call_from_thread(self.refresh_dirty_pill)
            self.call_from_thread(log_view.write, f"[bold green]✓ {msg}（词库或纠错改动约需 30–60 秒编译生效）[/bold green]")
            self.call_from_thread(self.notify, "已保存并触发部署", severity="information")
            if exit_after:
                self.call_from_thread(self.exit)
        else:
            self.call_from_thread(log_view.write, f"[bold red]✗ 部署失败: {msg}[/bold red]")
            self.call_from_thread(self.notify, f"部署失败: {msg}", severity="error")

    @work(exclusive=True, thread=True)
    def _run_redeploy_worker(self) -> None:
        log_view = self.query_one("#log-view", RichLog)
        ok, msg = core.deploy(quiet=True)
        if ok:
            self.call_from_thread(log_view.write, f"[green]✓ {msg}[/green]")
            self.call_from_thread(self.notify, msg)
        else:
            self.call_from_thread(log_view.write, f"[red]✗ {msg}[/red]")
            self.call_from_thread(self.notify, msg, severity="error")

    @work(exclusive=True, thread=True)
    def _run_sync_worker(self) -> None:
        if not self.peer_host:
            return
        log_view = self.query_one("#log-view", RichLog)
        self.call_from_thread(log_view.write, f"[bold cyan]>>> 开始同步到 {self.peer_host}...[/bold cyan]")

        if self.is_dirty():
            self.state["no_inline"] = sorted(self.selected_no_inline)
            changed_weights = {
                k
                for k in core.DICT_ORDER
                if self.state["dict_weights"][k] != self.orig_state["dict_weights"][k]
            }
            inline_changed = sorted(self.state["no_inline"]) != sorted(self.orig_state["no_inline"])
            bh = self.border_height if self.border_height != self.orig_height else None
            core.apply_full_state(
                self.state,
                border_height=bh,
                update_weights_keys=changed_weights,
                update_inline=inline_changed,
                do_deploy=True,
            )
            self.orig_state = copy.deepcopy(self.state)
            self.orig_height = self.border_height
            self.call_from_thread(self.refresh_dirty_pill)

        ok, msg = core.sync_to_peer(
            self.peer_host,
            log_cb=lambda line: self.call_from_thread(log_view.write, line),
        )
        if ok:
            self.call_from_thread(self.notify, msg, severity="information")
        else:
            self.call_from_thread(log_view.write, f"[bold red]✗ {msg}[/bold red]")
            self.call_from_thread(self.notify, msg, severity="error")

    @work(exclusive=True, thread=True)
    def _run_cloud_worker(self, mode: str) -> None:
        log_view = self.query_one("#log-view", RichLog)
        label = "双向合并并推送" if mode != "pull" else "拉取并合并词频"
        self.call_from_thread(log_view.write, f"[bold cyan]>>> 私有 Git 仓库：{label}...[/bold cyan]")
        if mode != "pull" and self.is_dirty():
            self.state["no_inline"] = sorted(self.selected_no_inline)
            changed_weights = {
                k
                for k in core.DICT_ORDER
                if self.state["dict_weights"][k] != self.orig_state["dict_weights"][k]
            }
            inline_changed = sorted(self.state["no_inline"]) != sorted(self.orig_state["no_inline"])
            bh = self.border_height if self.border_height != self.orig_height else None
            core.apply_full_state(
                self.state,
                border_height=bh,
                update_weights_keys=changed_weights,
                update_inline=inline_changed,
                do_deploy=True,
            )
            self.orig_state = copy.deepcopy(self.state)
            self.orig_height = self.border_height
            self.call_from_thread(self.refresh_dirty_pill)

        ok, msg = core.cloud_sync(
            mode=mode,
            repo_dir=self.cloud_repo,
            log_cb=lambda line: self.call_from_thread(log_view.write, line),
        )
        if ok:
            if mode == "pull":
                self.orig_state = core.load_state()
                self.state = copy.deepcopy(self.orig_state)
                heights = core.read_border_heights()
                self.orig_height = heights[0] if heights else self.orig_height
                self.border_height = self.orig_height
                self.selected_no_inline = set(self.state["no_inline"])
                self.call_from_thread(self._sync_widgets_from_state)
            self.call_from_thread(self.notify, msg, severity="information")
        else:
            self.call_from_thread(log_view.write, f"[bold red]✗ {msg}[/bold red]")
            self.call_from_thread(self.notify, msg, severity="error")


async def _run_selftest() -> None:
    app = RimeTuiApp()
    async with app.run_test(size=(116, 36)) as pilot:
        assert not app.is_dirty(), "Expected clean initial state"
        # Switch through all 5 tabs
        for key, tab_id in [
            ("2", "tab-tuning"),
            ("3", "tab-dicts"),
            ("4", "tab-inline"),
            ("5", "tab-sync"),
            ("1", "tab-general"),
        ]:
            await pilot.press(key)
            await pilot.pause()
            assert app.query_one("#tabs", TabbedContent).active == tab_id

        # Test schema toggle on Tab 1
        orig_schema = app.state["schema"]
        other_schema = "rime_ice" if orig_schema == "wanxiang" else "wanxiang"
        await pilot.click(f"#rb-schema-{other_schema}")
        await pilot.pause()
        assert app.state["schema"] == other_schema
        assert app.is_dirty()

        # Test stepper on Tab 1 (verify compact 1-line height too)
        assert app.query_one("#btn-page-inc").region.height == 1
        assert app.query_one("#val-page").region.height == 1
        orig_ps = app.state["page_size"]
        await pilot.click("#btn-page-inc")
        await pilot.pause()
        assert app.state["page_size"] == (orig_ps + 1 if orig_ps < 9 else 9)
        assert app.is_dirty()

        # Test switches & fuzzy on Tab 2
        await pilot.press("2")
        await pilot.pause()
        orig_corr = app.state["tuning"]["enable_correction"]
        await pilot.click("#sw-correction")
        await pilot.pause()
        assert app.state["tuning"]["enable_correction"] is (not orig_corr)

        # Test dict weight stepper on Tab 3
        await pilot.press("3")
        await pilot.pause()
        orig_w = app.state["dict_weights"]["moegirl"]
        await pilot.click("#btn-wt-inc-moegirl")
        await pilot.pause()
        assert app.state["dict_weights"]["moegirl"] != orig_w

        # Test search filter on Tab 4
        await pilot.press("4")
        await pilot.pause()
        search = app.query_one("#app-search", Input)
        search.value = "Chrome"
        await pilot.pause()
        assert app.query_one("#app-list", SelectionList).option_count >= 1

        # Test undo (Ctrl+Z) reverts last change
        await pilot.press("ctrl+z")
        await pilot.pause()
        assert app.state["dict_weights"]["moegirl"] == orig_w

        # Test discard all (Ctrl+R) resets everything without quitting
        await pilot.press("ctrl+r")
        await pilot.pause()
        assert not app.is_dirty()
        assert app.state["page_size"] == orig_ps
        assert app.state["schema"] == orig_schema

        # Make dirty again, test quit modal (q) and cancel, then force quit (Ctrl+W)
        await pilot.press("1")
        await pilot.pause()
        await pilot.click("#btn-page-inc")
        await pilot.pause()
        assert app.is_dirty()

        app.set_focus(None)
        await pilot.press("q")
        await pilot.pause()
        assert isinstance(app.screen, QuitConfirmModal)
        await pilot.click("#btn-cancel-quit")
        await pilot.pause()
        assert not isinstance(app.screen, QuitConfirmModal)

        await pilot.press("ctrl+w")
        await pilot.pause()

    print("Textual TUI headless selftest OK (compact steppers, undo, discard, modal, ctrl+w verified)")


def main() -> None:
    if "--selftest" in sys.argv[1:]:
        asyncio.run(_run_selftest())
        return
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("错误: `rime tui` 需要在交互式终端中运行。", file=sys.stderr)
        sys.exit(1)
    RimeTuiApp().run()


if __name__ == "__main__":
    main()
