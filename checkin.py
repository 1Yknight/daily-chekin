# -*- coding: utf-8 -*-
"""
每日存活打卡 - Daily Survival Check-in App
一个用于每日打卡的桌面应用，支持连续打卡统计和历史记录查看。
使用 JSON 文件在本地持久化存储打卡数据。
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime, date, timedelta
import calendar
import sys
import math


# ══════════════════════════════════════════════════════════════════════════════
# 辅助函数：在 Canvas 上绘制圆角矩形
# ══════════════════════════════════════════════════════════════════════════════

def draw_rounded_rect(canvas, x1, y1, x2, y2, radius, fill, outline='', tags=None):
    """在指定的 Canvas 上绘制一个圆角矩形，返回使用的 tag。"""
    r = min(radius, (x2 - x1) // 2, (y2 - y1) // 2)
    if r <= 0:
        rect_id = canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, tags=tags)
        return tags if tags else rect_id

    # 中间矩形（四条边之间的填充区域）
    canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline='', tags=tags)
    canvas.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline='', tags=tags)

    # 四个圆角（用扇形弧填充）
    d = 2 * r
    for ox, oy, start in [
        (x1, y1, 90),           # 左上
        (x2 - d, y1, 0),        # 右上
        (x1, y2 - d, 180),      # 左下
        (x2 - d, y2 - d, 270),  # 右下
    ]:
        canvas.create_arc(ox, oy, ox + d, oy + d,
                          start=start, extent=90,
                          fill=fill, outline='', style='pieslice', tags=tags)

    # 如果指定了边框，绘制边框线
    if outline:
        canvas.create_line(x1 + r, y1, x2 - r, y1, fill=outline, tags=tags)
        canvas.create_line(x1 + r, y2, x2 - r, y2, fill=outline, tags=tags)
        canvas.create_line(x1, y1 + r, x1, y2 - r, fill=outline, tags=tags)
        canvas.create_line(x2, y1 + r, x2, y2 - r, fill=outline, tags=tags)
        for ox, oy, start in [
            (x1, y1, 90), (x2 - d, y1, 0),
            (x1, y2 - d, 180), (x2 - d, y2 - d, 270),
        ]:
            canvas.create_arc(ox, oy, ox + d, oy + d,
                              start=start, extent=90,
                              style='arc', outline=outline, tags=tags)
    return tags


class DailyCheckInApp:
    """每日打卡应用主类"""

    # ── 配色方案 ───────────────────────────────────────────────
    COLORS = {
        'bg': '#f5f0ee',              # 主背景色（暖米色）
        'header_bg': '#d4959a',       # 顶部栏背景色（玫瑰粉）
        'card_bg': '#ffffff',         # 卡片背景色（白色）
        'text_primary': '#4a3a3a',    # 主文字颜色（暖深褐）
        'text_secondary': '#9e8088',  # 次要文字颜色（玫瑰灰）
        'accent': '#d4959a',          # 强调色/按钮色（柔粉）
        'accent_hover': '#b87a80',    # 按钮悬停色
        'success': '#d4959a',         # 已打卡颜色（玫瑰粉）
        'danger': '#c9656e',          # 未打卡/警告色（暗粉红）
        'warning': '#e8a87c',         # 警告颜色（暖杏橙）
        'border': '#e8d8d8',          # 边框颜色（粉米色）
        'shadow': '#e5dbd6',          # 阴影色
        'mood_good': '#b8d8b8',       # 心情-良好（柔和绿）
        'mood_normal': '#f0d878',     # 心情-一般（柔和黄）
        'mood_tired': '#c8c0d8',      # 心情-疲惫（柔和紫）
        'mood_good_text': '#5a8a5a',
        'mood_normal_text': '#8a7a30',
        'mood_tired_text': '#6a6080',
        'chart_line': '#d4959a',      # 图表折线颜色
        'chart_point': '#c9656e',     # 图表数据点颜色
        'chart_grid': '#e8d8d8',      # 图表网格颜色
        'chart_fill': '#fbe8ec',      # 图表填充色
    }

    # ── 星期/月份中文名称 ─────────────────────────────────────
    WEEKDAY_NAMES = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    MONTH_NAMES = ["", "一月", "二月", "三月", "四月", "五月", "六月",
                   "七月", "八月", "九月", "十月", "十一月", "十二月"]

    # ── 心情选项 ──────────────────────────────────────────────
    MOODS = [
        {"key": "良好", "label": "良好", "bg": "#c8e6c8", "fg": "#4a7a4a", "sel_bg": "#8cc88c"},
        {"key": "一般", "label": "一般", "bg": "#f5e8b8", "fg": "#7a7030", "sel_bg": "#e8d060"},
        {"key": "疲惫", "label": "疲惫", "bg": "#d8d0e8", "fg": "#5a5080", "sel_bg": "#b0a0d0"},
    ]

    def __init__(self):
        """初始化应用：创建窗口、加载数据、构建界面"""
        self.root = tk.Tk()
        self.root.title("每日存活打卡")
        self.root.geometry("460x860")
        self.root.configure(bg=self.COLORS['bg'])
        self.root.resizable(False, False)

        # 初始化数据
        self.data_dir = self._get_data_dir()
        os.makedirs(self.data_dir, exist_ok=True)
        self.data_file = os.path.join(self.data_dir, 'checkin_data.json')
        self.load_data()

        # 当前选中的心情
        self.selected_mood = None

        # 构建 UI
        self._setup_ui()
        self.refresh()
        self._center_window()

        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    # ══════════════════════════════════════════════════════════════════════════
    # 数据持久化
    # ══════════════════════════════════════════════════════════════════════════

    def _get_data_dir(self):
        if sys.platform == 'win32':
            base = os.environ.get('APPDATA', os.path.expanduser('~'))
        else:
            base = os.path.join(os.path.expanduser('~'), '.local', 'share')
        return os.path.join(base, 'DailyCheckIn')

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.root.geometry("{}x{}+{}+{}".format(w, h, x, y))

    def load_data(self):
        """从 JSON 文件加载打卡数据。兼容旧版本无 notes/mood 字段的数据。"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.data = {"records": []}
        else:
            self.data = {"records": []}
        # 确保 records 是列表
        if "records" not in self.data:
            self.data["records"] = []

    def save_data(self):
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    # ══════════════════════════════════════════════════════════════════════════
    # UI 构建
    # ══════════════════════════════════════════════════════════════════════════

    def _setup_ui(self):
        """构建完整的 UI 界面。"""
        self._setup_header()
        self._setup_scrollable_content()

    def _setup_header(self):
        """顶部标题栏（圆角底边视觉效果）"""
        header = tk.Frame(self.root, bg=self.COLORS['header_bg'], height=56)
        header.pack(fill='x')
        header.pack_propagate(False)

        tk.Label(
            header, text="☀  每日存活打卡",
            font=("微软雅黑", 16, "bold"),
            bg=self.COLORS['header_bg'], fg='white'
        ).place(relx=0.5, rely=0.5, anchor='center')

    def _setup_scrollable_content(self):
        """创建可滚动的内容区域。"""
        # 外层容器
        outer = tk.Frame(self.root, bg=self.COLORS['bg'])
        outer.pack(fill='both', expand=True)

        # Canvas + Scrollbar 实现滚动
        self.content_canvas = tk.Canvas(outer, bg=self.COLORS['bg'],
                                        highlightthickness=0, width=460)
        scrollbar = ttk.Scrollbar(outer, orient='vertical',
                                  command=self.content_canvas.yview)
        self.content_frame = tk.Frame(self.content_canvas, bg=self.COLORS['bg'])

        self.content_frame.bind("<Configure>", lambda e: self.content_canvas.configure(
            scrollregion=self.content_canvas.bbox("all")))
        self.content_canvas.create_window((230, 0), window=self.content_frame,
                                          anchor='n', width=460)
        self.content_canvas.configure(yscrollcommand=scrollbar.set)

        self.content_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # 鼠标滚轮支持
        def _on_mousewheel(event):
            self.content_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.content_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # ── 在 content_frame 中构建所有内容 ──
        self._build_date_display()
        self._build_status_card()
        self._build_mood_tags()
        self._build_notes_box()
        self._build_checkin_button()
        self._build_stats_row()
        self._build_calendar()
        self._build_chart()
        self._build_report_button()
        self._build_history()

    def _build_date_display(self):
        """日期和周几显示"""
        self.date_label = tk.Label(
            self.content_frame,
            text="",
            font=("微软雅黑", 11),
            bg=self.COLORS['bg'],
            fg=self.COLORS['text_secondary'],
            anchor='center', justify='center'
        )
        self.date_label.pack(pady=(14, 0))

    def _build_status_card(self):
        """打卡状态卡片（圆角 Canvas 背景）"""
        card_w, card_h = 400, 140
        padding = 28  # 左右留白

        self.status_card = tk.Canvas(
            self.content_frame,
            width=card_w, height=card_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.status_card.pack(pady=(10, 0))

        # 绘制圆角背景
        draw_rounded_rect(self.status_card, padding, 0, card_w - padding, card_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 状态圆形图标（Canvas 内嵌）
        self.status_circle = tk.Canvas(
            self.status_card, width=70, height=70,
            bg='white', highlightthickness=0
        )
        self.status_card.create_window(card_w // 2, 42, window=self.status_circle)

        # 状态文字标签
        self.status_label = tk.Label(
            self.status_card, text="",
            font=("微软雅黑", 13, "bold"),
            bg='white', anchor='center'
        )
        self.status_card.create_window(card_w // 2, 85, window=self.status_label)

        # 打卡时间标签
        self.time_label = tk.Label(
            self.status_card, text="",
            font=("微软雅黑", 9),
            bg='white', fg=self.COLORS['text_secondary'], anchor='center'
        )
        self.status_card.create_window(card_w // 2, 112, window=self.time_label)

    def _build_mood_tags(self):
        """心情/状态快速选择标签（圆角药丸形状）"""
        tag_w, tag_h = 400, 52
        padding = 28

        self.mood_canvas = tk.Canvas(
            self.content_frame,
            width=tag_w, height=tag_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.mood_canvas.pack(pady=(6, 0))

        # 圆角白色背景
        draw_rounded_rect(self.mood_canvas, padding, 0, tag_w - padding, tag_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 标题
        self.mood_canvas.create_text(60, tag_h // 2, text="今日心情",
                                     font=("微软雅黑", 10), fill=self.COLORS['text_secondary'],
                                     anchor='center')

        # 三个心情标签按钮（Canvas 圆角矩形 + 文字）
        self.mood_btns = {}
        btn_w, btn_h = 72, 30
        start_x = 120
        gap = 18

        for i, mood in enumerate(self.MOODS):
            bx = start_x + i * (btn_w + gap)
            by = (tag_h - btn_h) // 2
            key = mood["key"]

            # 圆角背景 shapes 用 bg_tag（用于换色）
            bg_tag = "mood_{}_bg".format(key)
            draw_rounded_rect(
                self.mood_canvas, bx, by, bx + btn_w, by + btn_h,
                radius=15, fill=mood["bg"], outline='', tags=bg_tag
            )
            # 文字+背景统一用 hit_tag（用于点击绑定），文字也加 bg_tag 不影响
            hit_tag = "mood_{}".format(key)
            self.mood_canvas.create_text(
                bx + btn_w // 2, by + btn_h // 2,
                text=mood["label"],
                font=("微软雅黑", 10),
                fill=mood["fg"], anchor='center', tags=hit_tag
            )
            # 把背景 shapes 也加入 hit_tag
            self.mood_canvas.addtag(hit_tag, 'withtag', bg_tag)

            self.mood_btns[key] = {
                'x1': bx, 'y1': by, 'x2': bx + btn_w, 'y2': by + btn_h,
                'bg_tag': bg_tag, 'mood': mood,
            }
            # 点击绑定
            self.mood_canvas.tag_bind(hit_tag, "<Button-1>",
                                      lambda e, k=key: self._on_mood_click(k))

    def _build_notes_box(self):
        """今日事项文本框"""
        box_w, box_h = 400, 80
        padding = 28

        self.notes_canvas = tk.Canvas(
            self.content_frame,
            width=box_w, height=box_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.notes_canvas.pack(pady=(6, 0))

        draw_rounded_rect(self.notes_canvas, padding, 0, box_w - padding, box_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 标题标签
        self.notes_canvas.create_text(58, 16, text="今日事项",
                                      font=("微软雅黑", 10),
                                      fill=self.COLORS['text_secondary'],
                                      anchor='w')

        # 文字输入框（多行）
        self.notes_text = tk.Text(
            self.notes_canvas,
            font=("微软雅黑", 10),
            bg='white', fg=self.COLORS['text_primary'],
            relief='flat', bd=0,
            height=3, width=38,
            wrap='word',
            padx=4, pady=2
        )
        self.notes_canvas.create_window(box_w // 2, 42, window=self.notes_text,
                                        width=340, height=44)

    def _build_checkin_button(self):
        """打卡按钮（使用 Canvas 绘制圆角按钮）"""
        btn_w, btn_h = 400, 50
        padding = 28

        self.btn_canvas = tk.Canvas(
            self.content_frame,
            width=btn_w, height=btn_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.btn_canvas.pack(pady=(10, 0))

        self.btn_bx1, self.btn_by1 = padding + 80, 5
        self.btn_bx2, self.btn_by2 = btn_w - padding - 80, btn_h - 5
        self.btn_tag = "btn_click"
        self._draw_checkin_btn(self.COLORS['accent'], "打卡", enabled=True)

    def _draw_checkin_btn(self, fill, text, enabled):
        """绘制/重绘打卡按钮。"""
        self.btn_canvas.delete(self.btn_tag)
        draw_rounded_rect(
            self.btn_canvas, self.btn_bx1, self.btn_by1,
            self.btn_bx2, self.btn_by2,
            radius=20, fill=fill, outline='', tags=self.btn_tag
        )
        self.btn_canvas.create_text(
            (self.btn_bx1 + self.btn_bx2) // 2,
            (self.btn_by1 + self.btn_by2) // 2,
            text=text, font=("微软雅黑", 14, "bold"),
            fill='white', anchor='center', tags=self.btn_tag
        )
        if enabled:
            self.btn_canvas.tag_bind(self.btn_tag, "<Button-1>",
                                     lambda e: self._do_checkin())

    def _build_stats_row(self):
        """统计行（三列并排：连续/总/本月）—— 圆角卡片"""
        row_w, row_h = 400, 72
        padding = 28

        self.stats_canvas = tk.Canvas(
            self.content_frame,
            width=row_w, height=row_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.stats_canvas.pack(pady=(10, 0))

        draw_rounded_rect(self.stats_canvas, padding, 0, row_w - padding, row_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 三等分
        card_w = 110
        card_h = 54
        gap = (row_w - 2 * padding - 3 * card_w) // 2  # 左右留白平分
        y0 = 10

        stats_defs = [
            ("连续打卡", "天", self.COLORS['danger']),
            ("总打卡数", "天", self.COLORS['accent']),
            ("本月打卡", "天", self.COLORS['success']),
        ]

        self.streak_value = None
        self.total_value = None
        self.month_value = None
        self.stats_value_widgets = {}

        for i, (title, unit, color) in enumerate(stats_defs):
            cx = padding + gap // 2 + card_w // 2 + i * (card_w + gap)
            # 分割线（除了第一个）
            if i > 0:
                lx = padding + gap // 2 + i * (card_w + gap) - gap // 2
                self.stats_canvas.create_line(lx, y0 + 8, lx, y0 + card_h - 8,
                                              fill=self.COLORS['border'], width=1)

            # 数值
            val_id = self.stats_canvas.create_text(
                cx, y0 + 16, text="0",
                font=("微软雅黑", 18, "bold"),
                fill=color, anchor='center'
            )
            # 标题
            self.stats_canvas.create_text(
                cx, y0 + 40, text=title,
                font=("微软雅黑", 9),
                fill=self.COLORS['text_secondary'], anchor='center'
            )
            key = ["streak", "total", "month"][i]
            self.stats_value_widgets[key] = val_id

    def _build_calendar(self):
        """月度日历热力图（圆角卡片）"""
        cal_w, cal_h = 400, 260
        padding = 28

        self.cal_outer = tk.Canvas(
            self.content_frame,
            width=cal_w, height=cal_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.cal_outer.pack(pady=(10, 0))

        draw_rounded_rect(self.cal_outer, padding, 0, cal_w - padding, cal_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 日历标题
        self.cal_header = self.cal_outer.create_text(
            cal_w // 2, 18,
            text="",
            font=("微软雅黑", 11, "bold"),
            fill=self.COLORS['text_primary'], anchor='center'
        )

        # 日历网格容器（放在 Canvas 上）
        self.cal_grid = tk.Frame(self.cal_outer, bg='white')
        self.cal_outer.create_window(cal_w // 2, 145, window=self.cal_grid)

    def _build_chart(self):
        """每周打卡完成率图表（圆角卡片）"""
        chart_w, chart_h = 400, 200
        padding = 28

        self.chart_outer = tk.Canvas(
            self.content_frame,
            width=chart_w, height=chart_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.chart_outer.pack(pady=(10, 0))

        draw_rounded_rect(self.chart_outer, padding, 0, chart_w - padding, chart_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 图表标题
        self.chart_outer.create_text(
            chart_w // 2, 16,
            text="近 8 周打卡完成率",
            font=("微软雅黑", 11, "bold"),
            fill=self.COLORS['text_primary'], anchor='center'
        )

        # 图表绘制区域
        self.chart_canvas = tk.Canvas(
            self.chart_outer, width=340, height=155,
            bg='white', highlightthickness=0
        )
        self.chart_outer.create_window(chart_w // 2, 100, window=self.chart_canvas)

    def _build_report_button(self):
        """月度/年度总结报告按钮"""
        rpt_w, rpt_h = 400, 44
        padding = 28

        self.report_canvas = tk.Canvas(
            self.content_frame,
            width=rpt_w, height=rpt_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.report_canvas.pack(pady=(10, 0))

        bx1, by1 = padding + 70, 5
        bx2, by2 = rpt_w - padding - 70, rpt_h - 5
        tag = "report_btn"
        draw_rounded_rect(
            self.report_canvas, bx1, by1, bx2, by2,
            radius=12, fill='white', outline=self.COLORS['border'], tags=tag
        )
        self.report_canvas.create_text(
            (bx1 + bx2) // 2, (by1 + by2) // 2,
            text="生成月度/年度总结报告",
            font=("微软雅黑", 11),
            fill=self.COLORS['text_primary'], anchor='center', tags=tag
        )
        self.report_canvas.tag_bind(tag, "<Button-1>",
                                    lambda e: self._generate_report())

    def _build_history(self):
        """最近打卡记录列表（圆角卡片）"""
        hist_w, hist_h = 400, 180
        padding = 28

        self.hist_outer = tk.Canvas(
            self.content_frame,
            width=hist_w, height=hist_h,
            bg=self.COLORS['bg'], highlightthickness=0
        )
        self.hist_outer.pack(pady=(10, 20))

        draw_rounded_rect(self.hist_outer, padding, 0, hist_w - padding, hist_h,
                          radius=14, fill='white', outline=self.COLORS['border'])

        # 标题
        self.hist_outer.create_text(
            58, 16, text="最近打卡记录",
            font=("微软雅黑", 10, "bold"),
            fill=self.COLORS['text_primary'], anchor='w'
        )

        # Listbox + 滚动条
        list_frame = tk.Frame(self.hist_outer, bg='white')
        self.hist_outer.create_window(hist_w // 2, 104, window=list_frame,
                                      width=346, height=148)

        self.history_list = tk.Listbox(
            list_frame,
            font=("Consolas", 9),
            bg='white',
            fg=self.COLORS['text_secondary'],
            relief='flat', bd=0,
            height=7,
            selectbackground='#fce8ec',
            activestyle='none'
        )
        list_scrollbar = ttk.Scrollbar(
            list_frame, orient='vertical',
            command=self.history_list.yview
        )
        self.history_list.configure(yscrollcommand=list_scrollbar.set)
        self.history_list.pack(side='left', fill='both', expand=True, padx=(4, 0), pady=4)
        list_scrollbar.pack(side='right', fill='y', pady=4)

    # ══════════════════════════════════════════════════════════════════════════
    # 界面刷新
    # ══════════════════════════════════════════════════════════════════════════

    def refresh(self):
        """刷新整个界面的显示状态。"""
        today = date.today()
        today_str = today.isoformat()

        # 日期和星期
        weekday_str = self.WEEKDAY_NAMES[today.weekday()]
        self.date_label.config(text="{}  {}".format(today_str, weekday_str))

        # 检查今日是否已打卡
        today_record = None
        for r in self.data["records"]:
            if r["date"] == today_str:
                today_record = r
                break
        checked_in = today_record is not None

        # 绘制状态圆
        self._draw_status_circle(checked_in)

        if checked_in:
            self.status_label.config(text="今日已打卡", fg=self.COLORS['success'])
            self.time_label.config(
                text="打卡时间: {}".format(today_record.get('time', '')))
            # 恢复显示今日的心情
            saved_mood = today_record.get('mood', '')
            self.selected_mood = saved_mood if saved_mood else None
            self._refresh_mood_tags()
            # 恢复显示今日的事项
            self.notes_text.config(state='normal')
            self.notes_text.delete('1.0', tk.END)
            self.notes_text.insert('1.0', today_record.get('notes', ''))
            self.notes_text.config(state='disabled')
            # 禁用打卡按钮
            self._set_btn_disabled()
        else:
            self.status_label.config(text="今日未打卡", fg=self.COLORS['danger'])
            self.time_label.config(text="")
            # 清空心情选择
            self.selected_mood = None
            self._refresh_mood_tags()
            # 清空事项框
            self.notes_text.config(state='normal')
            self.notes_text.delete('1.0', tk.END)
            # 启用打卡按钮
            self._set_btn_enabled()

        # 统计数据
        streak = self._calc_streak()
        total = len(self.data["records"])
        month_count = self._calc_month_count()

        self.stats_canvas.itemconfig(self.stats_value_widgets['streak'],
                                     text=str(streak))
        self.stats_canvas.itemconfig(self.stats_value_widgets['total'],
                                     text=str(total))
        self.stats_canvas.itemconfig(self.stats_value_widgets['month'],
                                     text=str(month_count))

        # 日历和图表
        self._draw_calendar()
        self._draw_chart()
        self._update_history()

    def _draw_status_circle(self, checked_in):
        """在状态卡片中绘制圆形图标。"""
        self.status_circle.delete('all')
        cx, cy, r = 35, 35, 28

        if checked_in:
            self.status_circle.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=self.COLORS['success'], outline='')
            self.status_circle.create_text(
                cx, cy, text="✓",
                font=("Arial", 26, "bold"), fill='white', anchor='center')
        else:
            self.status_circle.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill='#c8c0c0', outline='')
            self.status_circle.create_text(
                cx, cy, text="!",
                font=("Arial", 26, "bold"), fill='white', anchor='center')

    def _refresh_mood_tags(self):
        """刷新心情标签的选中状态。"""
        for key, info in self.mood_btns.items():
            mood = info['mood']
            if key == self.selected_mood:
                fill = mood['sel_bg']
            else:
                fill = mood['bg']
            self.mood_canvas.itemconfig(info['bg_tag'], fill=fill)

    def _set_btn_disabled(self):
        """将打卡按钮设为禁用状态。"""
        self._draw_checkin_btn('#c8c0c0', "已完成打卡", enabled=False)

    def _set_btn_enabled(self):
        """将打卡按钮设为启用状态。"""
        self._draw_checkin_btn(self.COLORS['accent'], "打卡", enabled=True)

    def _on_mood_click(self, key):
        """心情标签点击处理。"""
        # 如果今天已打卡，不允许修改心情
        today_str = date.today().isoformat()
        if any(r["date"] == today_str for r in self.data["records"]):
            return
        # 切换选中
        if self.selected_mood == key:
            self.selected_mood = None  # 取消选中
        else:
            self.selected_mood = key
        self._refresh_mood_tags()

    # ══════════════════════════════════════════════════════════════════════════
    # 日历绘制
    # ══════════════════════════════════════════════════════════════════════════

    def _draw_calendar(self):
        """绘制当前月份的日历热力图。"""
        for w in self.cal_grid.winfo_children():
            w.destroy()

        today = date.today()
        year, month = today.year, today.month
        self.cal_outer.itemconfig(self.cal_header,
                                  text="{} {}".format(year, self.MONTH_NAMES[month]))

        checked_dates = set(r["date"] for r in self.data["records"])

        # 星期标题
        day_names = ["一", "二", "三", "四", "五", "六", "日"]
        for i, name in enumerate(day_names):
            fg = '#c9656e' if i >= 5 else self.COLORS['text_secondary']
            lbl = tk.Label(self.cal_grid, text=name, font=("微软雅黑", 8),
                           bg='white', fg=fg, width=3, anchor='center')
            lbl.grid(row=0, column=i, padx=1, pady=(0, 3))

        # 日期格子
        cal = calendar.monthcalendar(year, month)
        for week_idx, week in enumerate(cal):
            for day_idx, day in enumerate(week):
                if day == 0:
                    lbl = tk.Label(self.cal_grid, text="",
                                   bg='white', width=3)
                else:
                    d = date(year, month, day)
                    d_str = d.isoformat()
                    is_today = (d == today)
                    is_checked = d_str in checked_dates
                    is_future = (d > today)

                    if is_future:
                        bg = 'white'
                        fg = '#e0d8d8'
                    elif is_checked:
                        bg = '#f7d5da'
                        fg = 'white'
                    elif is_today:
                        bg = '#fff0f0'
                        fg = self.COLORS['danger']
                    else:
                        bg = '#faf8f8'
                        fg = self.COLORS['text_secondary']

                    lbl = tk.Label(
                        self.cal_grid, text=str(day),
                        font=("微软雅黑", 9, "bold" if is_today else "normal"),
                        bg=bg, fg=fg, width=3, anchor='center',
                        relief='solid' if is_today else 'flat',
                        bd=1 if is_today else 0
                    )

                    if not is_checked and not is_today and not is_future:
                        if day_idx >= 5:
                            lbl.config(fg='#c9656e')

                lbl.grid(row=week_idx + 1, column=day_idx, padx=1, pady=1)

    # ══════════════════════════════════════════════════════════════════════════
    # 统计分析
    # ══════════════════════════════════════════════════════════════════════════

    def _calc_streak(self):
        """计算连续打卡天数。"""
        if not self.data["records"]:
            return 0

        dates = sorted(set(r["date"] for r in self.data["records"]), reverse=True)
        today = date.today()
        today_str = today.isoformat()
        yesterday_str = (today - timedelta(days=1)).isoformat()

        if dates[0] != today_str:
            if dates[0] != yesterday_str:
                return 0
            check_date = today - timedelta(days=1)
        else:
            check_date = today

        streak = 0
        for d in dates:
            if d == check_date.isoformat():
                streak += 1
                check_date -= timedelta(days=1)
            else:
                break
        return streak

    def _calc_month_count(self):
        """计算本月打卡天数。"""
        month_prefix = date.today().strftime("%Y-%m")
        return sum(1 for r in self.data["records"] if r["date"].startswith(month_prefix))

    def _draw_chart(self):
        """绘制近 8 周打卡完成率折线图。"""
        self.chart_canvas.delete('all')
        w, h = 340, 155
        margin_left, margin_right = 40, 15
        margin_top, margin_bottom = 25, 30
        plot_w = w - margin_left - margin_right
        plot_h = h - margin_top - margin_bottom

        today = date.today()
        # 获取最近 8 周的周一起始日期
        weeks = []
        # 找到本周一
        current_monday = today - timedelta(days=today.weekday())
        for i in range(7, -1, -1):
            week_start = current_monday - timedelta(weeks=i)
            weeks.append(week_start)

        # 计算每周完成率
        rates = []
        labels = []
        for ws in weeks:
            we = ws + timedelta(days=6)
            checked = 0
            days_in_week = 0
            d = ws
            while d <= we:
                if d <= today:
                    days_in_week += 1
                    d_str = d.isoformat()
                    if any(r["date"] == d_str for r in self.data["records"]):
                        checked += 1
                d += timedelta(days=1)
            rate = (checked / days_in_week * 100) if days_in_week > 0 else 0
            rates.append(rate)
            labels.append("{}/{}".format(ws.month, ws.day))

        max_rate = 100
        if rates:
            max_val = max(rates)
            if max_val == 0:
                max_rate = 100
            else:
                max_rate = min(100, math.ceil(max_val / 20) * 20)
            if max_rate < 20:
                max_rate = 20

        # 绘制网格线
        for pct in [0, 25, 50, 75, 100]:
            y = margin_top + plot_h - (pct / 100.0 * plot_h)
            self.chart_canvas.create_line(
                margin_left, y, w - margin_right, y,
                fill=self.COLORS['chart_grid'], width=1, dash=(2, 3)
            )
            self.chart_canvas.create_text(
                margin_left - 6, y, text="{}%".format(pct),
                font=("微软雅黑", 7), fill=self.COLORS['text_secondary'],
                anchor='e'
            )

        # 绘制数据点与折线
        points = []
        for i, rate in enumerate(rates):
            x = margin_left + (i / max(len(rates) - 1, 1)) * plot_w
            y = margin_top + plot_h - (rate / max_rate * plot_h)
            points.append((x, y))

        if len(points) >= 2:
            # 填充区域
            fill_points = [points[0][0], margin_top + plot_h]
            for px, py in points:
                fill_points.extend([px, py])
            fill_points.extend([points[-1][0], margin_top + plot_h])
            self.chart_canvas.create_polygon(
                fill_points, fill=self.COLORS['chart_fill'], outline=''
            )

            # 折线
            coords = []
            for px, py in points:
                coords.extend([px, py])
            self.chart_canvas.create_line(
                coords, fill=self.COLORS['chart_line'], width=2.5, smooth=True
            )

        # 数据点与标签
        for i, (x, y) in enumerate(points):
            r = 4
            is_current = (i == len(points) - 1)
            dot_r = 5 if is_current else r
            self.chart_canvas.create_oval(
                x - dot_r, y - dot_r, x + dot_r, y + dot_r,
                fill=self.COLORS['chart_point'],
                outline='white', width=2
            )
            # 周标签（只显示部分）
            if i % 2 == 0 or i == len(points) - 1:
                self.chart_canvas.create_text(
                    x, h - margin_bottom + 14,
                    text=labels[i],
                    font=("微软雅黑", 7),
                    fill=self.COLORS['text_secondary'], anchor='center'
                )
            # 完成率标注
            self.chart_canvas.create_text(
                x, y - 12, text="{:.0f}%".format(rates[i]),
                font=("微软雅黑", 7, "bold"),
                fill=self.COLORS['chart_point'], anchor='center'
            )

    def _generate_report(self):
        """生成月度/年度打卡总结报告。"""
        today = date.today()
        records = self.data["records"]

        if not records:
            messagebox.showinfo("总结报告", "暂无打卡记录，无法生成报告。")
            return

        # 本月统计
        month_prefix = today.strftime("%Y-%m")
        month_records = [r for r in records if r["date"].startswith(month_prefix)]
        month_days = len(set(r["date"] for r in month_records))

        # 本月总天数
        _, days_in_month = calendar.monthrange(today.year, today.month)
        month_rate = month_days / min(today.day, days_in_month) * 100 if today.day > 0 else 0

        # 本年统计
        year_prefix = today.strftime("%Y")
        year_records = [r for r in records if r["date"].startswith(year_prefix)]
        year_days = len(set(r["date"] for r in year_records))
        day_of_year = today.timetuple().tm_yday
        year_rate = year_days / day_of_year * 100 if day_of_year > 0 else 0

        # 总统计
        total_days = len(set(r["date"] for r in records))
        streak = self._calc_streak()

        # 心情统计
        mood_counts = {}
        for r in records:
            mood = r.get('mood', '')
            if mood:
                mood_counts[mood] = mood_counts.get(mood, 0) + 1

        # 最早/最近打卡
        all_dates = sorted(set(r["date"] for r in records))
        first_date = all_dates[0] if all_dates else "无"
        last_date = all_dates[-1] if all_dates else "无"

        # 构建报告文本
        report_lines = [
            "=" * 36,
            "       每日存活打卡 · 总结报告",
            "=" * 36,
            "",
            "  报告生成时间: {}".format(today.strftime("%Y-%m-%d %H:%M")),
            "",
            "─" * 36,
            "  【本月统计】{}年{}月".format(today.year, today.month),
            "─" * 36,
            "  本月打卡: {} 天 / {} 天".format(month_days, min(today.day, days_in_month)),
            "  本月完成率: {:.1f}%".format(month_rate),
            "",
            "─" * 36,
            "  【年度统计】{}年".format(today.year),
            "─" * 36,
            "  年度打卡: {} 天 / {} 天".format(year_days, day_of_year),
            "  年度完成率: {:.1f}%".format(year_rate),
            "",
            "─" * 36,
            "  【总体概览】",
            "─" * 36,
            "  累计打卡: {} 天".format(total_days),
            "  连续打卡: {} 天".format(streak),
            "  首次打卡: {}".format(first_date),
            "  最近打卡: {}".format(last_date),
            "",
        ]

        if mood_counts:
            report_lines.append("─" * 36)
            report_lines.append("  【心情统计】")
            report_lines.append("─" * 36)
            mood_order = ["良好", "一般", "疲惫"]
            for mood in mood_order:
                cnt = mood_counts.get(mood, 0)
                bar = "█" * min(cnt, 30)
                report_lines.append("  {}: {} 次  {}".format(mood, cnt, bar))
            report_lines.append("")

        report_lines.extend([
            "─" * 36,
            "  继续保持，加油！",
            "─" * 36,
        ])

        report_text = "\n".join(report_lines)

        # 弹窗显示报告
        report_win = tk.Toplevel(self.root)
        report_win.title("打卡总结报告")
        report_win.geometry("440x600")
        report_win.configure(bg=self.COLORS['bg'])
        report_win.resizable(False, False)

        # 居中
        report_win.update_idletasks()
        rw = report_win.winfo_width()
        rh = report_win.winfo_height()
        sw = report_win.winfo_screenwidth()
        sh = report_win.winfo_screenheight()
        rx = max(0, (sw - rw) // 2)
        ry = max(0, (sh - rh) // 2)
        report_win.geometry("+{}+{}".format(rx, ry))

        # 标题
        tk.Label(
            report_win, text="打卡总结报告",
            font=("微软雅黑", 15, "bold"),
            bg=self.COLORS['bg'], fg=self.COLORS['text_primary']
        ).pack(pady=(15, 10))

        # 报告内容
        text_frame = tk.Frame(report_win, bg='white',
                              highlightbackground=self.COLORS['border'],
                              highlightthickness=1)
        text_frame.pack(fill='both', expand=True, padx=20, pady=(0, 15))

        report_text_widget = tk.Text(
            text_frame,
            font=("Consolas", 10),
            bg='white', fg=self.COLORS['text_primary'],
            relief='flat', bd=0,
            padx=15, pady=10,
            wrap='word'
        )
        report_text_widget.insert('1.0', report_text)
        report_text_widget.config(state='disabled')
        report_text_widget.pack(fill='both', expand=True)

        # 关闭按钮
        close_btn = tk.Button(
            report_win, text="关闭",
            font=("微软雅黑", 11),
            bg=self.COLORS['accent'], fg='white',
            relief='flat', padx=25, pady=6,
            activebackground=self.COLORS['accent_hover'],
            activeforeground='white',
            cursor='hand2',
            command=report_win.destroy
        )
        close_btn.pack(pady=(0, 15))

    # ══════════════════════════════════════════════════════════════════════════
    # 历史记录 / 打卡操作
    # ══════════════════════════════════════════════════════════════════════════

    def _update_history(self):
        """更新最近打卡记录列表。"""
        self.history_list.delete(0, tk.END)
        records = sorted(
            self.data["records"],
            key=lambda r: r["date"],
            reverse=True
        )[:30]

        for i, r in enumerate(records):
            mood_str = ""
            if r.get('mood'):
                mood_str = "  [{}]".format(r['mood'])
            notes_preview = ""
            if r.get('notes', '').strip():
                note = r['notes'].strip().replace('\n', ' ')[:16]
                notes_preview = "  {}".format(note)
            display = "  {:>2d}. {}  {}{}{}  ✅".format(
                len(records) - i, r['date'], r.get('time', ''),
                mood_str, notes_preview)
            self.history_list.insert(tk.END, display)

        if not records:
            self.history_list.insert(tk.END, "  暂无打卡记录")

    def _do_checkin(self):
        """执行打卡操作。"""
        now = datetime.now()
        today_str = date.today().isoformat()
        time_str = now.strftime("%H:%M:%S")

        # 防重复打卡
        if any(r["date"] == today_str for r in self.data["records"]):
            messagebox.showinfo("提示", "今日已打卡，无需重复打卡！")
            return

        # 获取今日事项内容
        notes = self.notes_text.get('1.0', 'end-1c').strip()

        # 添加打卡记录
        record = {
            "date": today_str,
            "time": time_str,
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "notes": notes,
            "mood": self.selected_mood if self.selected_mood else "",
        }
        self.data["records"].append(record)
        self.save_data()
        self.refresh()

        # 里程碑检测
        streak = self._calc_streak()
        if streak in [7, 30, 100, 365, 1000]:
            messagebox.showinfo(
                "里程碑达成！",
                "恭喜你已连续打卡 {} 天！\n继续保持这个好习惯！".format(streak)
            )
        elif streak > 0 and streak % 30 == 0:
            messagebox.showinfo(
                "恭喜！",
                "你已经连续打卡 {} 天！了不起的坚持！".format(streak)
            )

    def _on_closing(self):
        self.root.destroy()

    def run(self):
        """启动应用的主事件循环。"""
        self.root.mainloop()


if __name__ == "__main__":
    app = DailyCheckInApp()
    app.run()
