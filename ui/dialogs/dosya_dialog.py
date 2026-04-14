from datetime import date, timedelta

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QFrame,
    QDateEdit, QTimeEdit, QWidget, QCheckBox, QRadioButton, QButtonGroup,
    QListWidget, QScrollArea, QStackedWidget,
)
from PyQt6.QtCore import Qt, QDate, QTime

from database import get_session, Kisi, Dosya, Kural
from ui.utils import _bg, _btn, _sep

_GUN_ADI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
_GUN_TR  = {
    "Monday": "Pazartesi", "Tuesday": "Salı", "Wednesday": "Çarşamba",
    "Thursday": "Perşembe", "Friday": "Cuma",
    "Saturday": "Cumartesi", "Sunday": "Pazar",
}


def _tr_tarih(d: date) -> str:
    gun = _GUN_TR.get(d.strftime("%A"), d.strftime("%A"))
    return f"{d.strftime('%d.%m.%Y')}  {gun}"


def _field(label: str, widget) -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)
    lbl = QLabel(label)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
    )
    lay.addWidget(lbl)
    lay.addWidget(widget)
    return w


# ──────────────────────────────────────────────────────────────
#  İçerik panelleri
# ──────────────────────────────────────────────────────────────

class _HaftalikPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 4)
        lay.setSpacing(10)

        # Gün seçimi
        gun_row = QHBoxLayout()
        gun_row.setSpacing(4)
        self.chk = []
        for i, ad in enumerate(_GUN_ADI):
            cb = QCheckBox(ad)
            cb.setChecked(i < 5)
            self.chk.append(cb)
            gun_row.addWidget(cb)
        gun_row.addStretch()

        # Tarih aralığı
        self.bas = QDateEdit(QDate.currentDate())
        self.bas.setCalendarPopup(True)
        self.bas.setDisplayFormat("dd.MM.yyyy")
        self.bas.setFixedHeight(30)
        self.bas.setFixedWidth(120)

        self.bit = QDateEdit(QDate.currentDate().addDays(28))
        self.bit.setCalendarPopup(True)
        self.bit.setDisplayFormat("dd.MM.yyyy")
        self.bit.setFixedHeight(30)
        self.bit.setFixedWidth(120)

        tarih_row = QHBoxLayout()
        tarih_row.setSpacing(12)
        tarih_row.addWidget(_field("Başlangıç tarihi", self.bas))
        tarih_row.addWidget(_field("Bitiş tarihi",     self.bit))
        tarih_row.addStretch()

        lay.addLayout(gun_row)
        lay.addLayout(tarih_row)

    def hesapla(self) -> list[date]:
        secili = [i for i, cb in enumerate(self.chk) if cb.isChecked()]
        if not secili:
            raise ValueError("Haftalık kural: en az bir gün seçin.")
        bas = self.bas.date().toPyDate()
        bit = self.bit.date().toPyDate()
        if bas > bit:
            raise ValueError("Haftalık kural: başlangıç bitiş tarihinden önce olmalı.")
        result, d = [], bas
        while d <= bit:
            if d.weekday() in secili:
                result.append(d)
            d += timedelta(days=1)
        return result


