from datetime import date, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QDateEdit, QComboBox, QLineEdit, QSizePolicy
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor

from database import get_session, Okuma, Kisi, CihazAyar
from ui.utils import _bg, _btn


class OkumalarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        # ── Filtre Kartı ──
        filtre_kart = QFrame()
        filtre_kart.setObjectName("card")
        fk_lay = QVBoxLayout(filtre_kart)
        fk_lay.setContentsMargins(0, 0, 0, 0)
        fk_lay.setSpacing(0)

        fk_hdr = QFrame()
        fk_hdr.setFixedHeight(50)
        fk_hdr.setStyleSheet(
            "QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }"
        )
        fkh_lay = QHBoxLayout(fk_hdr)
        fkh_lay.setContentsMargins(18, 0, 18, 0)
        fkh_lbl = QLabel("Filtrele")
        fkh_lbl.setStyleSheet(
            "font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;"
        )
        fkh_lay.addWidget(fkh_lbl)
        fk_lay.addWidget(fk_hdr)

        fk_body = QFrame()
        _bg(fk_body, "#ffffff")
        fb_lay = QHBoxLayout(fk_body)
        fb_lay.setContentsMargins(18, 14, 18, 14)
        fb_lay.setSpacing(14)

        def field(label_text, widget):
            w = QWidget()
            _bg(w, "#ffffff")
            wl = QVBoxLayout(w)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setSpacing(4)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(
                "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
            )
            wl.addWidget(lbl)
            wl.addWidget(widget)
            wl.addStretch()
            return w

        today = date.today()

        self.inp_bas_tarih = QDateEdit(QDate(today.year, today.month, 1))
        self.inp_bas_tarih.setDisplayFormat("dd.MM.yyyy")
        self.inp_bas_tarih.setFixedWidth(120)
        self.inp_bas_tarih.setFixedHeight(34)
        self.inp_bas_tarih.setCalendarPopup(True)

        self.inp_bit_tarih = QDateEdit(QDate(today.year, today.month, today.day))
        self.inp_bit_tarih.setDisplayFormat("dd.MM.yyyy")
        self.inp_bit_tarih.setFixedWidth(120)
        self.inp_bit_tarih.setFixedHeight(34)
        self.inp_bit_tarih.setCalendarPopup(True)

        self.cmb_cihaz = QComboBox()
        self.cmb_cihaz.setFixedWidth(180)
        self.cmb_cihaz.setFixedHeight(34)
        self.cmb_cihaz.addItem("Tüm Cihazlar", None)

        self.cmb_durum = QComboBox()
        self.cmb_durum.setFixedWidth(130)
        self.cmb_durum.setFixedHeight(34)
        self.cmb_durum.addItem("Tüm Durumlar", None)
        self.cmb_durum.addItem("Başarılı", "basarili")
        self.cmb_durum.addItem("Başarısız", "basarisiz")

        self.inp_ara = QLineEdit()
        self.inp_ara.setPlaceholderText("Ad / TC No ile ara…")
        self.inp_ara.setFixedHeight(34)
        self.inp_ara.setFixedWidth(200)

        btn_filtrele = _btn("Filtrele", "#3b8de0", "#2e7bcf", "#2568b5", w=90)
        btn_filtrele.clicked.connect(self.refresh)

        btn_bugun = _btn("Bugün", "#64748b", "#536070", "#445060", w=70)
        btn_bugun.clicked.connect(self._bugun_sec)

        btn_hafta = _btn("Bu Hafta", "#64748b", "#536070", "#445060", w=80)
        btn_hafta.clicked.connect(self._hafta_sec)

        fb_lay.addWidget(field("Başlangıç Tarihi", self.inp_bas_tarih))
        fb_lay.addWidget(field("Bitiş Tarihi", self.inp_bit_tarih))
        fb_lay.addWidget(field("Cihaz", self.cmb_cihaz))
        fb_lay.addWidget(field("Durum", self.cmb_durum))
        fb_lay.addWidget(field("Arama", self.inp_ara))

        fb_lay.addWidget(btn_bugun,    0, Qt.AlignmentFlag.AlignBottom)
        fb_lay.addWidget(btn_hafta,    0, Qt.AlignmentFlag.AlignBottom)
        fb_lay.addWidget(btn_filtrele, 0, Qt.AlignmentFlag.AlignBottom)
        fb_lay.addStretch()

        fk_lay.addWidget(fk_body)
        root.addWidget(filtre_kart)

        # ── Özet Satırı ──
        ozet_lay = QHBoxLayout()
        ozet_lay.setSpacing(12)

        self._lbl_toplam  = self._ozet_kart("Toplam Kayıt",    "—", "#3b9ddd")
        self._lbl_basarili = self._ozet_kart("Başarılı",        "—", "#27ae60")
        self._lbl_basarisiz = self._ozet_kart("Başarısız",      "—", "#e74c3c")
        self._lbl_kisi     = self._ozet_kart("Farklı Kişi",     "—", "#9b59b6")

        for w in (self._lbl_toplam, self._lbl_basarili,
                  self._lbl_basarisiz, self._lbl_kisi):
            ozet_lay.addWidget(w[0])
        root.addLayout(ozet_lay)

        # ── Tablo Kartı ──
        tablo_kart = QFrame()
        tablo_kart.setObjectName("card")
        tk_lay = QVBoxLayout(tablo_kart)
        tk_lay.setContentsMargins(0, 0, 0, 0)
        tk_lay.setSpacing(0)

        tk_hdr = QFrame()
        tk_hdr.setFixedHeight(50)
        tk_hdr.setStyleSheet(
            "QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }"
        )
        tkh_lay = QHBoxLayout(tk_hdr)
        tkh_lay.setContentsMargins(18, 0, 18, 0)
        self._tablo_lbl = QLabel("Okuma Kayıtları")
        self._tablo_lbl.setStyleSheet(
            "font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;"
        )
        tkh_lay.addWidget(self._tablo_lbl)
        tk_lay.addWidget(tk_hdr)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(6)
        self.tablo.setHorizontalHeaderLabels(
            ["Ad Soyad", "TC No", "Cihaz ID", "Tarih", "Saat", "Durum"]
        )
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setShowGrid(False)
        self.tablo.setAlternatingRowColors(True)
        tk_lay.addWidget(self.tablo)

        root.addWidget(tablo_kart)

    # ── Özet kart yardımcısı ──
    def _ozet_kart(self, etiket: str, deger: str, renk: str):
        frame = QFrame()
        frame.setObjectName("card")
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        frame.setStyleSheet(f"""
            QFrame#card {{
                background: white;
                border-radius: 8px;
                border-left: 4px solid {renk};
            }}
        """)
        fl = QHBoxLayout(frame)
        fl.setContentsMargins(14, 12, 14, 12)
        fl.setSpacing(10)

        sol = QVBoxLayout()
        sol.setSpacing(2)
        val_lbl = QLabel(deger)
        val_lbl.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {renk};")
        et_lbl  = QLabel(etiket)
        et_lbl.setStyleSheet("font-size: 11px; color: #888;")
        sol.addWidget(val_lbl)
        sol.addWidget(et_lbl)
        fl.addLayout(sol)
        fl.addStretch()

        return frame, val_lbl

    def _set_ozet(self, toplam, basarili, basarisiz, kisi):
        self._lbl_toplam[1].setText(str(toplam))
        self._lbl_basarili[1].setText(str(basarili))
        self._lbl_basarisiz[1].setText(str(basarisiz))
        self._lbl_kisi[1].setText(str(kisi))

    def _bugun_sec(self):
        today = QDate.currentDate()
        self.inp_bas_tarih.setDate(today)
        self.inp_bit_tarih.setDate(today)
        self.refresh()

    def _hafta_sec(self):
        today = QDate.currentDate()
        pzt = today.addDays(-(today.dayOfWeek() - 1))
        self.inp_bas_tarih.setDate(pzt)
        self.inp_bit_tarih.setDate(today)
        self.refresh()

    def _cihaz_listesini_guncelle(self, s):
        """Cihaz combobox'ını veritabanındaki cihaz_id değerleriyle doldurur."""
        mevcut = self.cmb_cihaz.currentData()

        cihaz_idler = [
            r[0] for r in s.query(Okuma.cihaz_id)
                            .filter(Okuma.cihaz_id.isnot(None))
                            .distinct()
                            .order_by(Okuma.cihaz_id)
                            .all()
        ]

        self.cmb_cihaz.blockSignals(True)
        self.cmb_cihaz.clear()
        self.cmb_cihaz.addItem("Tüm Cihazlar", None)
        for cid in cihaz_idler:
            self.cmb_cihaz.addItem(cid, cid)

        # Önceki seçimi koru
        if mevcut:
            idx = self.cmb_cihaz.findData(mevcut)
            if idx >= 0:
                self.cmb_cihaz.setCurrentIndex(idx)
        self.cmb_cihaz.blockSignals(False)

    def refresh(self):
        bas = self.inp_bas_tarih.date().toPyDate()
        bit = self.inp_bit_tarih.date().toPyDate()
        from datetime import datetime as dt
        bas_dt = dt.combine(bas, dt.min.time())
        bit_dt = dt.combine(bit, dt.max.time().replace(microsecond=0))

        filtre_cihaz = self.cmb_cihaz.currentData()
        filtre_durum = self.cmb_durum.currentData()
        arama        = self.inp_ara.text().strip().lower()

        s = get_session()
        try:
            self._cihaz_listesini_guncelle(s)

            q = (s.query(Okuma, Kisi)
                  .outerjoin(Kisi, Okuma.kisi_id == Kisi.id)
                  .filter(Okuma.okuma_zamani >= bas_dt,
                          Okuma.okuma_zamani <= bit_dt))

            if filtre_cihaz:
                q = q.filter(Okuma.cihaz_id == filtre_cihaz)
            if filtre_durum:
                q = q.filter(Okuma.durum == filtre_durum)

            q = q.order_by(Okuma.okuma_zamani.desc())
            satirlar = q.all()
        finally:
            s.close()

        # Arama filtresi (Python tarafında)
        if arama:
            satirlar = [
                (ok, kisi) for ok, kisi in satirlar
                if kisi and (
                    arama in (kisi.ad + " " + kisi.soyad).lower()
                    or arama in kisi.tc_no.lower()
                )
            ]

        # Özet
        toplam     = len(satirlar)
        basarili   = sum(1 for ok, _ in satirlar if ok.durum == "basarili")
        basarisiz  = toplam - basarili
        kisi_sayisi = len({ok.kisi_id for ok, _ in satirlar if ok.kisi_id})
        self._set_ozet(toplam, basarili, basarisiz, kisi_sayisi)

        # Tablo başlığını güncelle
        self._tablo_lbl.setText(
            f"Okuma Kayıtları  —  "
            f"{bas.strftime('%d.%m.%Y')} / {bit.strftime('%d.%m.%Y')}"
        )

        self.tablo.setRowCount(toplam)
        for i, (ok, kisi) in enumerate(satirlar):
            ad_soyad = f"{kisi.ad} {kisi.soyad}" if kisi else "—"
            tc_no    = kisi.tc_no if kisi else "—"
            cihaz_id = ok.cihaz_id or "—"
            tarih    = ok.okuma_zamani.strftime("%d.%m.%Y")
            saat     = ok.okuma_zamani.strftime("%H:%M:%S")

            self.tablo.setItem(i, 0, QTableWidgetItem(ad_soyad))
            self.tablo.setItem(i, 1, QTableWidgetItem(tc_no))
            self.tablo.setItem(i, 2, QTableWidgetItem(cihaz_id))
            self.tablo.setItem(i, 3, QTableWidgetItem(tarih))
            self.tablo.setItem(i, 4, QTableWidgetItem(saat))

            if ok.durum == "basarili":
                durum_item = QTableWidgetItem("✔ Başarılı")
                durum_item.setForeground(QColor("#27ae60"))
            else:
                durum_item = QTableWidgetItem("✘ Başarısız")
                durum_item.setForeground(QColor("#e74c3c"))
            self.tablo.setItem(i, 5, durum_item)

            self.tablo.setRowHeight(i, 36)
