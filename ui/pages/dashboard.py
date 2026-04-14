from datetime import date, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QTimeEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QSizePolicy
)
from PyQt6.QtCore import Qt, QTime, QDate
from PyQt6.QtGui import QColor, QFont
from database import get_session, Kisi, Dosya, Kural, Okuma
from datetime import datetime


def _uyum_istatistik(s, bas, bit):
    """bas–bit tarih aralığındaki kurallar için (toplam, uydu, uymadı) döner."""
    kurallar = (
        s.query(Kural)
        .join(Dosya)
        .filter(Kural.tarih >= bas, Kural.tarih <= bit)
        .all()
    )
    if not kurallar:
        return 0, 0, 0

    bas_dt = datetime.combine(bas, datetime.min.time())
    bit_dt = datetime.combine(bit, datetime.max.time().replace(microsecond=0))

    okumalar = (
        s.query(Okuma)
        .filter(
            Okuma.okuma_zamani >= bas_dt,
            Okuma.okuma_zamani <= bit_dt,
            Okuma.durum == "basarili",
        )
        .all()
    )

    okuma_map: dict = {}
    for ok in okumalar:
        okuma_map.setdefault(ok.kisi_id, []).append(
            (ok.okuma_zamani.date(), ok.okuma_zamani.time())
        )

    uydu = 0
    for k in kurallar:
        kisi_id = k.dosya.kisi_id
        for (od, ot) in okuma_map.get(kisi_id, []):
            if od == k.tarih and k.baslangic_saati <= ot <= k.bitis_saati:
                uydu += 1
                break

    toplam = len(kurallar)
    return toplam, uydu, toplam - uydu