class _AylikPanel(QWidget):
    _HAFTA_ADI = ["1. Hafta", "2. Hafta", "3. Hafta", "4. Hafta", "5. Hafta"]

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 4)
        lay.setSpacing(8)

        # ── Alt mod seçimi ──
        mod_ss = (
            "QRadioButton { font-size: 12px; color: #333;"
            " background: transparent; border: none; spacing: 4px; }"
        )
        mod_row = QHBoxLayout()
        mod_row.setSpacing(16)
        self._mod_group = QButtonGroup(self)

        self._rb_hafta = QRadioButton("Hafta / Gün")
        self._rb_hafta.setStyleSheet(mod_ss)
        self._rb_hafta.setChecked(True)

        self._rb_gun_no = QRadioButton("Ayın belirli günleri")
        self._rb_gun_no.setStyleSheet(mod_ss)

        self._mod_group.addButton(self._rb_hafta,  0)
        self._mod_group.addButton(self._rb_gun_no, 1)
        self._mod_group.idClicked.connect(self._mod_degisti)

        mod_row.addWidget(self._rb_hafta)
        mod_row.addWidget(self._rb_gun_no)
        mod_row.addStretch()

        # ── Stacked: iki alt panel ──
        self._stack = QStackedWidget()

        # Panel 0 — Hafta / Gün kombinasyonu
        self._pnl_hafta = QWidget()
        ph = QVBoxLayout(self._pnl_hafta)
        ph.setContentsMargins(0, 0, 0, 0)
        ph.setSpacing(8)

        gun_lbl = QLabel("Haftanın günleri")
        gun_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
        )
        gun_row = QHBoxLayout()
        gun_row.setSpacing(4)
        self.chk_gun = []
        for i, ad in enumerate(_GUN_ADI):
            cb = QCheckBox(ad)
            cb.setChecked(i < 5)
            self.chk_gun.append(cb)
            gun_row.addWidget(cb)
        gun_row.addStretch()

        hafta_lbl = QLabel("Ayın haftaları")
        hafta_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
        )
        hafta_row = QHBoxLayout()
        hafta_row.setSpacing(6)
        self.chk_hafta = []
        for ad in self._HAFTA_ADI:
            cb = QCheckBox(ad)
            cb.setChecked(True)
            self.chk_hafta.append(cb)
            hafta_row.addWidget(cb)
        hafta_row.addStretch()

        ph.addWidget(gun_lbl)
        ph.addLayout(gun_row)
        ph.addWidget(hafta_lbl)
        ph.addLayout(hafta_row)

        # Panel 1 — Gün numarası seçimi
        self._pnl_gun_no = QWidget()
        pg = QVBoxLayout(self._pnl_gun_no)
        pg.setContentsMargins(0, 0, 0, 0)
        pg.setSpacing(4)

        gun_no_lbl = QLabel("Ayın günleri")
        gun_no_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
        )
        grid_w = QWidget()
        grid = QGridLayout(grid_w)
        grid.setSpacing(2)
        grid.setContentsMargins(0, 0, 0, 0)
        self.chk_gun_no = []
        for n in range(1, 32):
            cb = QCheckBox(str(n))
            cb.setFixedWidth(40)
            self.chk_gun_no.append(cb)
            row, col = divmod(n - 1, 8)
            grid.addWidget(cb, row, col)

        pg.addWidget(gun_no_lbl)
        pg.addWidget(grid_w)

        self._stack.addWidget(self._pnl_hafta)   # 0
        self._stack.addWidget(self._pnl_gun_no)  # 1

        # ── Tarih aralığı (ortak) ──
        self.bas = QDateEdit(QDate.currentDate())
        self.bas.setCalendarPopup(True)
        self.bas.setDisplayFormat("dd.MM.yyyy")
        self.bas.setFixedHeight(30)
        self.bas.setFixedWidth(120)

        self.bit = QDateEdit(QDate.currentDate().addMonths(1))
        self.bit.setCalendarPopup(True)
        self.bit.setDisplayFormat("dd.MM.yyyy")
        self.bit.setFixedHeight(30)
        self.bit.setFixedWidth(120)

        tarih_row = QHBoxLayout()
        tarih_row.setSpacing(12)
        tarih_row.addWidget(_field("Başlangıç tarihi", self.bas))
        tarih_row.addWidget(_field("Bitiş tarihi",     self.bit))
        tarih_row.addStretch()

        lay.addLayout(mod_row)
        lay.addWidget(self._stack)
        lay.addLayout(tarih_row)

    def _mod_degisti(self, idx: int):
        self._stack.setCurrentIndex(idx)

    def hesapla(self) -> list[date]:
        bas = self.bas.date().toPyDate()
        bit = self.bit.date().toPyDate()
        if bas > bit:
            raise ValueError("Aylık kural: başlangıç bitiş tarihinden önce olmalı.")

        if self._mod_group.checkedId() == 0:
            # Hafta / Gün kombinasyonu
            secili_gunler   = {i     for i, cb in enumerate(self.chk_gun)    if cb.isChecked()}
            secili_haftalar = {i + 1 for i, cb in enumerate(self.chk_hafta) if cb.isChecked()}
            if not secili_gunler:
                raise ValueError("Aylık kural: en az bir gün seçin.")
            if not secili_haftalar:
                raise ValueError("Aylık kural: en az bir hafta seçin.")
            result, d = [], bas
            while d <= bit:
                hafta_no = (d.day - 1) // 7 + 1
                if d.weekday() in secili_gunler and hafta_no in secili_haftalar:
                    result.append(d)
                d += timedelta(days=1)
        else:
            # Gün numarası
            secili_no = {i + 1 for i, cb in enumerate(self.chk_gun_no) if cb.isChecked()}
            if not secili_no:
                raise ValueError("Aylık kural: en az bir gün numarası seçin.")
            result, d = [], bas
            while d <= bit:
                if d.day in secili_no:
                    result.append(d)
                d += timedelta(days=1)

        return result


