from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QDialog, QFormLayout, QLineEdit, QSpinBox, QMessageBox,
    QProgressDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from database import get_session, CihazAyar, Kisi, Okuma


class TestThread(QThread):
    result = pyqtSignal(bool, object)

    def __init__(self, ip, port):
        super().__init__()
        self.ip = ip
        self.port = port

    def run(self):
        try:
            from fingerprint import test_connection
            ok, bilgi = test_connection(self.ip, self.port)
            self.result.emit(ok, bilgi)
        except Exception as e:
            self.result.emit(False, str(e))


class SenkThread(QThread):
    result = pyqtSignal(int, list)

    def __init__(self, ip, port):
        super().__init__()
        self.ip = ip
        self.port = port

    def run(self):
        try:
            from fingerprint import get_attendance_logs
            records = get_attendance_logs(self.ip, self.port)
            s = get_session()
            synced = 0
            errors = []
            from datetime import datetime
            for rec in records:
                kisi = s.query(Kisi).filter_by(tc_no=str(rec["user_id"])).first()
                if not kisi:
                    errors.append(f"TC {rec['user_id']} bulunamadı")
                    continue
                mevcut = s.query(Okuma).filter_by(
                    kisi_id=kisi.id, okuma_zamani=rec["timestamp"]
                ).first()
                if not mevcut:
                    ok = Okuma(kisi_id=kisi.id,
                               cihaz_id=f"{self.ip}:{self.port}",
                               okuma_zamani=rec["timestamp"],
                               durum="basarili")
                    s.add(ok)
                    synced += 1
            s.commit()
            s.close()
            self.result.emit(synced, errors)
        except Exception as e:
            self.result.emit(0, [str(e)])


class CihazlarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        card = QFrame()
        card.setObjectName("card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(0, 0, 0, 0)
        c_lay.setSpacing(0)

        hdr = QFrame()
        hdr.setFixedHeight(54)
        hdr.setStyleSheet("QFrame { background: white; border: none; border-bottom: 1px solid #dde1e7; }")
        h_lay = QHBoxLayout(hdr)
        h_lay.setContentsMargins(18, 0, 18, 0)
        h_lay.setSpacing(10)
        lbl_hdr = QLabel("Parmak İzi Cihazları")
        lbl_hdr.setStyleSheet("font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;")
        h_lay.addWidget(lbl_hdr)
        btn_ekle = QPushButton("+ Cihaz Ekle")
        btn_ekle.setFixedHeight(34)
        btn_ekle.setFixedWidth(120)
        btn_ekle.clicked.connect(self._cihaz_ekle)
        h_lay.addStretch()
        h_lay.addWidget(btn_ekle)
        c_lay.addWidget(hdr)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(5)
        self.tablo.setHorizontalHeaderLabels(["Cihaz Adı", "IP Adresi", "Port", "Durum", "İşlemler"])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tablo.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.tablo.setColumnWidth(4, 250)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setShowGrid(False)
        c_lay.addWidget(self.tablo)

        root.addWidget(card)
        root.addStretch()

        # Bilgi kartı
        info = QFrame()
        info.setStyleSheet("background:#ebf5fb; border-radius:10px; border:1px solid #aed6f1;")
        il = QVBoxLayout(info)
        il.setContentsMargins(16, 14, 16, 14)
        il_lbl = QLabel("ℹ  ZKTeco, Suprema ve diğer TCP/IP destekli parmak izi okuyucuları bu ekrandan yönetilir.\n"
                        "Senkronize et butonu ile cihazdaki okuma kayıtları veritabanına aktarılır.")
        il_lbl.setStyleSheet("color:#2471a3; font-size:12px;")
        il_lbl.setWordWrap(True)
        il.addWidget(il_lbl)
        root.addWidget(info)

    def refresh(self):
        s = get_session()
        cihazlar = s.query(CihazAyar).all()
        s.close()

        self.tablo.setRowCount(len(cihazlar))
        for i, c in enumerate(cihazlar):
            self.tablo.setItem(i, 0, QTableWidgetItem(c.cihaz_adi))
            self.tablo.setItem(i, 1, QTableWidgetItem(c.ip_adresi))
            self.tablo.setItem(i, 2, QTableWidgetItem(str(c.port)))

            durum = QTableWidgetItem("● Aktif" if c.aktif else "○ Pasif")
            durum.setForeground(__import__("PyQt6.QtGui", fromlist=["QColor"]).QColor(
                "#27ae60" if c.aktif else "#999"))
            self.tablo.setItem(i, 3, durum)

            # Butonlar
            btn_frame = QWidget()
            bl = QHBoxLayout(btn_frame)
            bl.setContentsMargins(4, 2, 4, 2)
            bl.setSpacing(4)

            def btn(text, style, slot):
                b = QPushButton(text)
                b.setFixedHeight(26)
                b.setStyleSheet(f"font-size:11px; padding:2px 8px; {style}")
                b.clicked.connect(slot)
                return b

            bl.addWidget(btn("Test", "background:#17a2b8; color:white; border:none; border-radius:4px;",
                             lambda _, cid=c.id, ip=c.ip_adresi, p=c.port: self._test(cid, ip, p)))
            bl.addWidget(btn("Senkronize", "background:#27ae60; color:white; border:none; border-radius:4px;",
                             lambda _, ip=c.ip_adresi, p=c.port: self._senkronize(ip, p)))
            bl.addWidget(btn("Sil", "background:#e74c3c; color:white; border:none; border-radius:4px;",
                             lambda _, cid=c.id: self._sil(cid)))

            self.tablo.setCellWidget(i, 4, btn_frame)
            self.tablo.setRowHeight(i, 44)

    def _cihaz_ekle(self):
        dlg = CihazDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _test(self, cihaz_id, ip, port):
        dlg = QProgressDialog("Bağlantı test ediliyor...", None, 0, 0, self)
        dlg.setWindowTitle("Test")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.show()

        self._test_thread = TestThread(ip, port)

        def on_result(ok, bilgi):
            dlg.close()
            if ok:
                msg = (f"✔ Bağlantı başarılı!\n\n"
                       f"Firmware: {bilgi.get('firmware', '-')}\n"
                       f"Seri No: {bilgi.get('seri_no', '-')}\n"
                       f"Platform: {bilgi.get('platform', '-')}\n"
                       f"Kullanıcı: {bilgi.get('kullanici_sayisi', 0)}")
                QMessageBox.information(self, "Bağlantı Testi", msg)
            else:
                QMessageBox.critical(self, "Bağlantı Başarısız",
                                     f"✘ {ip}:{port} adresine bağlanılamadı.\n\n{bilgi}")

        self._test_thread.result.connect(on_result)
        self._test_thread.start()

    def _senkronize(self, ip, port):
        dlg = QProgressDialog("Cihazdan kayıtlar alınıyor...", None, 0, 0, self)
        dlg.setWindowTitle("Senkronize")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.show()

        self._senk_thread = SenkThread(ip, port)

        def on_result(synced, errors):
            dlg.close()
            msg = f"Senkronizasyon tamamlandı.\n\nAktarılan kayıt: {synced}"
            if errors:
                msg += f"\nUyarılar ({len(errors)}):\n" + "\n".join(errors[:5])
            QMessageBox.information(self, "Senkronizasyon", msg)

        self._senk_thread.result.connect(on_result)
        self._senk_thread.start()

    def _sil(self, cihaz_id):
        ret = QMessageBox.question(self, "Sil", "Cihaz silinsin mi?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if ret == QMessageBox.StandardButton.Yes:
            s = get_session()
            c = s.get(CihazAyar, cihaz_id)
            if c:
                s.delete(c)
                s.commit()
            s.close()
            self.refresh()


class CihazDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cihaz Ekle")
        self.setFixedWidth(380)
        self.setModal(True)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        hdr = QFrame()
        hdr.setStyleSheet("background:#1e2a38; padding:16px 20px;")
        h_lay = QVBoxLayout(hdr)
        h_lay.setContentsMargins(20, 16, 20, 16)
        h_lay.addWidget(QLabel("Yeni Cihaz Ekle", styleSheet="color:white; font-size:15px; font-weight:bold;"))
        root.addWidget(hdr)

        body = QFrame()
        body.setStyleSheet("background:#f5f5f5;")
        form = QFormLayout(body)
        form.setContentsMargins(24, 20, 24, 16)
        form.setSpacing(12)

        self.inp_ad = QLineEdit()
        self.inp_ad.setPlaceholderText("Örn: Giriş Kapısı")

        self.inp_ip = QLineEdit()
        self.inp_ip.setPlaceholderText("192.168.1.100")

        self.inp_port = QSpinBox()
        self.inp_port.setRange(1, 65535)
        self.inp_port.setValue(4370)

        def lbl(t):
            l = QLabel(t)
            l.setStyleSheet("font-weight:600; font-size:12px; color:#444;")
            return l

        form.addRow(lbl("Cihaz Adı *"), self.inp_ad)
        form.addRow(lbl("IP Adresi *"), self.inp_ip)
        form.addRow(lbl("Port"), self.inp_port)
        root.addWidget(body)

        btn_frame = QFrame()
        btn_frame.setStyleSheet("background:white; border-top:1px solid #e0e0e0;")
        bl = QHBoxLayout(btn_frame)
        bl.setContentsMargins(24, 14, 24, 14)
        bl.addStretch()

        btn_iptal = QPushButton("İptal")
        btn_iptal.setObjectName("btn_secondary")
        btn_iptal.setFixedWidth(80)
        btn_iptal.clicked.connect(self.reject)

        btn_ekle = QPushButton("Ekle")
        btn_ekle.setFixedWidth(100)
        btn_ekle.clicked.connect(self._ekle)

        bl.addWidget(btn_iptal)
        bl.addWidget(btn_ekle)
        root.addWidget(btn_frame)

    def _ekle(self):
        ad = self.inp_ad.text().strip()
        ip = self.inp_ip.text().strip()
        port = self.inp_port.value()

        if not ad or not ip:
            QMessageBox.warning(self, "Uyarı", "Cihaz adı ve IP adresi zorunludur.")
            return

        s = get_session()
        c = CihazAyar(cihaz_adi=ad, ip_adresi=ip, port=port)
        s.add(c)
        s.commit()
        s.close()
        self.accept()