class StatCard(QFrame):
    COLORS = {
        "blue":   ("#3b9ddd", "#2e86c1"),
        "green":  ("#27ae60", "#1e8449"),
        "orange": ("#e67e22", "#ca6f1e"),
        "purple": ("#9b59b6", "#7d3c98"),
    }

    def __init__(self, label, value, color="blue", icon=""):
        super().__init__()
        self.setObjectName("stat_card")
        c1, c2 = self.COLORS[color]
        self.setStyleSheet(f"""
            QFrame#stat_card {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {c1}, stop:1 {c2});
                border-radius: 10px;
                min-height: 100px;
            }}
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)

        top = QHBoxLayout()
        val_lbl = QLabel(str(value))
        val_lbl.setObjectName("stat_value")
        val_lbl.setStyleSheet("color:white; font-size:34px; font-weight:700;")

        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size:36px; color:rgba(255,255,255,0.25);")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        icon_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        top.addWidget(val_lbl)
        top.addWidget(icon_lbl)

        name_lbl = QLabel(label)
        name_lbl.setStyleSheet("color:rgba(255,255,255,0.85); font-size:12px;")

        lay.addLayout(top)
        lay.addWidget(name_lbl)


class DashboardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        scroll_lay = QVBoxLayout(self)
        scroll_lay.setContentsMargins(24, 24, 24, 24)
        scroll_lay.setSpacing(20)

        # ── Stat Cards ──
        grid = QGridLayout()
        grid.setSpacing(14)

        self.card_toplam = StatCard("Toplam Kişi", "—", "blue", "👥")
        self.card_parmak = StatCard("Parmak İzi Kayıtlı", "—", "green", "🖐")
        self.card_bugun  = StatCard("Bugünkü Program", "—", "orange", "📅")
        self.card_okuma  = StatCard("Toplam Okuma", "—", "purple", "📊")

        grid.addWidget(self.card_toplam, 0, 0)
        grid.addWidget(self.card_parmak, 0, 1)
        grid.addWidget(self.card_bugun,  0, 2)
        grid.addWidget(self.card_okuma,  0, 3)
        scroll_lay.addLayout(grid)

        # ── Uyum İstatistikleri ──
        uyum_frame = QFrame()
        uyum_frame.setObjectName("card")
        uyum_lay = QVBoxLayout(uyum_frame)
        uyum_lay.setContentsMargins(0, 0, 0, 0)
        uyum_lay.setSpacing(0)

        uyum_hdr = QFrame()
        uyum_hdr.setFixedHeight(46)
        uyum_hdr.setStyleSheet(
            "QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }"
        )
        uh_lay = QHBoxLayout(uyum_hdr)
        uh_lay.setContentsMargins(18, 0, 18, 0)
        uh_lbl = QLabel("Uyum İstatistikleri")
        uh_lbl.setStyleSheet(
            "font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;"
        )
        uh_lay.addWidget(uh_lbl)
        uyum_lay.addWidget(uyum_hdr)

        uyum_body = QFrame()
        uyum_body.setStyleSheet("background: white; border: none;")
        ub_lay = QHBoxLayout(uyum_body)
        ub_lay.setContentsMargins(0, 0, 0, 0)
        ub_lay.setSpacing(0)

        def uyum_kolon(baslik, renk):
            w = QWidget()
            w.setStyleSheet("background: transparent;")
            wl = QVBoxLayout(w)
            wl.setContentsMargins(20, 14, 20, 14)
            wl.setSpacing(5)
            b_lbl = QLabel(baslik)
            b_lbl.setStyleSheet(
                f"font-size:13px; font-weight:700; color:{renk}; background:transparent;"
            )
            t_lbl = QLabel("— kural")
            t_lbl.setStyleSheet("font-size:12px; color:#666; background:transparent;")
            u_lbl = QLabel("✔  — uydu")
            u_lbl.setStyleSheet("font-size:12px; color:#27ae60; background:transparent;")
            n_lbl = QLabel("✘  — uymadı")
            n_lbl.setStyleSheet("font-size:12px; color:#e74c3c; background:transparent;")
            wl.addWidget(b_lbl)
            wl.addWidget(t_lbl)
            wl.addWidget(u_lbl)
            wl.addWidget(n_lbl)
            return w, t_lbl, u_lbl, n_lbl

        def vsep():
            f = QFrame()
            f.setFrameShape(QFrame.Shape.VLine)
            f.setFixedWidth(1)
            f.setStyleSheet("background: #dde1e7;")
            return f

        kol_bugun, self._ut_b, self._uu_b, self._un_b = uyum_kolon("Bugün",    "#3b9ddd")
        kol_hafta,  self._ut_h, self._uu_h, self._un_h = uyum_kolon("Bu Hafta", "#9b59b6")
        kol_ay,     self._ut_a, self._uu_a, self._un_a = uyum_kolon("Bu Ay",    "#e67e22")

        ub_lay.addWidget(kol_bugun, 1)
        ub_lay.addWidget(vsep())
        ub_lay.addWidget(kol_hafta, 1)
        ub_lay.addWidget(vsep())
        ub_lay.addWidget(kol_ay, 1)
        uyum_lay.addWidget(uyum_body)
        scroll_lay.addWidget(uyum_frame)

        # ── Hızlı Sorgu ──
        sorgu_frame = QFrame()
        sorgu_frame.setObjectName("card")
        sorgu_lay = QVBoxLayout(sorgu_frame)
        sorgu_lay.setContentsMargins(0, 0, 0, 0)
        sorgu_lay.setSpacing(0)

        hdr = QFrame()
        hdr.setFixedHeight(50)
        hdr.setStyleSheet("QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(18, 0, 18, 0)
        hdr_lbl = QLabel("Bugün Hızlı Sorgu")
        hdr_lbl.setStyleSheet("font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;")
        self.tarih_lbl = QLabel(date.today().strftime("%d.%m.%Y"))
        self.tarih_lbl.setStyleSheet("color: #888; font-size: 12px; background: transparent;")
        hdr_lay.addWidget(hdr_lbl)
        hdr_lay.addStretch()
        hdr_lay.addWidget(self.tarih_lbl)
        sorgu_lay.addWidget(hdr)

        body = QFrame()
        body.setStyleSheet("QFrame { background: white; border: none; }")
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(18, 16, 18, 16)
        body_lay.setSpacing(12)

        def field(label, widget):
            w = QWidget()
            w.setStyleSheet("background: transparent;")
            l = QVBoxLayout(w)
            l.setContentsMargins(0, 0, 0, 0)
            l.setSpacing(4)
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #666; background: transparent;")
            l.addWidget(lbl)
            l.addWidget(widget)
            return w

        self.inp_bas = QTimeEdit(QTime(8, 0))
        self.inp_bas.setDisplayFormat("HH:mm")
        self.inp_bas.setFixedWidth(90)
        self.inp_bas.setFixedHeight(34)

        self.inp_bit = QTimeEdit(QTime(9, 0))
        self.inp_bit.setDisplayFormat("HH:mm")
        self.inp_bit.setFixedWidth(90)
        self.inp_bit.setFixedHeight(34)

        btn_sorgu = QPushButton("Sorgula")
        btn_sorgu.setFixedHeight(34)
        btn_sorgu.setFixedWidth(100)
        btn_sorgu.clicked.connect(self._sorgu)

        body_lay.addWidget(field("Başlangıç Saati", self.inp_bas))
        body_lay.addWidget(field("Bitiş Saati", self.inp_bit))
        body_lay.addWidget(btn_sorgu, 0, Qt.AlignmentFlag.AlignBottom)
        body_lay.addStretch()
        sorgu_lay.addWidget(body)
        scroll_lay.addWidget(sorgu_frame)

        # ── Sonuç Tablosu ──
        self.sonuc_frame = QFrame()
        self.sonuc_frame.setObjectName("card")
        self.sonuc_frame.hide()
        sonuc_lay = QVBoxLayout(self.sonuc_frame)
        sonuc_lay.setContentsMargins(0, 0, 0, 0)
        sonuc_lay.setSpacing(0)

        self.sonuc_hdr = QFrame()
        self.sonuc_hdr.setFixedHeight(46)
        self.sonuc_hdr.setStyleSheet("QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }")
        sh_lay = QHBoxLayout(self.sonuc_hdr)
        sh_lay.setContentsMargins(18, 0, 18, 0)
        self.sonuc_lbl = QLabel("Sonuç")
        self.sonuc_lbl.setStyleSheet("font-weight: 700; font-size: 13px; color: #1a1a2e; background: transparent;")
        sh_lay.addWidget(self.sonuc_lbl)
        sonuc_lay.addWidget(self.sonuc_hdr)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(4)
        self.tablo.setHorizontalHeaderLabels(["Ad Soyad", "TC No", "Cihaz", "Durum"])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setMinimumHeight(200)
        sonuc_lay.addWidget(self.tablo)
        scroll_lay.addWidget(self.sonuc_frame)
        scroll_lay.addStretch()

    def refresh(self):
        today = date.today()
        week_start  = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        s = get_session()
        try:
            toplam = s.query(Kisi).count()
            parmak = s.query(Kisi).filter_by(parmak_izi_kayitli=True).count()
            bugun_kural = s.query(Kural).filter_by(tarih=today).count()
            okuma = s.query(Okuma).count()

            t_b, u_b, n_b = _uyum_istatistik(s, today,       today)
            t_h, u_h, n_h = _uyum_istatistik(s, week_start,  today)
            t_a, u_a, n_a = _uyum_istatistik(s, month_start, today)
        finally:
            s.close()

        # Kartları yenile
        def set_val(card, v):
            for lbl in card.findChildren(QLabel):
                if lbl.styleSheet() and "34px" in lbl.styleSheet():
                    lbl.setText(str(v))
                    break

        set_val(self.card_toplam, toplam)
        set_val(self.card_parmak, parmak)
        set_val(self.card_bugun,  bugun_kural)
        set_val(self.card_okuma,  okuma)

        # Uyum istatistiklerini güncelle
        for t_lbl, u_lbl, n_lbl, (t, u, n) in (
            (self._ut_b, self._uu_b, self._un_b, (t_b, u_b, n_b)),
            (self._ut_h, self._uu_h, self._un_h, (t_h, u_h, n_h)),
            (self._ut_a, self._uu_a, self._un_a, (t_a, u_a, n_a)),
        ):
            t_lbl.setText(f"{t} kural")
            u_lbl.setText(f"✔  {u} uydu")
            n_lbl.setText(f"✘  {n} uymadı")

    def _sorgu(self):
        from datetime import datetime, timedelta
        bas = self.inp_bas.time().toPyTime()
        bit = self.inp_bit.time().toPyTime()
        bugun = date.today()

        s = get_session()
        try:
            kurallar = s.query(Kural).filter_by(tarih=bugun).all()
            bas_dt = datetime.combine(bugun, bas)
            bit_dt = datetime.combine(bugun, bit)

            rows = []
            for k in kurallar:
                kisi = s.get(Kisi, k.dosya.kisi_id)
                okuma = (s.query(Okuma)
                         .filter(Okuma.kisi_id == kisi.id,
                                 Okuma.okuma_zamani >= bas_dt,
                                 Okuma.okuma_zamani <= bit_dt,
                                 Okuma.durum == "basarili")
                         .first())
                rows.append((kisi, okuma))
        finally:
            s.close()

        self.tablo.setRowCount(len(rows))
        okuyan = 0
        for i, (kisi, okuma) in enumerate(rows):
            self.tablo.setItem(i, 0, QTableWidgetItem(f"{kisi.ad} {kisi.soyad}"))
            self.tablo.setItem(i, 1, QTableWidgetItem(kisi.tc_no))
            self.tablo.setItem(i, 2, QTableWidgetItem(kisi.cihaz_id))

            if okuma:
                okuyan += 1
                durum = QTableWidgetItem(f"✔ {okuma.okuma_zamani.strftime('%H:%M:%S')}")
                durum.setForeground(QColor("#27ae60"))
            else:
                durum = QTableWidgetItem("✘ Okutmadı")
                durum.setForeground(QColor("#e74c3c"))
            self.tablo.setItem(i, 3, durum)

        self.sonuc_lbl.setText(
            f"Bugün {bas.strftime('%H:%M')}–{bit.strftime('%H:%M')}  |  "
            f"Toplam: {len(rows)}  ✔ Okudu: {okuyan}  ✘ Okumadı: {len(rows)-okuyan}"
        )
        self.sonuc_frame.show()