class _OzelPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tarihler: list[date] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 4)
        lay.setSpacing(8)

        add_row = QHBoxLayout()
        add_row.setSpacing(8)

        self.picker = QDateEdit(QDate.currentDate())
        self.picker.setCalendarPopup(True)
        self.picker.setDisplayFormat("dd.MM.yyyy")
        self.picker.setFixedHeight(32)

        btn_ekle = _btn("+ Ekle", "#3b8de0", "#2e7bcf", "#2568b5", h=32, w=72)
        btn_ekle.clicked.connect(self._ekle)

        btn_temizle = _btn("Temizle", "#64748b", "#536070", "#445060", h=32, w=72)
        btn_temizle.clicked.connect(self._temizle)

        add_row.addWidget(_field("Tarih", self.picker))
        add_row.addWidget(btn_ekle,    0, Qt.AlignmentFlag.AlignBottom)
        add_row.addWidget(btn_temizle, 0, Qt.AlignmentFlag.AlignBottom)
        add_row.addStretch()

        self.lst = QListWidget()
        self.lst.setFixedHeight(80)
        self.lst.setStyleSheet(
            "QListWidget { background: #f8fafc; border: 1px solid #dde1e7;"
            " border-radius: 5px; font-size: 12px; }"
            "QListWidget::item { padding: 3px 8px; }"
            "QListWidget::item:selected { background: #deeeff; color: #1a1a2e; }"
        )
        self.lst.itemDoubleClicked.connect(self._kaldir)

        hint = QLabel("Çift tıklayarak kaldırabilirsiniz.")
        hint.setStyleSheet("font-size: 11px; color: #aaa; background: transparent;")

        lay.addLayout(add_row)
        lay.addWidget(self.lst)
        lay.addWidget(hint)

    def _ekle(self):
        t = self.picker.date().toPyDate()
        if t not in self._tarihler:
            self._tarihler.append(t)
            self._tarihler.sort()
            self._refresh_lst()

    def _temizle(self):
        self._tarihler.clear()
        self._refresh_lst()

    def _kaldir(self, item):
        idx = self.lst.row(item)
        if 0 <= idx < len(self._tarihler):
            self._tarihler.pop(idx)
            self._refresh_lst()

    def _refresh_lst(self):
        self.lst.clear()
        for t in self._tarihler:
            self.lst.addItem(_tr_tarih(t))

    def hesapla(self) -> list[date]:
        return list(self._tarihler)


# ──────────────────────────────────────────────────────────────
#  Dinamik kural kartı
# ──────────────────────────────────────────────────────────────

