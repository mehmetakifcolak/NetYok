from datetime import datetime, date
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QDateEdit, QTimeEdit, QFileDialog, QMessageBox,
    QLineEdit, QComboBox
)
from PyQt6.QtCore import Qt, QDate, QTime, QThread, pyqtSignal
from PyQt6.QtGui import QColor
from database import get_session, Kisi, Dosya, Kural, Okuma


def _rapor_verisi(dosya_no=None, tarih=None, bas_saat=None, bit_saat=None):
    """
    dosya_no verilirse: o numaralı dosyanın kurallarındaki kişileri,
                        her kuralın kendi tarih/saat aralığını kullanarak sorgular.
    tarih/bas/bit verilirse: belirtilen tarihteki tüm kuralları sorgular.
    İkisi birden verilebilir (dosya_no + tarih filtresi).
    """
    s = get_session()
    try:
        q = s.query(Kural).join(Dosya)
        if dosya_no:
            q = q.filter(Dosya.dosya_no == dosya_no)
        if tarih:
            q = q.filter(Kural.tarih == tarih)
        kurallar = q.order_by(Dosya.dosya_no, Kural.tarih).all()

        okuyanlar, okutmayanlar = [], []
        for k in kurallar:
            dosya = k.dosya
            kisi = s.get(Kisi, dosya.kisi_id)
            if not kisi:
                continue

            _bas   = bas_saat or k.baslangic_saati
            _bit   = bit_saat or k.bitis_saati
            _tarih = tarih or k.tarih

            bas_dt = datetime.combine(_tarih, _bas)
            bit_dt = datetime.combine(_tarih, _bit)

            okuma = (s.query(Okuma)
                     .filter(Okuma.kisi_id == kisi.id,
                             Okuma.okuma_zamani >= bas_dt,
                             Okuma.okuma_zamani <= bit_dt,
                             Okuma.durum == "basarili")
                     .first())
            item = {"kisi": kisi, "dosya": dosya, "kural": k, "okuma": okuma}
            (okuyanlar if okuma else okutmayanlar).append(item)

        return okuyanlar, okutmayanlar
    finally:
        s.close()


def _dosya_no_listesi():
    """Veritabanındaki benzersiz dosya numaralarını döner."""
    s = get_session()
    try:
        rows = s.query(Dosya.dosya_no).distinct().order_by(Dosya.dosya_no).all()
        return [r[0] for r in rows]
    finally:
        s.close()


class RaporlarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        # ── Filtre Kartı ──
        filtre = QFrame()
        filtre.setObjectName("card")
        f_lay = QVBoxLayout(filtre)
        f_lay.setContentsMargins(0, 0, 0, 0)
        f_lay.setSpacing(0)

        hdr = QFrame()
        hdr.setFixedHeight(50)
        hdr.setStyleSheet("QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(18, 0, 18, 0)
        lbl_hdr = QLabel("Rapor Filtresi")
        lbl_hdr.setStyleSheet("font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;")
        hdr_lay.addWidget(lbl_hdr)
        f_lay.addWidget(hdr)

        body = QFrame()
        body.setStyleSheet("QFrame { background: white; border: none; }")
        b_lay = QVBoxLayout(body)
        b_lay.setContentsMargins(18, 16, 18, 20)
        b_lay.setSpacing(14)

        def field(label, widget):
            w = QWidget()
            w.setStyleSheet("background: transparent;")
            l = QVBoxLayout(w)
            l.setContentsMargins(0, 0, 0, 0)
            l.setSpacing(4)
            lb = QLabel(label)
            lb.setStyleSheet("font-size: 11px; font-weight: 600; color: #666; background: transparent;")
            l.addWidget(lb)
            l.addWidget(widget)
            return w

        # ── Satır 1: Dosya No ──
        satir1 = QHBoxLayout()
        satir1.setSpacing(12)

        self.inp_dosya_no = QLineEdit()
        self.inp_dosya_no.setFixedHeight(34)
        self.inp_dosya_no.setFixedWidth(200)
        self.inp_dosya_no.setPlaceholderText("Boş bırakılırsa tüm dosyalar")
        self.inp_dosya_no.textChanged.connect(self._dosya_no_degisti)

        self.combo_dosya = QComboBox()
        self.combo_dosya.setFixedHeight(34)
        self.combo_dosya.setFixedWidth(200)
        self.combo_dosya.addItem("— Listeden seç —")
        self.combo_dosya.currentIndexChanged.connect(self._combo_secildi)

        satir1.addWidget(field("Dosya Numarası", self.inp_dosya_no))
        satir1.addWidget(field("Kayıtlı Dosyalar", self.combo_dosya))
        satir1.addStretch()
        b_lay.addLayout(satir1)

        # Ayırıcı
        ayrac = QFrame()
        ayrac.setFixedHeight(1)
        ayrac.setStyleSheet("QFrame { background: #eef0f4; border: none; }")
        b_lay.addWidget(ayrac)

        # ── Satır 2: Tarih + Saat + Butonlar ──
        satir2 = QHBoxLayout()
        satir2.setSpacing(12)

        self.chk_tarih_lbl = QLabel("Tarih")
        self.chk_tarih_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #666; background: transparent;"
        )

        self.inp_tarih = QDateEdit(QDate.currentDate())
        self.inp_tarih.setCalendarPopup(True)
        self.inp_tarih.setDisplayFormat("dd.MM.yyyy")
        self.inp_tarih.setFixedHeight(34)
        self.inp_tarih.setFixedWidth(130)

        self.inp_bas = QTimeEdit(QTime(8, 0))
        self.inp_bas.setDisplayFormat("HH:mm")
        self.inp_bas.setFixedHeight(34)
        self.inp_bas.setFixedWidth(90)

        self.inp_bit = QTimeEdit(QTime(9, 0))
        self.inp_bit.setDisplayFormat("HH:mm")
        self.inp_bit.setFixedHeight(34)
        self.inp_bit.setFixedWidth(90)

        self.lbl_saat_hint = QLabel(
            "Dosya numarası girildiğinde tarih ve saat aralığı dosyadan otomatik alınır."
        )
        self.lbl_saat_hint.setStyleSheet("font-size: 11px; color: #999; background: transparent;")

        satir2.addWidget(field("Tarih", self.inp_tarih))
        satir2.addWidget(field("Baslangic", self.inp_bas))
        satir2.addWidget(field("Bitis", self.inp_bit))
        satir2.addStretch()
        b_lay.addLayout(satir2)
        b_lay.addWidget(self.lbl_saat_hint)

        # ── Satır 3: Butonlar ──
        btn_satir = QHBoxLayout()
        btn_satir.setSpacing(10)

        btn_sorgula = QPushButton("Sorgula")
        btn_sorgula.setFixedHeight(34)
        btn_sorgula.setFixedWidth(100)
        btn_sorgula.clicked.connect(self._sorgula)

        self.btn_pdf = QPushButton("PDF Indir")
        self.btn_pdf.setObjectName("btn_danger")
        self.btn_pdf.setFixedHeight(34)
        self.btn_pdf.setFixedWidth(100)
        self.btn_pdf.setEnabled(False)
        self.btn_pdf.clicked.connect(self._pdf)

        self.btn_excel = QPushButton("Excel Indir")
        self.btn_excel.setObjectName("btn_success")
        self.btn_excel.setFixedHeight(34)
        self.btn_excel.setFixedWidth(110)
        self.btn_excel.setEnabled(False)
        self.btn_excel.clicked.connect(self._excel)

        btn_satir.addWidget(btn_sorgula)
        btn_satir.addSpacing(16)
        btn_satir.addWidget(self.btn_pdf)
        btn_satir.addWidget(self.btn_excel)
        btn_satir.addStretch()
        b_lay.addLayout(btn_satir)
        f_lay.addWidget(body)
        root.addWidget(filtre)

        # ── Özet Kartları ──
        self.ozet_frame = QFrame()
        self.ozet_frame.hide()
        oz_lay = QHBoxLayout(self.ozet_frame)
        oz_lay.setContentsMargins(0, 0, 0, 0)
        oz_lay.setSpacing(12)

        def ozet_kart(renk, label):
            f = QFrame()
            f.setStyleSheet(f"background:{renk}; border-radius:10px;")
            l = QVBoxLayout(f)
            l.setContentsMargins(18, 14, 18, 14)
            val = QLabel("0")
            val.setStyleSheet("font-size:28px; font-weight:700; color:white;")
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size:12px; color:rgba(255,255,255,.85);")
            l.addWidget(val)
            l.addWidget(lbl)
            return f, val

        self.kart_toplam, self.lbl_toplam = ozet_kart("#2c3e50", "Toplam Programlı")
        self.kart_okuyan, self.lbl_okuyan = ozet_kart("#27ae60", "Parmak İzi Okudu")
        self.kart_okutmayan, self.lbl_okutmayan = ozet_kart("#e74c3c", "Parmak İzi Okutmadı")

        oz_lay.addWidget(self.kart_toplam)
        oz_lay.addWidget(self.kart_okuyan)
        oz_lay.addWidget(self.kart_okutmayan)
        root.addWidget(self.ozet_frame)

        # ── Tablolar ──
        self.tablo_frame = QFrame()
        self.tablo_frame.hide()
        t_lay = QVBoxLayout(self.tablo_frame)
        t_lay.setContentsMargins(0, 0, 0, 0)
        t_lay.setSpacing(14)

        # Okuyanlar
        self.okuyan_card = self._tablo_kart("✔  Parmak İzi Okuyanlar", "#27ae60")
        self.okuyan_tablo = self.okuyan_card[1]
        t_lay.addWidget(self.okuyan_card[0])

        # Okutmayanlar
        self.okutmayan_card = self._tablo_kart("✘  Parmak İzi Okutmayanlar", "#e74c3c")
        self.okutmayan_tablo = self.okutmayan_card[1]
        t_lay.addWidget(self.okutmayan_card[0])

        root.addWidget(self.tablo_frame)
        root.addStretch()

        self._rapor_data = None

    def _tablo_kart(self, baslik, renk):
        frame = QFrame()
        frame.setObjectName("card")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        hdr = QFrame()
        hdr.setFixedHeight(46)
        hdr.setStyleSheet(f"QFrame {{ background: {renk}; border: none; border-radius: 10px 10px 0 0; }}")
        h_lay = QHBoxLayout(hdr)
        h_lay.setContentsMargins(18, 0, 18, 0)
        lbl = QLabel(baslik)
        lbl.setStyleSheet("color: white; font-weight: 600; font-size: 13px; background: transparent;")
        self._say_lbl = QLabel("0 kayıt")
        self._say_lbl.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 11px; background: transparent;")
        h_lay.addWidget(lbl)
        h_lay.addStretch()

        tablo = QTableWidget()
        tablo.setColumnCount(5)
        tablo.setHorizontalHeaderLabels(["Ad Soyad", "TC No", "Dosya No", "Tarih / Saat", "Okuma Saati"])
        tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        tablo.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tablo.verticalHeader().setVisible(False)
        tablo.setShowGrid(False)
        tablo.setMaximumHeight(250)

        lay.addWidget(hdr)
        lay.addWidget(tablo)
        return frame, tablo

    # ─────────── Dosya No combo yardımcıları ───────────

    def refresh(self):
        """Sayfa açıldığında dosya no listesini güncelle."""
        self.combo_dosya.blockSignals(True)
        self.combo_dosya.clear()
        self.combo_dosya.addItem("— Listeden seç —")
        for no in _dosya_no_listesi():
            self.combo_dosya.addItem(no)
        self.combo_dosya.blockSignals(False)

    def _combo_secildi(self, idx):
        if idx <= 0:
            return
        no = self.combo_dosya.currentText()
        self.inp_dosya_no.blockSignals(True)
        self.inp_dosya_no.setText(no)
        self.inp_dosya_no.blockSignals(False)

    def _dosya_no_degisti(self, text):
        """Dosya no girilince combo'yu senkronize et."""
        self.combo_dosya.blockSignals(True)
        idx = self.combo_dosya.findText(text)
        self.combo_dosya.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_dosya.blockSignals(False)

    # ─────────── Sorgula ───────────

    def _sorgula(self):
        dosya_no = self.inp_dosya_no.text().strip() or None
        tarih    = self.inp_tarih.date().toPyDate()
        bas      = self.inp_bas.time().toPyTime()
        bit      = self.inp_bit.time().toPyTime()

        # Dosya no yoksa manuel saat aralığı zorunlu
        if not dosya_no and bas >= bit:
            QMessageBox.warning(self, "Uyarı", "Başlangıç saati bitiş saatinden önce olmalıdır.")
            return

        # Dosya no varken tarih/saat alanları opsiyonel — None gönder ki
        # her dosyanın kendi tarih/saati kullanılsın
        if dosya_no:
            okuyanlar, okutmayanlar = _rapor_verisi(dosya_no=dosya_no)
        else:
            okuyanlar, okutmayanlar = _rapor_verisi(tarih=tarih, bas_saat=bas, bit_saat=bit)

        toplam = len(okuyanlar) + len(okutmayanlar)
        self.lbl_toplam.setText(str(toplam))
        self.lbl_okuyan.setText(str(len(okuyanlar)))
        self.lbl_okutmayan.setText(str(len(okutmayanlar)))
        self.ozet_frame.show()

        self._doldur(self.okuyan_tablo, okuyanlar, show_okuma=True)
        self._doldur(self.okutmayan_tablo, okutmayanlar, show_okuma=False)
        self.tablo_frame.show()

        self._rapor_data = (dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar)
        self.btn_pdf.setEnabled(True)
        self.btn_excel.setEnabled(True)

    def _doldur(self, tablo, rows, show_okuma):
        tablo.setRowCount(len(rows))
        for i, item in enumerate(rows):
            k = item["kisi"]
            d = item["dosya"]
            tablo.setItem(i, 0, QTableWidgetItem(f"{k.ad} {k.soyad}"))
            tablo.setItem(i, 1, QTableWidgetItem(k.tc_no))
            k_obj = item["kural"]
            tablo.setItem(i, 2, QTableWidgetItem(d.dosya_no))
            tablo.setItem(i, 3, QTableWidgetItem(
                f"{k_obj.tarih.strftime('%d.%m.%Y')}  "
                f"{k_obj.baslangic_saati.strftime('%H:%M')}–{k_obj.bitis_saati.strftime('%H:%M')}"
            ))
            if show_okuma and item["okuma"]:
                ok_item = QTableWidgetItem(item["okuma"].okuma_zamani.strftime("%H:%M:%S"))
                ok_item.setForeground(QColor("#27ae60"))
                tablo.setItem(i, 4, ok_item)
            else:
                tablo.setItem(i, 4, QTableWidgetItem("—"))
            tablo.setRowHeight(i, 38)

    # ─────────── PDF / Excel ───────────

    def _pdf(self):
        if not self._rapor_data:
            return
        dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar = self._rapor_data
        isim = dosya_no or tarih.strftime("%Y%m%d")
        path, _ = QFileDialog.getSaveFileName(
            self, "PDF Kaydet", f"rapor_{isim}.pdf", "PDF Dosyası (*.pdf)"
        )
        if not path:
            return
        try:
            from rapor import pdf_raporu_olustur
            veri = self._veri_dict(dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar)
            with open(path, "wb") as f:
                f.write(pdf_raporu_olustur(veri))
            QMessageBox.information(self, "Kaydedildi", f"PDF kaydedildi:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def _excel(self):
        if not self._rapor_data:
            return
        dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar = self._rapor_data
        isim = dosya_no or tarih.strftime("%Y%m%d")
        path, _ = QFileDialog.getSaveFileName(
            self, "Excel Kaydet", f"rapor_{isim}.xlsx", "Excel Dosyası (*.xlsx)"
        )
        if not path:
            return
        try:
            from rapor import excel_raporu_olustur
            veri = self._veri_dict(dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar)
            with open(path, "wb") as f:
                f.write(excel_raporu_olustur(veri))
            QMessageBox.information(self, "Kaydedildi", f"Excel kaydedildi:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def _veri_dict(self, dosya_no, tarih, bas, bit, okuyanlar, okutmayanlar):
        def kisi_d(k):
            return {"tam_ad": f"{k.ad} {k.soyad}", "tc_no": k.tc_no, "cihaz_id": k.cihaz_id}

        def prog_d(x):
            k = x["kural"]
            return {
                "baslangic_saati": k.baslangic_saati.strftime("%H:%M"),
                "bitis_saati":     k.bitis_saati.strftime("%H:%M"),
            }

        baslik = dosya_no or (tarih.strftime("%d.%m.%Y") if tarih else "—")
        return {
            "tarih":            baslik,
            "baslangic_saati":  bas.strftime("%H:%M") if bas else "—",
            "bitis_saati":      bit.strftime("%H:%M") if bit else "—",
            "toplam":           len(okuyanlar) + len(okutmayanlar),
            "okuyan_sayisi":    len(okuyanlar),
            "okutmayan_sayisi": len(okutmayanlar),
            "okuyanlar": [
                {"kisi": kisi_d(x["kisi"]), "prog": prog_d(x),
                 "okuma_zamani": x["okuma"].okuma_zamani.strftime("%H:%M:%S")}
                for x in okuyanlar
            ],
            "okutmayanlar": [
                {"kisi": kisi_d(x["kisi"]), "prog": prog_d(x),
                 "okuma_zamani": None}
                for x in okutmayanlar
            ],
        }
