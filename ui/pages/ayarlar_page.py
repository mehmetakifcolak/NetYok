from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QComboBox, QSpinBox, QFileDialog,
    QMessageBox, QStackedWidget, QFormLayout, QScrollArea,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import config as cfg_module
import database as db_module
from ui.utils import _bg, _btn, _sep


DB_TYPES = [
    ("SQLite  (Yerel Dosya)",  "sqlite"),
    ("PostgreSQL",              "postgresql"),
    ("MySQL / MariaDB",         "mysql"),
    ("SQL Server (MSSQL)",      "mssql"),
]


class TestThread(QThread):
    result = pyqtSignal(bool, str)

    def __init__(self, cfg):
        super().__init__()
        self._cfg = cfg

    def run(self):
        ok, msg = db_module.test_connection(self._cfg)
        self.result.emit(ok, msg)


class CreateTablesThread(QThread):
    result = pyqtSignal(bool, str)

    def run(self):
        try:
            db_module.create_tables()
            self.result.emit(True, "Tüm tablolar başarıyla oluşturuldu / güncellendi.")
        except Exception as e:
            self.result.emit(False, str(e))


class BackupThread(QThread):
    result = pyqtSignal(bool, str)

    def __init__(self, filepath: str):
        super().__init__()
        self._filepath = filepath

    def run(self):
        try:
            n = db_module.backup_database(self._filepath)
            self.result.emit(True, f"{n} satır yedeklendi.\n\n{self._filepath}")
        except Exception as e:
            self.result.emit(False, str(e))


class RestoreThread(QThread):
    result = pyqtSignal(bool, str)

    def __init__(self, filepath: str):
        super().__init__()
        self._filepath = filepath

    def run(self):
        try:
            n = db_module.restore_database(self._filepath)
            self.result.emit(True, f"{n} satır geri yüklendi.")
        except Exception as e:
            self.result.emit(False, str(e))


class AyarlarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._load_config()

    # ──────────────────────────── UI ────────────────────────────

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        _bg(scroll, "#f0f2f5")

        content = QWidget()
        _bg(content, "#f0f2f5")

        root = QVBoxLayout(content)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(20)
        root.setAlignment(Qt.AlignmentFlag.AlignTop)

        root.addWidget(self._section_label("Veritabanı Bağlantısı"))
        root.addWidget(self._baglanti_kart())

        # ── Butonlar ──
        btn_satir = QHBoxLayout()
        btn_satir.setSpacing(10)
        btn_satir.addStretch()

        self.btn_test = _btn(
            "Bağlantıyı Test Et",
            "#f0f6ff", "#dceeff", "#c8e2fa",
            fg="#3b8de0", h=36, w=160,
            border="#3b8de0", fs=12,
        )
        self.btn_test.clicked.connect(self._test)

        self.btn_kaydet = _btn(
            "Kaydet ve Bağlan",
            "#3b8de0", "#2e7bcf", "#2568b5",
            h=36, w=160, fs=12,
        )
        self.btn_kaydet.clicked.connect(self._kaydet)

        btn_satir.addWidget(self.btn_test)
        btn_satir.addWidget(self.btn_kaydet)
        root.addLayout(btn_satir)

        root.addWidget(self._info_box())

        root.addWidget(self._section_label("Veritabanı Yönetimi"))
        root.addWidget(self._db_yonetim_kart())

        root.addWidget(self._section_label("Yedekleme ve Geri Yükleme"))
        root.addWidget(self._yedekleme_kart())

        root.addStretch()

        scroll.setWidget(content)
        outer.addWidget(scroll)

    # ──────────────────── Bağlantı kartı ────────────────────

    def _baglanti_kart(self) -> QWidget:
        kart = QWidget()
        _bg(kart, "#ffffff")
        kart.setStyleSheet(
            "QWidget#baglanti_kart { border: 1px solid #dde1e7; border-radius: 10px; }"
        )
        kart.setObjectName("baglanti_kart")
        kart_lay = QVBoxLayout(kart)
        kart_lay.setContentsMargins(0, 0, 0, 0)
        kart_lay.setSpacing(0)

        # ── Kart başlığı ──
        hdr = QWidget()
        hdr.setFixedHeight(50)
        _bg(hdr, "#ffffff")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(20, 0, 20, 0)

        lbl_hdr = QLabel("Veritabanı Türü ve Bağlantı Bilgileri")
        lbl_hdr.setStyleSheet(
            "font-weight: 700; font-size: 14px; color: #1a1a2e; background: transparent;"
        )

        self.durum_lbl = QLabel("● Bağlantı durumu bilinmiyor")
        self.durum_lbl.setStyleSheet("font-size: 12px; color: #888; background: transparent;")

        hdr_lay.addWidget(lbl_hdr)
        hdr_lay.addStretch()
        hdr_lay.addWidget(self.durum_lbl)
        kart_lay.addWidget(hdr)
        kart_lay.addWidget(_sep())

        # ── Form gövdesi ──
        body = QWidget()
        _bg(body, "#ffffff")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(28, 24, 28, 24)
        body_lay.setSpacing(18)

        # DB türü seçici
        tip_satir = QHBoxLayout()
        tip_satir.setSpacing(12)
        tip_lbl = self._field_label("Veritabanı Türü")
        self.combo_tip = QComboBox()
        self.combo_tip.setFixedHeight(34)
        self.combo_tip.setFixedWidth(260)
        for label, _ in DB_TYPES:
            self.combo_tip.addItem(label)
        self.combo_tip.currentIndexChanged.connect(self._tip_degisti)
        tip_satir.addWidget(tip_lbl)
        tip_satir.addWidget(self.combo_tip)
        tip_satir.addStretch()
        body_lay.addLayout(tip_satir)

        body_lay.addWidget(_sep())

        # Stacked alan — SQLite veya Sunucu
        self.stack = QStackedWidget()
        self.stack.addWidget(self._sqlite_panel())   # index 0
        self.stack.addWidget(self._server_panel())   # index 1
        body_lay.addWidget(self.stack)

        kart_lay.addWidget(body)
        return kart

    # ──────────────────── SQLite paneli ────────────────────

    def _sqlite_panel(self) -> QWidget:
        w = QWidget()
        lay = QFormLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        lay.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        satir = QHBoxLayout()
        satir.setSpacing(8)

        self.inp_sqlite_path = QLineEdit()
        self.inp_sqlite_path.setFixedHeight(34)
        self.inp_sqlite_path.setReadOnly(True)
        self.inp_sqlite_path.setStyleSheet(
            "QLineEdit { background: #f5f7fa; color: #555;"
            " border: 1.5px solid #cdd3db; border-radius: 6px; padding: 6px 10px; }"
        )

        btn_goz = _btn("Gözat...", "#64748b", "#536070", "#445060", h=34, w=80, fs=12)
        btn_goz.clicked.connect(self._sqlite_gozat)

        satir.addWidget(self.inp_sqlite_path)
        satir.addWidget(btn_goz)

        lay.addRow(self._field_label("Dosya Yolu"), satir)

        hint = QLabel("SQLite, kurulum gerektirmez. Veriler tek bir .db dosyasında saklanır.")
        hint.setStyleSheet("color: #888; font-size: 11px; background: transparent;")
        hint.setWordWrap(True)
        lay.addRow("", hint)
        return w

    # ──────────────────── Sunucu paneli ────────────────────

    def _server_panel(self) -> QWidget:
        w = QWidget()
        lay = QFormLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        lay.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        host_satir = QHBoxLayout()
        host_satir.setSpacing(8)

        self.inp_host = QLineEdit()
        self.inp_host.setFixedHeight(34)
        self.inp_host.setPlaceholderText("localhost veya IP adresi")

        self.inp_port = QSpinBox()
        self.inp_port.setRange(1, 65535)
        self.inp_port.setValue(5432)
        self.inp_port.setFixedWidth(100)
        self.inp_port.setFixedHeight(34)
        self.inp_port.setPrefix("Port: ")

        host_satir.addWidget(self.inp_host)
        host_satir.addWidget(self.inp_port)

        self.inp_db = QLineEdit()
        self.inp_db.setFixedHeight(34)
        self.inp_db.setPlaceholderText("Veritabanı adı")

        self.inp_user = QLineEdit()
        self.inp_user.setFixedHeight(34)
        self.inp_user.setPlaceholderText("Kullanıcı adı")

        self.inp_pass = QLineEdit()
        self.inp_pass.setFixedHeight(34)
        self.inp_pass.setPlaceholderText("Şifre")
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)

        self.btn_pass_goster = _btn("Göster", "#64748b", "#536070", "#445060",
                                    h=34, w=70, fs=12)
        self.btn_pass_goster.setCheckable(True)
        self.btn_pass_goster.toggled.connect(self._pass_toggle)

        pass_satir = QHBoxLayout()
        pass_satir.setSpacing(8)
        pass_satir.addWidget(self.inp_pass)
        pass_satir.addWidget(self.btn_pass_goster)

        lay.addRow(self._field_label("Sunucu / Host"), host_satir)
        lay.addRow(self._field_label("Veritabanı"),    self.inp_db)
        lay.addRow(self._field_label("Kullanıcı Adı"), self.inp_user)
        lay.addRow(self._field_label("Şifre"),         pass_satir)
        return w

    # ──────────────────── Bilgi kutusu ────────────────────

    def _info_box(self) -> QWidget:
        box = QWidget()
        _bg(box, "#eef4fd")
        box.setStyleSheet(
            "QWidget#info_box { border: 1px solid #b3d1f7; border-radius: 8px; }"
        )
        box.setObjectName("info_box")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)

        baslik = QLabel("Gerekli sürücüler hakkında")
        baslik.setStyleSheet(
            "font-weight: 700; color: #1a5fa8; font-size: 12px; background: transparent;"
        )
        detay = QLabel(
            "• PostgreSQL için:  pip install psycopg2-binary\n"
            "• MySQL için:       pip install pymysql\n"
            "• SQL Server için:  pip install pyodbc  +  ODBC Driver 17 kurulu olmalı\n"
            "• SQLite için ek kurulum gerekmez."
        )
        detay.setStyleSheet("color: #2c5f9e; font-size: 12px; background: transparent;")

        lay.addWidget(baslik)
        lay.addWidget(detay)
        return box

    # ──────────────────── Veritabanı Yönetimi kartı ────────────────────

    def _db_yonetim_kart(self) -> QWidget:
        kart = QWidget()
        _bg(kart, "#ffffff")
        kart.setStyleSheet(
            "QWidget#yonetim_kart { border: 1px solid #dde1e7; border-radius: 10px; }"
        )
        kart.setObjectName("yonetim_kart")
        lay = QVBoxLayout(kart)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(20)

        # ── Satır 1: Migration dosyaları ──
        mig_row = QHBoxLayout()
        mig_row.setSpacing(16)

        mig_info = QVBoxLayout()
        mig_info.setSpacing(4)
        mig_baslik = QLabel("Migration Dosyaları")
        mig_baslik.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #1a1a2e; background: transparent;"
        )
        mig_acik = QLabel(
            "SQLAlchemy modellerinden tüm veritabanı türleri (SQLite, PostgreSQL,\n"
            "MySQL, MSSQL) için SQL DDL dosyaları oluşturur. Seçtiğiniz klasöre kaydedilir."
        )
        mig_acik.setStyleSheet("font-size: 12px; color: #666; background: transparent;")
        mig_info.addWidget(mig_baslik)
        mig_info.addWidget(mig_acik)

        self.btn_migration = _btn(
            "Migration Dosyalarını Oluştur",
            "#3b8de0", "#2e7bcf", "#2568b5",
            h=36, w=220, fs=12,
        )
        self.btn_migration.clicked.connect(self._migration_olustur)

        mig_row.addLayout(mig_info, stretch=1)
        mig_row.addWidget(self.btn_migration, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(mig_row)

        lay.addWidget(_sep())

        # ── Satır 2: Tabloları oluştur ──
        tablo_row = QHBoxLayout()
        tablo_row.setSpacing(16)

        tablo_info = QVBoxLayout()
        tablo_info.setSpacing(4)
        tablo_baslik = QLabel("Veritabanı ve Tabloları Oluştur")
        tablo_baslik.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #1a1a2e; background: transparent;"
        )
        tablo_acik = QLabel(
            "Kayıtlı bağlantı üzerinde gerekli tüm tabloları oluşturur.\n"
            "Mevcut tablolara dokunmaz; sadece eksik olanları ekler."
        )
        tablo_acik.setStyleSheet("font-size: 12px; color: #666; background: transparent;")
        tablo_info.addWidget(tablo_baslik)
        tablo_info.addWidget(tablo_acik)

        self.btn_tablo_olustur = _btn(
            "Tabloları Oluştur",
            "#2e9e5e", "#268a51", "#1e7642",
            h=36, w=220, fs=12,
        )
        self.btn_tablo_olustur.clicked.connect(self._tablolari_olustur)

        tablo_row.addLayout(tablo_info, stretch=1)
        tablo_row.addWidget(self.btn_tablo_olustur, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(tablo_row)

        lay.addWidget(_sep())

        # ── Satır 3: Tüm verileri sil ──
        sil_row = QHBoxLayout()
        sil_row.setSpacing(16)

        sil_info = QVBoxLayout()
        sil_info.setSpacing(4)
        sil_baslik = QLabel("Tüm Verileri Sil")
        sil_baslik.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #c0392b; background: transparent;"
        )
        sil_acik = QLabel(
            "Kişiler, dosyalar, kurallar ve tüm okuma kayıtları kalıcı olarak silinir.\n"
            "Tablo yapısı korunur. Bu işlem geri alınamaz."
        )
        sil_acik.setStyleSheet("font-size: 12px; color: #666; background: transparent;")
        sil_info.addWidget(sil_baslik)
        sil_info.addWidget(sil_acik)

        self.btn_tum_sil = _btn(
            "Tüm Verileri Sil",
            "#d94040", "#c13535", "#a82a2a",
            h=36, w=160, fs=12,
        )
        self.btn_tum_sil.clicked.connect(self._tum_verileri_sil)

        sil_row.addLayout(sil_info, stretch=1)
        sil_row.addWidget(self.btn_tum_sil, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(sil_row)

        return kart

    # ──────────────────── Yedekleme kartı ────────────────────

    def _yedekleme_kart(self) -> QWidget:
        kart = QWidget()
        _bg(kart, "#ffffff")
        kart.setStyleSheet(
            "QWidget#yedekleme_kart { border: 1px solid #dde1e7; border-radius: 10px; }"
        )
        kart.setObjectName("yedekleme_kart")
        lay = QVBoxLayout(kart)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(20)

        # ── Yedek Al ──
        al_row = QHBoxLayout()
        al_row.setSpacing(16)

        al_info = QVBoxLayout()
        al_info.setSpacing(4)
        al_baslik = QLabel("Yedek Al")
        al_baslik.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #1a1a2e; background: transparent;"
        )
        al_acik = QLabel(
            "Tüm tabloların verisini JSON dosyasına kaydeder.\n"
            "SQLite, PostgreSQL, MySQL ve MSSQL için çalışır."
        )
        al_acik.setStyleSheet("font-size: 12px; color: #666; background: transparent;")
        al_info.addWidget(al_baslik)
        al_info.addWidget(al_acik)

        self.btn_yedek_al = _btn(
            "Yedek Al",
            "#3b8de0", "#2e7bcf", "#2568b5",
            h=36, w=160, fs=12,
        )
        self.btn_yedek_al.clicked.connect(self._yedek_al)

        al_row.addLayout(al_info, stretch=1)
        al_row.addWidget(self.btn_yedek_al, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(al_row)

        lay.addWidget(_sep())

        # ── Geri Yükle ──
        geri_row = QHBoxLayout()
        geri_row.setSpacing(16)

        geri_info = QVBoxLayout()
        geri_info.setSpacing(4)
        geri_baslik = QLabel("Geri Yükle")
        geri_baslik.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #1a1a2e; background: transparent;"
        )
        geri_acik = QLabel(
            "Daha önce alınan JSON yedeğini geri yükler.\n"
            "Mevcut tüm veriler silinir ve yedekteki verilerle değiştirilir."
        )
        geri_acik.setStyleSheet("font-size: 12px; color: #666; background: transparent;")
        geri_info.addWidget(geri_baslik)
        geri_info.addWidget(geri_acik)

        self.btn_geri_yukle = _btn(
            "Geri Yükle",
            "#d94040", "#c13535", "#a82a2a",
            h=36, w=160, fs=12,
        )
        self.btn_geri_yukle.clicked.connect(self._geri_yukle)

        geri_row.addLayout(geri_info, stretch=1)
        geri_row.addWidget(self.btn_geri_yukle, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(geri_row)

        return kart

    # ──────────────────── Yardımcı ────────────────────

    def _section_label(self, text) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            "font-size: 11px; font-weight: 700; color: #6b7a8d;"
            " letter-spacing: 1px; background: transparent;"
        )
        return lbl

    def _field_label(self, text) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            "font-weight: 600; font-size: 12px; color: #444; background: transparent;"
        )
        lbl.setFixedWidth(130)
        return lbl

    # ──────────────────── Olaylar ────────────────────

    def _tip_degisti(self, idx):
        _, db_type = DB_TYPES[idx]
        self.stack.setCurrentIndex(0 if db_type == "sqlite" else 1)
        port_map = {"postgresql": 5432, "mysql": 3306, "mssql": 1433}
        if db_type in port_map:
            self.inp_port.setValue(port_map[db_type])

    def _sqlite_gozat(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "SQLite Dosyası Seç / Oluştur",
            self.inp_sqlite_path.text(),
            "SQLite Veritabanı (*.db *.sqlite)"
        )
        if path:
            self.inp_sqlite_path.setText(path)

    def _pass_toggle(self, checked):
        self.inp_pass.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        self.btn_pass_goster.setText("Gizle" if checked else "Göster")

    # ──────────────────── Config yükleme ────────────────────

    def _load_config(self):
        c = cfg_module.load()

        db_type = c.get("db_type", "sqlite")
        for i, (_, t) in enumerate(DB_TYPES):
            if t == db_type:
                self.combo_tip.setCurrentIndex(i)
                break

        self.inp_sqlite_path.setText(c.get("sqlite_path", ""))
        self.inp_host.setText(c.get("host", "localhost"))
        self.inp_port.setValue(int(c.get("port", 5432)))
        self.inp_db.setText(c.get("database", ""))
        self.inp_user.setText(c.get("username", ""))
        self.inp_pass.setText(c.get("password", ""))

        self._tip_degisti(self.combo_tip.currentIndex())
        self._guncelle_durum_lbl(None, None)

    def _mevcut_cfg(self) -> dict:
        _, db_type = DB_TYPES[self.combo_tip.currentIndex()]
        return {
            "db_type":     db_type,
            "sqlite_path": self.inp_sqlite_path.text(),
            "host":        self.inp_host.text().strip(),
            "port":        self.inp_port.value(),
            "database":    self.inp_db.text().strip(),
            "username":    self.inp_user.text().strip(),
            "password":    self.inp_pass.text(),
        }

    # ──────────────────── Test ────────────────────

    def _test(self):
        c = self._mevcut_cfg()
        self.btn_test.setEnabled(False)
        self.btn_test.setText("Test ediliyor...")
        self.durum_lbl.setText("● Test ediliyor...")
        self.durum_lbl.setStyleSheet("font-size: 12px; color: #888; background: transparent;")

        self._thread = TestThread(c)
        self._thread.result.connect(self._test_sonuc)
        self._thread.start()

    def _test_sonuc(self, ok, msg):
        self.btn_test.setEnabled(True)
        self.btn_test.setText("Bağlantıyı Test Et")
        self._guncelle_durum_lbl(ok, msg)
        if ok:
            QMessageBox.information(self, "Bağlantı Testi", f"Bağlantı başarılı!\n\n{msg}")
        else:
            QMessageBox.critical(self, "Bağlantı Başarısız",
                                 f"Bağlantı kurulamadı:\n\n{msg}")

    def _guncelle_durum_lbl(self, ok, msg):
        if ok is None:
            self.durum_lbl.setText("● Bağlantı durumu bilinmiyor")
            self.durum_lbl.setStyleSheet("font-size: 12px; color: #999; background: transparent;")
        elif ok:
            self.durum_lbl.setText("● Bağlantı aktif")
            self.durum_lbl.setStyleSheet(
                "font-size: 12px; color: #27ae60; font-weight: 600; background: transparent;"
            )
        else:
            self.durum_lbl.setText("● Bağlantı hatası")
            self.durum_lbl.setStyleSheet(
                "font-size: 12px; color: #e74c3c; font-weight: 600; background: transparent;"
            )

    # ──────────────────── Kaydet ────────────────────

    def _kaydet(self):
        c = self._mevcut_cfg()

        if c["db_type"] == "sqlite" and not c["sqlite_path"]:
            QMessageBox.warning(self, "Uyarı", "SQLite dosya yolu boş bırakılamaz.")
            return
        if c["db_type"] != "sqlite":
            if not c["host"] or not c["database"] or not c["username"]:
                QMessageBox.warning(self, "Uyarı",
                                    "Sunucu, Veritabanı ve Kullanıcı Adı zorunludur.")
                return

        self.btn_kaydet.setEnabled(False)
        self.btn_kaydet.setText("Bağlanıyor...")

        self._thread = TestThread(c)
        self._thread.result.connect(lambda ok, msg: self._kaydet_sonuc(ok, msg, c))
        self._thread.start()

    def _kaydet_sonuc(self, ok, msg, c):
        self.btn_kaydet.setEnabled(True)
        self.btn_kaydet.setText("Kaydet ve Bağlan")
        self._guncelle_durum_lbl(ok, msg)

        if not ok:
            ret = QMessageBox.question(
                self, "Bağlantı Başarısız",
                f"Bağlantı kurulamadı:\n{msg}\n\nYine de kaydetmek istiyor musunuz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        cfg_module.save(c)
        try:
            db_module.reconnect(c)
            QMessageBox.information(
                self, "Kaydedildi",
                "Bağlantı ayarları kaydedildi ve veritabanı bağlantısı yenilendi.\n"
                "Tablolar otomatik olarak oluşturuldu/güncellendi."
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Bağlantı yenilenirken hata:\n{str(e)}")

    # ──────────────────── Veritabanı Yönetimi ────────────────────

    def _migration_olustur(self):
        klasor = QFileDialog.getExistingDirectory(
            self, "Migration Dosyaları İçin Klasör Seç"
        )
        if not klasor:
            return

        self.btn_migration.setEnabled(False)
        self.btn_migration.setText("Oluşturuluyor...")
        try:
            dosyalar = db_module.generate_migration_files(klasor)
            isimler = "\n".join(f"  • {d}" for d in dosyalar)
            QMessageBox.information(
                self, "Migration Dosyaları Oluşturuldu",
                f"{len(dosyalar)} dosya başarıyla oluşturuldu:\n\n{isimler}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Dosyalar oluşturulurken hata:\n{str(e)}")
        finally:
            self.btn_migration.setEnabled(True)
            self.btn_migration.setText("Migration Dosyalarını Oluştur")

    def _tablolari_olustur(self):
        self.btn_tablo_olustur.setEnabled(False)
        self.btn_tablo_olustur.setText("Oluşturuluyor...")

        self._create_thread = CreateTablesThread()
        self._create_thread.result.connect(self._tablolari_olustur_sonuc)
        self._create_thread.start()

    def _tablolari_olustur_sonuc(self, ok, msg):
        self.btn_tablo_olustur.setEnabled(True)
        self.btn_tablo_olustur.setText("Tabloları Oluştur")
        if ok:
            QMessageBox.information(self, "Başarılı", msg)
        else:
            QMessageBox.critical(self, "Hata", f"Tablolar oluşturulurken hata:\n{msg}")

    def _tum_verileri_sil(self):
        ret = QMessageBox.warning(
            self, "Tüm Verileri Sil",
            "Bu işlem geri alınamaz!\n\n"
            "Kişiler, dosyalar, kurallar ve tüm okuma kayıtları kalıcı olarak silinecek.\n\n"
            "Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return

        ret2 = QMessageBox.critical(
            self, "Son Onay",
            "Emin misiniz? Tüm veriler kalıcı olarak silinecek.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if ret2 != QMessageBox.StandardButton.Yes:
            return

        self.btn_tum_sil.setEnabled(False)
        self.btn_tum_sil.setText("Siliniyor...")
        try:
            n = db_module.clear_all_data()
            QMessageBox.information(
                self, "Tamamlandı",
                f"Tüm veriler silindi. Toplam {n} satır kaldırıldı."
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Silme sırasında hata:\n{str(e)}")
        finally:
            self.btn_tum_sil.setEnabled(True)
            self.btn_tum_sil.setText("Tüm Verileri Sil")

    # ──────────────────── Yedekleme ────────────────────

    def _yedek_al(self):
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Yedeği Kaydet",
            f"netyok_yedek_{ts}.json",
            "JSON Yedek Dosyası (*.json)",
        )
        if not filepath:
            return

        self.btn_yedek_al.setEnabled(False)
        self.btn_yedek_al.setText("Yedekleniyor...")

        self._backup_thread = BackupThread(filepath)
        self._backup_thread.result.connect(self._yedek_al_sonuc)
        self._backup_thread.start()

    def _yedek_al_sonuc(self, ok, msg):
        self.btn_yedek_al.setEnabled(True)
        self.btn_yedek_al.setText("Yedek Al")
        if ok:
            QMessageBox.information(self, "Yedek Alındı", msg)
        else:
            QMessageBox.critical(self, "Hata", f"Yedek alınırken hata:\n{msg}")

    def _geri_yukle(self):
        ret = QMessageBox.warning(
            self, "Geri Yükleme Onayı",
            "Mevcut tüm veriler silinecek ve yedekteki verilerle değiştirilecek.\n\n"
            "Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return

        filepath, _ = QFileDialog.getOpenFileName(
            self, "Yedek Dosyası Seç", "",
            "JSON Yedek Dosyası (*.json)",
        )
        if not filepath:
            return

        self.btn_geri_yukle.setEnabled(False)
        self.btn_geri_yukle.setText("Yükleniyor...")

        self._restore_thread = RestoreThread(filepath)
        self._restore_thread.result.connect(self._geri_yukle_sonuc)
        self._restore_thread.start()

    def _geri_yukle_sonuc(self, ok, msg):
        self.btn_geri_yukle.setEnabled(True)
        self.btn_geri_yukle.setText("Geri Yükle")
        if ok:
            QMessageBox.information(self, "Geri Yükleme Tamamlandı", msg)
        else:
            QMessageBox.critical(self, "Hata", f"Geri yükleme hatası:\n{msg}")