class _KuralKarti(QWidget):
    TIPLER = ["Haftalık", "Aylık", "Özel"]

    def __init__(self, index: int, on_remove, parent=None):
        super().__init__(parent)
        _bg(self, "#ffffff")
        # Sadece kartın kendisine border — child widget'lara cascade ETMEZ
        self.setObjectName("kural_karti")
        self.setStyleSheet(
            "QWidget#kural_karti { border: 1px solid #dde1e7; border-radius: 8px; }"
        )
        self._on_remove = on_remove

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(4)

        # ── Başlık satırı ──
        hdr = QHBoxLayout()
        hdr.setSpacing(8)

        self.lbl_idx = QLabel(f"Kural #{index}")
        self.lbl_idx.setStyleSheet(
            "font-size: 11px; font-weight: 700; color: #888;"
            " background: transparent; border: none;"
        )

        # ── Radio butonlar ──
        self._btn_group = QButtonGroup(self)
        self._radios = []
        radio_ss = (
            "QRadioButton { font-size: 12px; color: #444;"
            " background: transparent; border: none; spacing: 4px; }"
            "QRadioButton::indicator { width: 14px; height: 14px; }"
        )
        for i, tip in enumerate(self.TIPLER):
            rb = QRadioButton(tip)
            rb.setStyleSheet(radio_ss)
            self._btn_group.addButton(rb, i)
            self._radios.append(rb)
        self._radios[0].setChecked(True)
        self._btn_group.idClicked.connect(self._tip_degisti)

        # ── Saat aralığı ──
        self.inp_bas = QTimeEdit(QTime(8, 0))
        self.inp_bas.setDisplayFormat("HH:mm")
        self.inp_bas.setFixedHeight(26)
        self.inp_bas.setFixedWidth(60)

        ayrac_lbl = QLabel("–")
        ayrac_lbl.setStyleSheet(
            "color: #888; background: transparent; border: none; font-size: 12px;"
        )

        self.inp_bit = QTimeEdit(QTime(9, 0))
        self.inp_bit.setDisplayFormat("HH:mm")
        self.inp_bit.setFixedHeight(26)
        self.inp_bit.setFixedWidth(60)

        btn_sil = QPushButton("✕")
        btn_sil.setFixedSize(24, 24)
        btn_sil.setToolTip("Bu kuralı kaldır")
        btn_sil.setStyleSheet(
            "QPushButton { background-color: #fee2e2; color: #b91c1c;"
            " border: 1px solid #fca5a5; border-radius: 4px;"
            " font-size: 11px; font-weight: 700; }"
            "QPushButton:hover   { background-color: #fca5a5; }"
            "QPushButton:pressed { background-color: #f87171; color: white; }"
        )
        btn_sil.clicked.connect(lambda: on_remove(self))

        hdr.addWidget(self.lbl_idx)
        hdr.addSpacing(8)
        for rb in self._radios:
            hdr.addWidget(rb)
        hdr.addStretch()
        hdr.addWidget(self.inp_bas)
        hdr.addWidget(ayrac_lbl)
        hdr.addWidget(self.inp_bit)
        hdr.addSpacing(6)
        hdr.addWidget(btn_sil)
        lay.addLayout(hdr)

        # Header altı ince çizgi
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background: #eef0f4; border: none; }")
        lay.addWidget(sep)

        # ── Stacked içerik ──
        self.stack = QStackedWidget()
        self.pnl_hft  = _HaftalikPanel()
        self.pnl_ayl  = _AylikPanel()
        self.pnl_ozel = _OzelPanel()
        self.stack.addWidget(self.pnl_hft)   # 0
        self.stack.addWidget(self.pnl_ayl)   # 1
        self.stack.addWidget(self.pnl_ozel)  # 2
        lay.addWidget(self.stack)

    def set_index(self, idx: int):
        self.lbl_idx.setText(f"Kural #{idx}")

    def _tip_degisti(self, idx: int):
        self.stack.setCurrentIndex(idx)

    def hesapla(self) -> list[date]:
        idx = self._btn_group.checkedId()
        panel = [self.pnl_hft, self.pnl_ayl, self.pnl_ozel][idx]
        return panel.hesapla()

    def saat_araligi(self):
        """(baslangic_saati, bitis_saati) döner."""
        return self.inp_bas.time().toPyTime(), self.inp_bit.time().toPyTime()

    def tip_adi(self) -> str:
        return self.TIPLER[self._btn_group.checkedId()]


# ──────────────────────────────────────────────────────────────
#  Ana dialog
# ──────────────────────────────────────────────────────────────

