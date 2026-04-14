from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QMessageBox,
)
from PyQt6.QtCore import Qt
from database import get_session, Kisi
from ui.utils import _bg, _btn, _sep


class KisiDialog(QDialog):
    def __init__(self, parent=None, kisi_id=None):
        super().__init__(parent)
        self.kisi_id = kisi_id
        self.setWindowTitle("Kişi Düzenle" if kisi_id else "Yeni Kişi Ekle")
        self.setFixedWidth(420)
        self.setModal(True)
        self._build_ui()
        if kisi_id:
            self._load(kisi_id)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Başlık
        from PyQt6.QtWidgets import QWidget
        header = QWidget()
        _bg(header, "#1e2a38")
        header.setFixedHeight(62)
        h_lay = QVBoxLayout(header)
        h_lay.setContentsMargins(22, 0, 22, 0)
        title = QLabel("Kişi Düzenle" if self.kisi_id else "Yeni Kişi Ekle")
        title.setStyleSheet(
            "QLabel { color:white; font-size:15px; font-weight:700; background:transparent; }"
        )
        h_lay.addWidget(title)
        root.addWidget(header)

        # Form gövdesi
        from PyQt6.QtWidgets import QWidget as W
        body = W()
        _bg(body, "#f5f7fa")
        form_lay = QFormLayout(body)
        form_lay.setContentsMargins(24, 22, 24, 18)
        form_lay.setSpacing(14)
        form_lay.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.inp_ad = QLineEdit()
        self.inp_ad.setFixedHeight(34)
        self.inp_ad.setPlaceholderText("Adı giriniz")

        self.inp_soyad = QLineEdit()
        self.inp_soyad.setFixedHeight(34)
        self.inp_soyad.setPlaceholderText("Soyadı giriniz")

        self.inp_tc = QLineEdit()
        self.inp_tc.setFixedHeight(34)
        self.inp_tc.setPlaceholderText("11 haneli TC kimlik numarası")
        self.inp_tc.setMaxLength(11)

        self.inp_cihaz = QLineEdit()
        self.inp_cihaz.setFixedHeight(34)
        self.inp_cihaz.setPlaceholderText("Örn: CIHAZ-001")

        def lbl(text):
            l = QLabel(text)
            l.setStyleSheet(
                "QLabel { font-weight:600; font-size:12px; color:#444; background:transparent; }"
            )
            return l

        form_lay.addRow(lbl("Ad *"),           self.inp_ad)
        form_lay.addRow(lbl("Soyad *"),        self.inp_soyad)
        form_lay.addRow(lbl("TC Kimlik No *"), self.inp_tc)
        form_lay.addRow(lbl("Cihaz ID *"),     self.inp_cihaz)

        hint = QLabel("* TC Kimlik No, parmak izi cihazında kullanıcı ID olarak kullanılır.")
        hint.setStyleSheet("QLabel { color:#888; font-size:11px; background:transparent; }")
        hint.setWordWrap(True)
        form_lay.addRow("", hint)
        root.addWidget(body)

        # Buton çubuğu
        from PyQt6.QtWidgets import QWidget as BW
        btn_bar = BW()
        _bg(btn_bar, "#ffffff")
        btn_bar.setFixedHeight(56)
        bl = QHBoxLayout(btn_bar)
        bl.setContentsMargins(24, 0, 24, 0)
        bl.setSpacing(10)
        bl.addStretch()

        btn_iptal = _btn("İptal", "#64748b", "#536070", "#445060", w=90)
        btn_iptal.clicked.connect(self.reject)

        self.btn_kaydet = _btn(
            "Kaydet" if not self.kisi_id else "Güncelle",
            "#3b8de0", "#2e7bcf", "#2568b5", w=110
        )
        self.btn_kaydet.clicked.connect(self._kaydet)

        bl.addWidget(btn_iptal)
        bl.addWidget(self.btn_kaydet)

        root.addWidget(_sep())
        root.addWidget(btn_bar)

    def _load(self, kisi_id):
        s = get_session()
        kisi = s.get(Kisi, kisi_id)
        s.close()
        if kisi:
            self.inp_ad.setText(kisi.ad)
            self.inp_soyad.setText(kisi.soyad)
            self.inp_tc.setText(kisi.tc_no)
            self.inp_cihaz.setText(kisi.cihaz_id)

    def _kaydet(self):
        ad    = self.inp_ad.text().strip()
        soyad = self.inp_soyad.text().strip()
        tc    = self.inp_tc.text().strip()
        cihaz = self.inp_cihaz.text().strip()

        if not all([ad, soyad, tc, cihaz]):
            QMessageBox.warning(self, "Uyarı", "Tüm alanlar zorunludur.")
            return
        if len(tc) != 11 or not tc.isdigit():
            QMessageBox.warning(self, "Uyarı",
                "TC Kimlik No 11 haneli rakamdan oluşmalıdır.")
            return

        s = get_session()
        try:
            mevcut = s.query(Kisi).filter_by(tc_no=tc).first()
            if mevcut and (not self.kisi_id or mevcut.id != self.kisi_id):
                QMessageBox.warning(self, "Uyarı", "Bu TC Kimlik No zaten kayıtlı.")
                return
            if self.kisi_id:
                kisi = s.get(Kisi, self.kisi_id)
                kisi.ad = ad; kisi.soyad = soyad
                kisi.tc_no = tc; kisi.cihaz_id = cihaz
            else:
                s.add(Kisi(ad=ad, soyad=soyad, tc_no=tc, cihaz_id=cihaz))
            s.commit()
            self.accept()
        finally:
            s.close()
