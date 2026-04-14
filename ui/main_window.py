from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QFrame, QStackedWidget, QStatusBar,
    QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from datetime import datetime

from ui.pages.dashboard import DashboardPage
from ui.pages.kisiler_page import KisilerPage
from ui.pages.raporlar_page import RaporlarPage
from ui.pages.cihazlar_page import CihazlarPage
from ui.pages.okumalar_page import OkumalarPage
from ui.pages.ayarlar_page import AyarlarPage


NAV_ITEMS = [
    ("dashboard", "  Dashboard",       "Dashboard"),
    ("kisiler",   "  Kişiler",         "Kişiler"),
    ("okumalar",  "  Okuma Kayıtları", "Okuma Kayıtları"),
    ("raporlar",  "  Raporlar",        "Raporlar"),
    ("cihazlar",  "  Cihazlar",        "Cihaz Yönetimi"),
    ("ayarlar",   "  Ayarlar",         "Ayarlar"),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NetYok — Parmak İzi Yoklama Sistemi")
        self.setMinimumSize(1100, 700)
        self.resize(1280, 780)
        self._active_nav = None
        self._build_ui()
        self._nav_to("dashboard")

        # Saati güncelle
        self._timer = QTimer()
        self._timer.timeout.connect(self._update_clock)
        self._timer.start(1000)
        self._update_clock()

    def _build_ui(self):
        root_widget = QWidget()
        self.setCentralWidget(root_widget)
        root = QHBoxLayout(root_widget)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(220)
        sb_lay = QVBoxLayout(self.sidebar)
        sb_lay.setContentsMargins(0, 0, 0, 0)
        sb_lay.setSpacing(0)

        # Brand
        brand = QFrame()
        brand.setObjectName("sidebar_brand")
        brand.setStyleSheet("#sidebar_brand { background:#151f2b; padding:20px 16px; }")
        b_lay = QVBoxLayout(brand)
        b_lay.setContentsMargins(16, 20, 16, 20)
        b_lay.setSpacing(3)

        icon_lbl = QLabel("🖐")
        icon_lbl.setStyleSheet("font-size:28px;")
        brand_title = QLabel("NetYok")
        brand_title.setObjectName("brand_title")
        brand_title.setStyleSheet("color:white; font-size:18px; font-weight:700; letter-spacing:1px;")
        brand_sub = QLabel("Parmak İzi Yoklama")
        brand_sub.setObjectName("brand_sub")
        brand_sub.setStyleSheet("color:#6b8097; font-size:11px;")

        b_lay.addWidget(icon_lbl)
        b_lay.addWidget(brand_title)
        b_lay.addWidget(brand_sub)
        sb_lay.addWidget(brand)

        # Nav — üst menü
        sb_lay.addSpacing(8)
        self._nav_btns = {}
        main_nav = [k for k in NAV_ITEMS if k[0] != "ayarlar"]
        for key, text, _ in main_nav:
            btn = self._make_nav_btn(key, text)
            self._nav_btns[key] = btn
            sb_lay.addWidget(btn)

        sb_lay.addStretch()

        # Ayırıcı
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background: #2a3a4a; border: none; }")
        sb_lay.addWidget(sep)

        # Ayarlar — altta
        btn_ayar = self._make_nav_btn("ayarlar", "  Ayarlar")
        self._nav_btns["ayarlar"] = btn_ayar
        sb_lay.addWidget(btn_ayar)

        # Version footer
        footer = QFrame()
        footer.setStyleSheet("background:#151f2b; padding:10px 16px;")
        f_lay = QVBoxLayout(footer)
        f_lay.setContentsMargins(16, 10, 16, 10)
        ver = QLabel("v1.0.0 · NetYok © 2024")
        ver.setStyleSheet("color:#3d5166; font-size:10px;")
        f_lay.addWidget(ver)
        sb_lay.addWidget(footer)

        root.addWidget(self.sidebar)

        # ── Sağ Taraf ──
        right = QWidget()
        right.setStyleSheet("background:#f5f5f5;")
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(0)

        # Topbar
        self.topbar = QFrame()
        self.topbar.setObjectName("topbar")
        self.topbar.setFixedHeight(54)
        tb_lay = QHBoxLayout(self.topbar)
        tb_lay.setContentsMargins(24, 0, 24, 0)

        self.page_title_lbl = QLabel()
        self.page_title_lbl.setObjectName("page_title")
        self.page_title_lbl.setStyleSheet("font-size:17px; font-weight:600; color:#1e2a38;")

        self.clock_lbl = QLabel()
        self.clock_lbl.setStyleSheet("color:#888; font-size:12px;")

        tb_lay.addWidget(self.page_title_lbl)
        tb_lay.addStretch()
        tb_lay.addWidget(self.clock_lbl)
        right_lay.addWidget(self.topbar)

        # Sayfa alanı
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background:#f5f5f5;")

        self.pages = {
            "dashboard": DashboardPage(),
            "kisiler":   KisilerPage(),
            "okumalar":  OkumalarPage(),
            "raporlar":  RaporlarPage(),
            "cihazlar":  CihazlarPage(),
            "ayarlar":   AyarlarPage(),
        }
        for page in self.pages.values():
            self.stack.addWidget(page)

        right_lay.addWidget(self.stack)
        root.addWidget(right)

        # Status bar
        self.statusBar().setStyleSheet(
            "QStatusBar { background:#1e2a38; color:#6b8097; font-size:11px; }"
        )
        self.statusBar().showMessage("Hazır")

    def _make_nav_btn(self, key, text):
        btn = QPushButton(text)
        btn.setObjectName("nav_btn")
        btn.setCheckable(False)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        btn.setFixedHeight(44)
        btn.clicked.connect(lambda _, k=key: self._nav_to(k))
        return btn

    def _nav_to(self, key):
        # Önceki aktif butonu sıfırla
        if self._active_nav and self._active_nav in self._nav_btns:
            btn = self._nav_btns[self._active_nav]
            btn.setProperty("active", False)
            btn.setStyleSheet("")
            btn.setObjectName("nav_btn")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # Yeni aktif
        self._active_nav = key
        btn = self._nav_btns[key]
        btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255,255,255,0.10);
                color: #ffffff;
                border: none;
                border-left: 3px solid #3b9ddd;
                text-align: left;
                padding: 11px 17px;
                font-size: 13px;
            }
        """)

        # Sayfa başlığını güncelle
        for k, _, title in NAV_ITEMS:
            if k == key:
                self.page_title_lbl.setText(title)
                break

        # Sayfayı göster ve yenile
        page = self.pages[key]
        self.stack.setCurrentWidget(page)

        if hasattr(page, "refresh"):
            page.refresh()

    def _update_clock(self):
        now = datetime.now()
        self.clock_lbl.setText(now.strftime("📅 %d.%m.%Y  🕐 %H:%M:%S"))