class DosyaDialog(QDialog):
    def __init__(self, parent=None, kisi_id=None, dosya_id=None):
        super().__init__(parent)
        self.kisi_id   = kisi_id
        self.dosya_id  = dosya_id
        self._duz_mode = dosya_id is not None
        self._tarihler: list[date] = []
        self._kartlar:  list[_KuralKarti] = []
        self._silinecek_ids: list[int] = []   # düzenleme modunda silinecek kural ID'leri

        self.setWindowTitle("Dosya Düzenle" if self._duz_mode else "Dosya Ekle")
        self.setMinimumWidth(520)
        self.setModal(True)
        self._build_ui()
        if self._duz_mode:
            self._load(dosya_id)

    # ─────────── UI ───────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Başlık
        hdr = QWidget()
        hdr.setFixedHeight(62)
        _bg(hdr, "#1e2a38")
        h_lay = QVBoxLayout(hdr)
        h_lay.setContentsMargins(22, 0, 22, 0)
        h_lay.setSpacing(2)

        s = get_session()
        kisi = s.get(Kisi, self.kisi_id)
        kisi_ad = f"{kisi.ad} {kisi.soyad}" if kisi else ""
        s.close()

        lbl_title = QLabel("Dosya Düzenle" if self._duz_mode else "Yeni Dosya Ekle")
        lbl_title.setStyleSheet(
            "color: white; font-size: 15px; font-weight: 700; background: transparent;"
        )
        lbl_kisi = QLabel(kisi_ad)
        lbl_kisi.setStyleSheet("color: #7a9ab5; font-size: 12px; background: transparent;")
        h_lay.addWidget(lbl_title)
        h_lay.addWidget(lbl_kisi)
        root.addWidget(hdr)

        # Scroll
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        body_w = QWidget()
        _bg(body_w, "#f5f7fa")
        self._body_lay = QVBoxLayout(body_w)
        self._body_lay.setContentsMargins(20, 18, 20, 18)
        self._body_lay.setSpacing(14)

        # Dosya No + Saat
        row_top = QHBoxLayout()
        row_top.setSpacing(12)

        self.inp_no = QLineEdit()
        self.inp_no.setFixedHeight(34)
        self.inp_no.setPlaceholderText("Örn: 2025/001-A")

        row_top.addWidget(_field("Dosya No *", self.inp_no))
        row_top.addStretch()
        self._body_lay.addLayout(row_top)

        self.inp_aciklama = QLineEdit()
        self.inp_aciklama.setFixedHeight(34)
        self.inp_aciklama.setPlaceholderText("İsteğe bağlı not")
        self._body_lay.addWidget(_field("Açıklama", self.inp_aciklama))

        if not self._duz_mode:
            # ── Yeni dosya: kural kartları ──
            sep_lbl = QLabel("Tarih Kuralları")
            sep_lbl.setStyleSheet(
                "font-size: 12px; font-weight: 700; color: #555; background: transparent;"
            )
            self._body_lay.addWidget(sep_lbl)
            self._body_lay.addStretch()
            self.btn_kural_ekle = _btn(
                "+ Kural Ekle", "#ebf4fd", "#d6eafa", "#c8e2fa",
                fg="#2e7bcf", h=36, border="#90c4f0", fs=12,
            )
            self._body_lay.addWidget(self.btn_kural_ekle)
            self.btn_kural_ekle.clicked.connect(self._kural_ekle)
            self.btn_hesapla = _btn(
                "Tarihleri Hesapla", "#3b8de0", "#2e7bcf", "#2568b5", h=36,
            )
            self.btn_hesapla.clicked.connect(self._hesapla)
            self._body_lay.addWidget(self.btn_hesapla)
            self._body_lay.addWidget(self._build_onizleme())
            self._kural_ekle()

        else:
            # ── Düzenleme: mevcut kurallar listesi ──
            mevcut_hdr = QHBoxLayout()
            mevcut_hdr.setSpacing(8)
            mevcut_baslik = QLabel("Mevcut Kurallar")
            mevcut_baslik.setStyleSheet(
                "font-size: 12px; font-weight: 700; color: #555; background: transparent;"
            )
            self.lbl_kural_say = QLabel("0 kural")
            self.lbl_kural_say.setStyleSheet(
                "font-size: 11px; color: #999; background: transparent;"
            )
            mevcut_hdr.addWidget(mevcut_baslik)
            mevcut_hdr.addWidget(self.lbl_kural_say)
            mevcut_hdr.addStretch()
            self._body_lay.addLayout(mevcut_hdr)

            # Kurallar listesi (scroll)
            self._mevcut_ic = QWidget()
            _bg(self._mevcut_ic, "#ffffff")
            self._mevcut_ic.setStyleSheet(
                "QWidget { border: 1px solid #dde1e7; border-radius: 7px; }"
            )
            self._mevcut_ic_lay = QVBoxLayout(self._mevcut_ic)
            self._mevcut_ic_lay.setContentsMargins(0, 0, 0, 0)
            self._mevcut_ic_lay.setSpacing(0)

            mevcut_scroll = QScrollArea()
            mevcut_scroll.setWidgetResizable(True)
            mevcut_scroll.setFrameShape(QFrame.Shape.NoFrame)
            mevcut_scroll.setFixedHeight(180)
            mevcut_scroll.setWidget(self._mevcut_ic)
            self._body_lay.addWidget(mevcut_scroll)

            # ── Yeni kurallar ekle bölümü ──
            self._body_lay.addWidget(_sep())
            yeni_lbl = QLabel("Yeni Tarihler Ekle")
            yeni_lbl.setStyleSheet(
                "font-size: 12px; font-weight: 700; color: #555; background: transparent;"
            )
            self._body_lay.addWidget(yeni_lbl)
            self._body_lay.addStretch()
            self.btn_kural_ekle = _btn(
                "+ Kural Ekle", "#ebf4fd", "#d6eafa", "#c8e2fa",
                fg="#2e7bcf", h=36, border="#90c4f0", fs=12,
            )
            self._body_lay.addWidget(self.btn_kural_ekle)
            self.btn_kural_ekle.clicked.connect(self._kural_ekle)
            self.btn_hesapla = _btn(
                "Tarihleri Hesapla", "#3b8de0", "#2e7bcf", "#2568b5", h=36,
            )
            self.btn_hesapla.clicked.connect(self._hesapla)
            self._body_lay.addWidget(self.btn_hesapla)
            self._body_lay.addWidget(self._build_onizleme())
            self._kural_ekle()

        scroll.setWidget(body_w)
        root.addWidget(scroll)

        # Buton çubuğu
        root.addWidget(_sep())
        btn_bar = QWidget()
        btn_bar.setFixedHeight(56)
        _bg(btn_bar, "#ffffff")
        bl = QHBoxLayout(btn_bar)
        bl.setContentsMargins(20, 0, 20, 0)
        bl.setSpacing(10)
        bl.addStretch()

        btn_iptal = _btn("İptal", "#64748b", "#536070", "#445060", w=90)
        btn_iptal.clicked.connect(self.reject)

        self.btn_kaydet = _btn(
            "Güncelle" if self._duz_mode else "Kaydet",
            "#3b8de0", "#2e7bcf", "#2568b5", w=110,
        )
        self.btn_kaydet.clicked.connect(self._kaydet)

        bl.addWidget(btn_iptal)
        bl.addWidget(self.btn_kaydet)
        root.addWidget(btn_bar)

        self.resize(520, 760 if self._duz_mode else 680)

    def _build_onizleme(self) -> QWidget:
        frame = QWidget()
        _bg(frame, "#ffffff")
        frame.setStyleSheet(
            "QWidget { border: 1px solid #dde1e7; border-radius: 8px; }"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)

        hdr_row = QHBoxLayout()
        self.lbl_onizleme = QLabel("— Henüz hesaplanmadı —")
        self.lbl_onizleme.setStyleSheet(
            "font-size: 12px; font-weight: 700; color: #1a1a2e;"
            " background: transparent; border: none;"
        )
        hdr_row.addWidget(self.lbl_onizleme)
        hdr_row.addStretch()
        lay.addLayout(hdr_row)

        self.lst_onizleme = QListWidget()
        self.lst_onizleme.setFixedHeight(140)
        self.lst_onizleme.setStyleSheet(
            "QListWidget { background: #f8fafc; border: 1px solid #dde1e7;"
            " border-radius: 6px; font-size: 12px; }"
            "QListWidget::item { padding: 4px 10px; border: none; }"
            "QListWidget::item:selected { background: #deeeff; color: #1a1a2e; }"
        )
        lay.addWidget(self.lst_onizleme)
        return frame

    # ─────────── Kural kartı yönetimi ───────────

    def _kural_ekle(self):
        idx = len(self._kartlar) + 1
        kart = _KuralKarti(idx, self._kural_kaldir)
        self._kartlar.append(kart)
        insert_pos = self._body_lay.count() - 4
        self._body_lay.insertWidget(insert_pos, kart)

    def _kural_kaldir(self, kart: _KuralKarti):
        if len(self._kartlar) <= 1:
            QMessageBox.information(self, "Bilgi", "En az bir kural olmalıdır.")
            return
        self._kartlar.remove(kart)
        self._body_lay.removeWidget(kart)
        kart.deleteLater()
        for i, k in enumerate(self._kartlar, 1):
            k.set_index(i)

    # ─────────── Hesaplama ───────────

    def _hesapla(self):
        # Her kart: (tarih, bas, bit) tuple listesi üretir
        kart_tuples: list[tuple] = []
        hatalar = []

        for i, kart in enumerate(self._kartlar, 1):
            bas, bit = kart.saat_araligi()
            if bas >= bit:
                hatalar.append(f"Kural #{i}: başlangıç saati bitiş saatinden önce olmalı.")
                continue
            try:
                tarihler = kart.hesapla()
                if not tarihler:
                    hatalar.append(f"Kural #{i} ({kart.tip_adi()}): hiç tarih üretilmedi.")
                else:
                    for t in tarihler:
                        kart_tuples.append((t, bas, bit))
            except ValueError as e:
                hatalar.append(str(e))

        if hatalar:
            QMessageBox.warning(self, "Uyarı", "\n\n".join(hatalar))
            if not kart_tuples:
                return

        self._tarihler = sorted(kart_tuples, key=lambda x: x[0])

        # Düzenleme modunda mevcut tarihleri önceden yükle
        mevcut_tarihler: set = set()
        if self._duz_mode and self.dosya_id:
            s = get_session()
            try:
                from database import Kural as _Kural
                mevcut_tarihler = {
                    k.tarih for k in
                    s.query(_Kural).filter_by(dosya_id=self.dosya_id).all()
                    if k.id not in self._silinecek_ids
                }
            finally:
                s.close()

        self.lst_onizleme.clear()
        yeni_say = 0
        for t, bas, bit in self._tarihler:
            if t in mevcut_tarihler:
                self.lst_onizleme.addItem(
                    f"⚠  {_tr_tarih(t)}   {bas.strftime('%H:%M')}–{bit.strftime('%H:%M')}  (zaten var, atlanacak)"
                )
            else:
                self.lst_onizleme.addItem(
                    f"{_tr_tarih(t)}   {bas.strftime('%H:%M')}–{bit.strftime('%H:%M')}"
                )
                yeni_say += 1

        if self._duz_mode and mevcut_tarihler:
            atlanan = len(self._tarihler) - yeni_say
            self.lbl_onizleme.setText(
                f"Eklenecek {yeni_say} tarih" +
                (f"  ·  {atlanan} zaten var (atlanacak)" if atlanan else "")
            )
        else:
            self.lbl_onizleme.setText(f"Oluşturulacak {len(self._tarihler)} tarih")

    # ─────────── Yükle / Kaydet ───────────

    def _load(self, dosya_id):
        s = get_session()
        d = s.get(Dosya, dosya_id)
        if not d:
            s.close()
            return
        self.inp_no.setText(d.dosya_no)
        self.inp_aciklama.setText(d.aciklama or "")

        kurallar = sorted(d.kurallar, key=lambda k: k.tarih)
        s.close()

        for k in kurallar:
            self._mevcut_satir_ekle(k.id, k.tarih, k.baslangic_saati, k.bitis_saati)
        self._mevcut_say_guncelle()

    def _mevcut_satir_ekle(self, kural_id, tarih, bas, bit):
        """Mevcut kurallar listesine bir satır ekler."""
        satir = QWidget()
        _bg(satir, "#ffffff")
        satir.setFixedHeight(36)
        lay = QHBoxLayout(satir)
        lay.setContentsMargins(12, 0, 8, 0)
        lay.setSpacing(10)

        tarih_lbl = QLabel(_tr_tarih(tarih))
        tarih_lbl.setStyleSheet(
            "font-size: 12px; color: #1a1a2e; background: transparent; border: none;"
        )
        saat_lbl = QLabel(
            f"{bas.strftime('%H:%M')}–{bit.strftime('%H:%M')}"
            if hasattr(bas, 'strftime') else
            f"{bas.hour:02d}:{bas.minute:02d}–{bit.hour:02d}:{bit.minute:02d}"
        )
        saat_lbl.setStyleSheet(
            "font-size: 11px; color: #888; background: transparent; border: none;"
        )

        btn_sil = QPushButton("✕")
        btn_sil.setFixedSize(22, 22)
        btn_sil.setStyleSheet(
            "QPushButton { background:#fee2e2; color:#b91c1c; border:1px solid #fca5a5;"
            " border-radius:4px; font-size:10px; font-weight:700; }"
            "QPushButton:hover { background:#fca5a5; }"
        )
        btn_sil.clicked.connect(lambda _, sid=kural_id, sw=satir: self._mevcut_sil(sid, sw))

        lay.addWidget(tarih_lbl)
        lay.addStretch()
        lay.addWidget(saat_lbl)
        lay.addWidget(btn_sil)

        # Alt çizgi (son satır hariç)
        self._mevcut_ic_lay.addWidget(satir)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background:#f0f0f0; border:none; }")
        self._mevcut_ic_lay.addWidget(sep)

    def _mevcut_sil(self, kural_id, satir_widget):
        """Satırı listeden gizler ve ID'yi silinecekler listesine ekler."""
        self._silinecek_ids.append(kural_id)
        satir_widget.hide()
        # Hemen altındaki ayırıcıyı da gizle
        idx = self._mevcut_ic_lay.indexOf(satir_widget)
        if idx >= 0 and idx + 1 < self._mevcut_ic_lay.count():
            item = self._mevcut_ic_lay.itemAt(idx + 1)
            if item and item.widget():
                item.widget().hide()
        self._mevcut_say_guncelle()

    def _mevcut_say_guncelle(self):
        """Sayaç etiketini günceller."""
        toplam = self._mevcut_ic_lay.count() // 2   # her kural = satir + sep
        silinen = len(self._silinecek_ids)
        kalan = toplam - silinen
        self.lbl_kural_say.setText(f"{kalan} kural ({silinen} silinecek)" if silinen else f"{kalan} kural")

    def _kaydet(self):
        no       = self.inp_no.text().strip()
        aciklama = self.inp_aciklama.text().strip() or None

        if not no:
            QMessageBox.warning(self, "Uyarı", "Dosya numarası boş bırakılamaz.")
            self.inp_no.setFocus()
            return

        s = get_session()
        try:
            if self._duz_mode:
                d = s.get(Dosya, self.dosya_id)
                d.dosya_no = no
                d.aciklama = aciklama
                for kid in self._silinecek_ids:
                    k = s.get(Kural, kid)
                    if k:
                        s.delete(k)
                # Silindikten sonra kalan mevcut tarihler
                mevcut = {
                    k.tarih for k in d.kurallar
                    if k.id not in self._silinecek_ids
                }
                atlanan = 0
                for t, bas, bit in self._tarihler:
                    if t in mevcut:
                        atlanan += 1
                        continue
                    s.add(Kural(
                        dosya_id        = self.dosya_id,
                        tarih           = t,
                        baslangic_saati = bas,
                        bitis_saati     = bit,
                    ))
                    mevcut.add(t)  # aynı hesaplamadan tekrar eklenmesini önle
                s.commit()
                if atlanan:
                    QMessageBox.information(
                        self, "Bilgi",
                        f"{atlanan} tarih zaten mevcut olduğu için atlandı."
                    )
                self.accept()
            else:
                if not self._tarihler:
                    QMessageBox.warning(self, "Uyarı",
                        "Hiç tarih seçilmedi.\n"
                        "Kuralları doldurup 'Tarihleri Hesapla'ya basın.")
                    return
                dosya = Dosya(
                    kisi_id  = self.kisi_id,
                    dosya_no = no,
                    aciklama = aciklama,
                )
                s.add(dosya)
                s.flush()
                for t, bas, bit in self._tarihler:
                    s.add(Kural(
                        dosya_id        = dosya.id,
                        tarih           = t,
                        baslangic_saati = bas,
                        bitis_saati     = bit,
                    ))
                s.commit()
                self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))
        finally:
            s.close()
