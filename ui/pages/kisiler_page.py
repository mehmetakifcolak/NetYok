from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QLineEdit, QMessageBox, QDialog, QFrame,
    QPushButton, QDateEdit,
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QFont, QFontDatabase
from database import get_session, Kisi, Dosya, Kural, Okuma

def _mono(size=11):
    f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    f.setPointSize(size)
    return f
from ui.dialogs.kisi_dialog import KisiDialog
from ui.dialogs.dosya_dialog import DosyaDialog
from ui.utils import _bg, _btn, _btn_icon, _sep


# ─────────────────────────────────────────────────────────────

class KisilerPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        main = QHBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # ── Sol: beyaz liste paneli ──
        sol = QWidget()
        _bg(sol, "#ffffff")
        sol_lay = QVBoxLayout(sol)
        sol_lay.setContentsMargins(0, 0, 0, 0)
        sol_lay.setSpacing(0)

        # Toolbar
        tb = QWidget()
        _bg(tb, "#ffffff")
        tb.setFixedHeight(56)
        tb_lay = QHBoxLayout(tb)
        tb_lay.setContentsMargins(18, 0, 18, 0)
        tb_lay.setSpacing(10)

        lbl = QLabel("Kişi Listesi")
        lbl.setStyleSheet(
            "QLabel { font-weight:700; font-size:14px; color:#1a1a2e; background:transparent; }"
        )

        self.inp_ara = QLineEdit()
        self.inp_ara.setPlaceholderText("Ad, soyad veya TC ile ara...")
        self.inp_ara.setFixedWidth(240)
        self.inp_ara.setFixedHeight(34)
        self.inp_ara.textChanged.connect(self._ara)

        btn_ekle = _btn("+ Yeni Kişi", "#3b8de0", "#2e7bcf", "#2568b5", w=110)
        btn_ekle.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ekle.clicked.connect(self._kisi_ekle)

        tb_lay.addWidget(lbl)
        tb_lay.addStretch()
        tb_lay.addWidget(self.inp_ara)
        tb_lay.addWidget(btn_ekle)

        sol_lay.addWidget(tb)
        sol_lay.addWidget(_sep())          # alt kenarlık

        # Tablo
        self.tablo = QTableWidget()
        self.tablo.setColumnCount(6)
        self.tablo.setHorizontalHeaderLabels(
            ["Ad Soyad", "TC No", "Cihaz ID", "Parmak İzi", "Dosya", ""]
        )
        hh = self.tablo.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.tablo.setColumnWidth(5, 130)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setShowGrid(False)
        self.tablo.itemSelectionChanged.connect(self._secim)
        sol_lay.addWidget(self.tablo, 1)

        # Durum çubuğu
        self.status_lbl = QLabel()
        self.status_lbl.setFixedHeight(28)
        self.status_lbl.setStyleSheet(
            "QLabel { color:#888; font-size:11px; padding-left:16px;"
            " background:#f8f9fa; }"
        )
        sol_lay.addWidget(_sep("#f0f0f0"))
        sol_lay.addWidget(self.status_lbl)

        main.addWidget(sol, 1)
        main.addWidget(_sep(vertical=True))    # dikey ayırıcı

        # ── Sağ: Detay Paneli ──
        self.detay_panel = DetayPanel()
        self.detay_panel.setMinimumWidth(320)
        self.detay_panel.setMaximumWidth(400)
        self.detay_panel.on_refresh = self.refresh
        main.addWidget(self.detay_panel)

    # ─── Veri ────────────────────────────────────────────────

    def refresh(self):
        self._yukle(self.inp_ara.text())

    def _yukle(self, filtre=""):
        from sqlalchemy import func, or_
        s = get_session()
        q = s.query(Kisi)
        if filtre:
            f = f"%{filtre}%"
            q = q.filter(or_(
                Kisi.ad.ilike(f), Kisi.soyad.ilike(f),
                Kisi.tc_no.ilike(f), Kisi.cihaz_id.ilike(f)
            ))
        kisiler = q.order_by(Kisi.olusturma_tarihi.desc()).all()
        kisi_ids = [k.id for k in kisiler]
        dosya_sayilari = dict(
            s.query(Dosya.kisi_id, func.count(Dosya.id))
            .filter(Dosya.kisi_id.in_(kisi_ids))
            .group_by(Dosya.kisi_id)
            .all()
        ) if kisi_ids else {}
        s.close()

        self.tablo.setRowCount(len(kisiler))
        for i, k in enumerate(kisiler):
            self.tablo.setItem(i, 0, QTableWidgetItem(f"{k.ad} {k.soyad}"))
            tc = QTableWidgetItem(k.tc_no)
            tc.setFont(_mono())
            self.tablo.setItem(i, 1, tc)
            cihaz_btn = QPushButton(k.cihaz_id)
            cihaz_btn.setFlat(True)
            cihaz_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            cihaz_btn.setStyleSheet(
                "QPushButton { color:#2e7bcf; font-size:12px; font-weight:600;"
                " text-decoration:underline; border:none; background:transparent;"
                " padding:0; text-align:left; }"
                "QPushButton:hover { color:#1a5fa8; }"
            )
            cihaz_btn.clicked.connect(lambda _, kid=k.id: self._okuma_goster(kid))
            self.tablo.setCellWidget(i, 2, cihaz_btn)

            pi = QTableWidgetItem("✔ Kayıtlı" if k.parmak_izi_kayitli else "✘ Kayıtsız")
            pi.setForeground(
                QColor("#27ae60") if k.parmak_izi_kayitli else QColor("#e74c3c")
            )
            self.tablo.setItem(i, 3, pi)
            sayi = dosya_sayilari.get(k.id, 0)
            dosya_item = QTableWidgetItem(f"{sayi} dosya")
            dosya_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tablo.setItem(i, 4, dosya_item)

            cell = QWidget()
            cell_lay = QHBoxLayout(cell)
            cell_lay.setContentsMargins(4, 2, 4, 2)
            cell_lay.setSpacing(4)

            b_duz = _btn("Düzenle", "#f0f6ff", "#dceeff", "#c8e2fa",
                         fg="#2e7bcf", h=26, fs=11, fw=600, radius=5,
                         border="#3b8de0")
            b_duz.clicked.connect(lambda _, kid=k.id: self._kisi_duzenle(kid))

            b_sil = _btn("Sil", "#d94040", "#c13535", "#a82a2a",
                         h=26, fs=11, fw=600, radius=5)
            b_sil.clicked.connect(lambda _, kid=k.id: self._kisi_sil(kid))

            cell_lay.addWidget(b_duz)
            cell_lay.addWidget(b_sil)
            self.tablo.setCellWidget(i, 5, cell)
            self.tablo.setRowHeight(i, 44)
            self.tablo.item(i, 0).setData(Qt.ItemDataRole.UserRole, k.id)

        self.status_lbl.setText(f"  {len(kisiler)} kişi")

    def _ara(self, text):
        self._yukle(text)

    def _secim(self):
        row = self.tablo.currentRow()
        item = self.tablo.item(row, 0)
        if item:
            kid = item.data(Qt.ItemDataRole.UserRole)
            if kid:
                self.detay_panel.goster(kid)

    def _okuma_goster(self, kisi_id):
        KisiOkumalarDialog(self, kisi_id).exec()

    def _kisi_ekle(self):
        if KisiDialog(self).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _kisi_duzenle(self, kisi_id):
        if KisiDialog(self, kisi_id=kisi_id).exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            self.detay_panel.goster(kisi_id)

    def _kisi_sil(self, kisi_id):
        s = get_session()
        kisi = s.get(Kisi, kisi_id)
        isim = f"{kisi.ad} {kisi.soyad}"
        s.close()

        if QMessageBox.question(
            self, "Silme Onayı",
            f"<b>{isim}</b> ve tüm kayıtları silinsin mi?\nBu işlem geri alınamaz.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes:
            s = get_session()
            s.delete(s.get(Kisi, kisi_id))
            s.commit()
            s.close()
            self.detay_panel.temizle()
            self.refresh()


# ─────────────────────────────────────────────────────────────

class DetayPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.on_refresh = None
        self.kisi_id = None
        _bg(self, "#f5f7fa")
        self._build_ui()

    def _build_ui(self):
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(0)

        # Placeholder
        self.placeholder = QLabel("Listeden bir kişi seçin")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setStyleSheet(
            "QLabel { color:#aaa; font-size:13px; background:transparent; }"
        )
        self.lay.addWidget(self.placeholder)

        # İçerik (başta gizli)
        self.icerik = QWidget()
        _bg(self.icerik, "#f5f7fa")
        self.icerik.hide()

        ic = QVBoxLayout(self.icerik)
        ic.setContentsMargins(0, 0, 0, 0)
        ic.setSpacing(0)

        # ── Kişi bilgi kartı (koyu) ──
        bilgi = QWidget()
        _bg(bilgi, "#1e2a38")
        bilgi_lay = QVBoxLayout(bilgi)
        bilgi_lay.setContentsMargins(18, 16, 18, 16)
        bilgi_lay.setSpacing(4)

        self.lbl_ad = QLabel()
        self.lbl_ad.setStyleSheet(
            "QLabel { color:white; font-size:15px; font-weight:700; background:transparent; }"
        )
        self.lbl_tc = QLabel()
        self.lbl_tc.setStyleSheet(
            "QLabel { color:#7a9ab5; font-size:12px; background:transparent; }"
        )
        self.lbl_cihaz = QLabel()
        self.lbl_cihaz.setStyleSheet(
            "QLabel { color:#7a9ab5; font-size:12px; background:transparent; }"
        )
        self.lbl_parmak = QLabel()
        bilgi_lay.addWidget(self.lbl_ad)
        bilgi_lay.addWidget(self.lbl_tc)
        bilgi_lay.addWidget(self.lbl_cihaz)
        bilgi_lay.addWidget(self.lbl_parmak)
        ic.addWidget(bilgi)

        # ── Dosyalar başlık çubuğu ──
        dh = QWidget()
        _bg(dh, "#ffffff")
        dh.setFixedHeight(46)
        dh_lay = QHBoxLayout(dh)
        dh_lay.setContentsMargins(14, 0, 14, 0)
        dh_lay.setSpacing(8)

        lbl_d = QLabel("Dosyalar")
        lbl_d.setStyleSheet(
            "QLabel { font-weight:700; font-size:12px; color:#1a1a2e; background:transparent; }"
        )
        self.lbl_dosya_say = QLabel("0 dosya")
        self.lbl_dosya_say.setStyleSheet(
            "QLabel { font-size:11px; color:#999; background:transparent; }"
        )
        dh_lay.addWidget(lbl_d)
        dh_lay.addWidget(self.lbl_dosya_say)
        dh_lay.addStretch()

        btn_de = _btn("+ Dosya Ekle", "#3b8de0", "#2e7bcf", "#2568b5",
                      h=28, w=95, fs=12)
        btn_de.clicked.connect(self._dosya_ekle)
        dh_lay.addWidget(btn_de)

        ic.addWidget(_sep())
        ic.addWidget(dh)
        ic.addWidget(_sep())

        # ── Dosyalar tablosu ──
        self.dosya_tablo = QTableWidget()
        self.dosya_tablo.setColumnCount(4)
        self.dosya_tablo.setHorizontalHeaderLabels(
            ["Dosya No", "Açıklama", "Kural", ""]
        )
        hh = self.dosya_tablo.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.dosya_tablo.setColumnWidth(3, 60)
        self.dosya_tablo.verticalHeader().setVisible(False)
        self.dosya_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.dosya_tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.dosya_tablo.setShowGrid(False)
        ic.addWidget(self.dosya_tablo, 1)

        # ── Kural Uyum Durumu ──
        ic.addWidget(_sep())

        ku_hdr = QWidget()
        _bg(ku_hdr, "#ffffff")
        ku_hdr.setFixedHeight(40)
        ku_hdr_lay = QHBoxLayout(ku_hdr)
        ku_hdr_lay.setContentsMargins(14, 0, 14, 0)
        ku_hdr_lay.setSpacing(8)

        lbl_ku = QLabel("Kural Uyum Durumu")
        lbl_ku.setStyleSheet(
            "QLabel { font-weight:700; font-size:12px; color:#1a1a2e; background:transparent; }"
        )
        self.lbl_kural_ozet = QLabel()
        self.lbl_kural_ozet.setStyleSheet(
            "QLabel { font-size:11px; background:transparent; }"
        )
        ku_hdr_lay.addWidget(lbl_ku)
        ku_hdr_lay.addWidget(self.lbl_kural_ozet)
        ku_hdr_lay.addStretch()
        ic.addWidget(ku_hdr)
        ic.addWidget(_sep())

        self.kural_tablo = QTableWidget()
        self.kural_tablo.setColumnCount(4)
        self.kural_tablo.setHorizontalHeaderLabels(
            ["Tarih", "Saat Aralığı", "Dosya No", "Durum"]
        )
        kth = self.kural_tablo.horizontalHeader()
        kth.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        kth.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        kth.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        kth.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.kural_tablo.verticalHeader().setVisible(False)
        self.kural_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.kural_tablo.setShowGrid(False)
        self.kural_tablo.setAlternatingRowColors(True)
        self.kural_tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        ic.addWidget(self.kural_tablo, 2)

        self.lay.addWidget(self.icerik, 1)

    # ─── Veri ────────────────────────────────────────────────

    def goster(self, kisi_id):
        from sqlalchemy import func
        from datetime import date as date_type
        self.kisi_id = kisi_id
        s = get_session()
        kisi = s.get(Kisi, kisi_id)
        dosyalar = (
            s.query(Dosya)
            .filter_by(kisi_id=kisi_id)
            .order_by(Dosya.olusturma_tarihi.desc())
            .all()
        )
        dosya_ids = [d.id for d in dosyalar]
        dosya_no_map = {d.id: d.dosya_no for d in dosyalar}

        kural_sayilari = dict(
            s.query(Kural.dosya_id, func.count(Kural.id))
            .filter(Kural.dosya_id.in_(dosya_ids))
            .group_by(Kural.dosya_id)
            .all()
        ) if dosya_ids else {}

        # ── Kural uyum verisi ──
        today = date_type.today()
        kural_listesi = []
        if dosya_ids:
            kurallar = (
                s.query(Kural)
                .filter(Kural.dosya_id.in_(dosya_ids))
                .order_by(Kural.tarih.desc())
                .all()
            )
            # Kişiye ait tüm başarılı okumaları toplu çek
            okumalar = (
                s.query(Okuma)
                .filter(Okuma.kisi_id == kisi_id, Okuma.durum == "basarili")
                .all()
            )
            okuma_map: dict = {}
            for ok in okumalar:
                okuma_map.setdefault(ok.okuma_zamani.date(), []).append(
                    ok.okuma_zamani.time()
                )

            for k in kurallar:
                dosya_no = dosya_no_map.get(k.dosya_id, "?")
                if k.tarih > today:
                    durum = "bekle"
                else:
                    times = okuma_map.get(k.tarih, [])
                    uydu = any(k.baslangic_saati <= t <= k.bitis_saati for t in times)
                    durum = "uydu" if uydu else "uymadi"
                kural_listesi.append((k, dosya_no, durum))

        s.close()

        self.lbl_ad.setText(f"{kisi.ad} {kisi.soyad}")
        self.lbl_tc.setText(f"TC: {kisi.tc_no}")
        self.lbl_cihaz.setText(f"Cihaz: {kisi.cihaz_id}")

        if kisi.parmak_izi_kayitli:
            self.lbl_parmak.setText("✔ Parmak izi kayıtlı")
            self.lbl_parmak.setStyleSheet(
                "QLabel { color:#4caf82; font-size:12px; background:transparent; }"
            )
        else:
            self.lbl_parmak.setText("✘ Parmak izi kayıtsız")
            self.lbl_parmak.setStyleSheet(
                "QLabel { color:#e07070; font-size:12px; background:transparent; }"
            )

        # Dosyalar tablosu
        self.lbl_dosya_say.setText(f"{len(dosyalar)} dosya")
        self.dosya_tablo.setRowCount(len(dosyalar))
        for i, d in enumerate(dosyalar):
            n = QTableWidgetItem(d.dosya_no)
            n.setFont(_mono())
            self.dosya_tablo.setItem(i, 0, n)
            self.dosya_tablo.setItem(i, 1, QTableWidgetItem(d.aciklama or ""))

            sayi = kural_sayilari.get(d.id, 0)
            kural_item = QTableWidgetItem(f"{sayi}")
            kural_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.dosya_tablo.setItem(i, 2, kural_item)

            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(2, 2, 2, 2)
            cl.setSpacing(3)

            bd = _btn_icon("D", "#3b8de0", "#2e7bcf", "#2568b5")
            bd.setToolTip("Düzenle")
            bd.clicked.connect(lambda _, did=d.id: self._dosya_duzenle(did))

            bs = _btn_icon("X", "#d94040", "#c13535", "#a82a2a")
            bs.setToolTip("Sil")
            bs.clicked.connect(lambda _, did=d.id: self._dosya_sil(did))

            cl.addWidget(bd)
            cl.addWidget(bs)
            self.dosya_tablo.setCellWidget(i, 3, cell)
            self.dosya_tablo.setRowHeight(i, 38)

        # Kural uyum tablosu
        uydu_say   = sum(1 for _, _, d in kural_listesi if d == "uydu")
        uymadi_say = sum(1 for _, _, d in kural_listesi if d == "uymadi")
        bekle_say  = sum(1 for _, _, d in kural_listesi if d == "bekle")
        parcalar = []
        if uydu_say:
            parcalar.append(f"<span style='color:#27ae60;'>✔ {uydu_say} uydu</span>")
        if uymadi_say:
            parcalar.append(f"<span style='color:#e74c3c;'>✘ {uymadi_say} uymadı</span>")
        if bekle_say:
            parcalar.append(f"<span style='color:#f39c12;'>⏳ {bekle_say} bekliyor</span>")
        self.lbl_kural_ozet.setText("  ·  ".join(parcalar) if parcalar else "")
        self.lbl_kural_ozet.setTextFormat(Qt.TextFormat.RichText)

        self.kural_tablo.setRowCount(len(kural_listesi))
        for i, (k, dosya_no, durum) in enumerate(kural_listesi):
            self.kural_tablo.setItem(i, 0, QTableWidgetItem(
                k.tarih.strftime("%d.%m.%Y")
            ))
            self.kural_tablo.setItem(i, 1, QTableWidgetItem(
                f"{k.baslangic_saati.strftime('%H:%M')} – {k.bitis_saati.strftime('%H:%M')}"
            ))
            self.kural_tablo.setItem(i, 2, QTableWidgetItem(dosya_no))

            if durum == "uydu":
                d_item = QTableWidgetItem("✔  Uydu")
                d_item.setForeground(QColor("#27ae60"))
            elif durum == "uymadi":
                d_item = QTableWidgetItem("✘  Uymadı")
                d_item.setForeground(QColor("#e74c3c"))
            else:
                d_item = QTableWidgetItem("⏳  Bekleniyor")
                d_item.setForeground(QColor("#f39c12"))
            self.kural_tablo.setItem(i, 3, d_item)
            self.kural_tablo.setRowHeight(i, 32)

        self.placeholder.hide()
        self.icerik.show()

    def temizle(self):
        self.kisi_id = None
        self.icerik.hide()
        self.placeholder.show()

    # ─── Eylemler ────────────────────────────────────────────

    def _dosya_ekle(self):
        if not self.kisi_id:
            return
        if DosyaDialog(self, kisi_id=self.kisi_id).exec() == QDialog.DialogCode.Accepted:
            self.goster(self.kisi_id)
            if self.on_refresh:
                self.on_refresh()

    def _dosya_duzenle(self, dosya_id):
        if DosyaDialog(self, kisi_id=self.kisi_id, dosya_id=dosya_id).exec() \
                == QDialog.DialogCode.Accepted:
            self.goster(self.kisi_id)

    def _dosya_sil(self, dosya_id):
        s = get_session()
        d = s.get(Dosya, dosya_id)
        no = d.dosya_no if d else "?"
        s.close()

        if QMessageBox.question(
            self, "Dosya Sil",
            f"<b>{no}</b> numaralı dosya silinsin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes:
            s = get_session()
            d = s.get(Dosya, dosya_id)
            if d:
                s.delete(d)
                s.commit()
            s.close()
            self.goster(self.kisi_id)


# ─────────────────────────────────────────────────────────────

class KisiOkumalarDialog(QDialog):
    """Kişiye ait parmak izi okuma kayıtlarını gösteren diyalog."""

    def __init__(self, parent=None, kisi_id: int = None):
        super().__init__(parent)
        self.kisi_id = kisi_id
        self.setModal(True)
        self.setMinimumWidth(620)
        self.setMinimumHeight(480)
        self._build_ui()
        self._yukle()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Başlık ──
        hdr = QFrame()
        hdr.setStyleSheet("background:#1e2a38;")
        h_lay = QVBoxLayout(hdr)
        h_lay.setContentsMargins(20, 16, 20, 16)
        h_lay.setSpacing(3)

        self.lbl_baslik = QLabel("Okuma Geçmişi")
        self.lbl_baslik.setStyleSheet(
            "color:white; font-size:15px; font-weight:700;"
        )
        self.lbl_alt = QLabel()
        self.lbl_alt.setStyleSheet("color:#6b8097; font-size:11px;")
        h_lay.addWidget(self.lbl_baslik)
        h_lay.addWidget(self.lbl_alt)
        root.addWidget(hdr)

        # ── Filtre çubuğu ──
        filtre = QFrame()
        filtre.setStyleSheet(
            "QFrame { background:#f5f7fa; border-bottom:1px solid #dde1e7; }"
        )
        f_lay = QHBoxLayout(filtre)
        f_lay.setContentsMargins(16, 10, 16, 10)
        f_lay.setSpacing(10)

        from datetime import date
        today = date.today()

        lbl_bas = QLabel("Başlangıç:")
        lbl_bas.setStyleSheet("font-size:12px; color:#555;")
        self.inp_bas = QDateEdit(QDate(today.year, today.month, 1))
        self.inp_bas.setDisplayFormat("dd.MM.yyyy")
        self.inp_bas.setCalendarPopup(True)
        self.inp_bas.setFixedHeight(30)
        self.inp_bas.setFixedWidth(110)

        lbl_bit = QLabel("Bitiş:")
        lbl_bit.setStyleSheet("font-size:12px; color:#555;")
        self.inp_bit = QDateEdit(QDate(today.year, today.month, today.day))
        self.inp_bit.setDisplayFormat("dd.MM.yyyy")
        self.inp_bit.setCalendarPopup(True)
        self.inp_bit.setFixedHeight(30)
        self.inp_bit.setFixedWidth(110)

        btn_bugun = QPushButton("Bugün")
        btn_bugun.setFixedHeight(30)
        btn_bugun.setFixedWidth(64)
        btn_bugun.setObjectName("btn_secondary")
        btn_bugun.clicked.connect(self._bugun)

        btn_filtrele = QPushButton("Filtrele")
        btn_filtrele.setFixedHeight(30)
        btn_filtrele.setFixedWidth(72)
        btn_filtrele.clicked.connect(self._yukle)

        f_lay.addWidget(lbl_bas)
        f_lay.addWidget(self.inp_bas)
        f_lay.addWidget(lbl_bit)
        f_lay.addWidget(self.inp_bit)
        f_lay.addWidget(btn_bugun)
        f_lay.addWidget(btn_filtrele)
        f_lay.addStretch()

        self.lbl_ozet = QLabel()
        self.lbl_ozet.setStyleSheet("font-size:12px; color:#888;")
        f_lay.addWidget(self.lbl_ozet)

        root.addWidget(filtre)

        # ── Tablo ──
        self.tablo = QTableWidget()
        self.tablo.setColumnCount(4)
        self.tablo.setHorizontalHeaderLabels(["Cihaz ID", "Tarih", "Saat", "Durum"])
        hh = self.tablo.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setShowGrid(False)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        root.addWidget(self.tablo, 1)

        # ── Alt buton çubuğu ──
        alt = QFrame()
        alt.setStyleSheet(
            "QFrame { background:white; border-top:1px solid #dde1e7; }"
        )
        a_lay = QHBoxLayout(alt)
        a_lay.setContentsMargins(16, 10, 16, 10)
        a_lay.addStretch()
        btn_kapat = QPushButton("Kapat")
        btn_kapat.setFixedWidth(90)
        btn_kapat.setFixedHeight(32)
        btn_kapat.setObjectName("btn_secondary")
        btn_kapat.clicked.connect(self.reject)
        a_lay.addWidget(btn_kapat)
        root.addWidget(alt)

    def _bugun(self):
        today = QDate.currentDate()
        self.inp_bas.setDate(today)
        self.inp_bit.setDate(today)
        self._yukle()

    def _yukle(self):
        from datetime import datetime as dt
        bas = self.inp_bas.date().toPyDate()
        bit = self.inp_bit.date().toPyDate()
        bas_dt = dt.combine(bas, dt.min.time())
        bit_dt = dt.combine(bit, dt.max.time().replace(microsecond=0))

        s = get_session()
        try:
            kisi = s.get(Kisi, self.kisi_id)
            if kisi:
                self.setWindowTitle(f"Okuma Geçmişi — {kisi.ad} {kisi.soyad}")
                self.lbl_baslik.setText(f"{kisi.ad} {kisi.soyad}")
                self.lbl_alt.setText(f"TC: {kisi.tc_no}  ·  Cihaz: {kisi.cihaz_id}")

            okumalar = (
                s.query(Okuma)
                .filter(
                    Okuma.kisi_id == self.kisi_id,
                    Okuma.okuma_zamani >= bas_dt,
                    Okuma.okuma_zamani <= bit_dt,
                )
                .order_by(Okuma.okuma_zamani.desc())
                .all()
            )
        finally:
            s.close()

        basarili  = sum(1 for o in okumalar if o.durum == "basarili")
        basarisiz = len(okumalar) - basarili
        self.lbl_ozet.setText(
            f"Toplam: {len(okumalar)}  ✔ {basarili}  ✘ {basarisiz}"
        )

        self.tablo.setRowCount(len(okumalar))
        for i, ok in enumerate(okumalar):
            self.tablo.setItem(i, 0, QTableWidgetItem(ok.cihaz_id or "—"))
            self.tablo.setItem(i, 1, QTableWidgetItem(
                ok.okuma_zamani.strftime("%d.%m.%Y")
            ))
            self.tablo.setItem(i, 2, QTableWidgetItem(
                ok.okuma_zamani.strftime("%H:%M:%S")
            ))

            if ok.durum == "basarili":
                durum = QTableWidgetItem("✔ Başarılı")
                durum.setForeground(QColor("#27ae60"))
            else:
                durum = QTableWidgetItem("✘ Başarısız")
                durum.setForeground(QColor("#e74c3c"))
            self.tablo.setItem(i, 3, durum)
            self.tablo.setRowHeight(i, 34)
