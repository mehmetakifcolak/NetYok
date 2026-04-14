import os
import json
from datetime import datetime, date, time
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean,
    Date, Time, DateTime, ForeignKey, text
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

import config as _cfg

Base = declarative_base()

# Başlangıçta config'den URL'yi yükle
_current_cfg = _cfg.load()
_url = _cfg.build_url(_current_cfg)

engine  = create_engine(_url, echo=False, pool_pre_ping=True)
Session = sessionmaker(bind=engine)


# ─────────────── Modeller ───────────────

class Kisi(Base):
    __tablename__ = "kisiler"

    id                 = Column(Integer, primary_key=True)
    ad                 = Column(String(100), nullable=False)
    soyad              = Column(String(100), nullable=False)
    tc_no              = Column(String(11), unique=True, nullable=False)
    cihaz_id           = Column(String(100), nullable=False)
    parmak_izi_kayitli = Column(Boolean, default=False)
    olusturma_tarihi   = Column(DateTime, default=datetime.now)

    dosyalar = relationship("Dosya", back_populates="kisi",
                            cascade="all, delete-orphan")
    okumalar = relationship("Okuma", back_populates="kisi",
                            cascade="all, delete-orphan")


class Dosya(Base):
    """
    Kişiye ait dosya kaydı.
    Tarih/saat kuralları ayrı Kural tablosunda tutulur.
    Aynı dosya_no birden fazla kişiye atanabilir (toplu dosya).
    """
    __tablename__ = "dosyalar"

    id               = Column(Integer, primary_key=True)
    kisi_id          = Column(Integer, ForeignKey("kisiler.id"), nullable=False)
    dosya_no         = Column(String(100), nullable=False)
    aciklama         = Column(String(255))
    olusturma_tarihi = Column(DateTime, default=datetime.now)

    kisi     = relationship("Kisi", back_populates="dosyalar")
    kurallar = relationship("Kural", back_populates="dosya",
                            cascade="all, delete-orphan")


class Kural(Base):
    """
    Dosyaya bağlı tarih + saat aralığı kuralı.
    Bir dosyanın birden fazla kuralı olabilir.
    """
    __tablename__ = "kurallar"

    id              = Column(Integer, primary_key=True)
    dosya_id        = Column(Integer, ForeignKey("dosyalar.id"), nullable=False)
    tarih           = Column(Date, nullable=False)
    baslangic_saati = Column(Time, nullable=False)
    bitis_saati     = Column(Time, nullable=False)

    dosya = relationship("Dosya", back_populates="kurallar")


class Okuma(Base):
    __tablename__ = "okumalar"

    id           = Column(Integer, primary_key=True)
    kisi_id      = Column(Integer, ForeignKey("kisiler.id"), nullable=False)
    cihaz_id     = Column(String(100))
    okuma_zamani = Column(DateTime, nullable=False, default=datetime.now)
    durum        = Column(String(20), default="basarili")

    kisi = relationship("Kisi", back_populates="okumalar")


class CihazAyar(Base):
    __tablename__ = "cihaz_ayarlari"

    id               = Column(Integer, primary_key=True)
    cihaz_adi        = Column(String(100), nullable=False)
    ip_adresi        = Column(String(50), nullable=False)
    port             = Column(Integer, default=4370)
    aktif            = Column(Boolean, default=True)
    olusturma_tarihi = Column(DateTime, default=datetime.now)


# ─────────────── Yardımcı fonksiyonlar ───────────────

def init_db() -> None:
    """Tabloları oluşturur (yoksa) ve şema güncellemelerini uygular."""
    Base.metadata.create_all(engine)
    _upgrade_schema()


def _upgrade_schema() -> None:
    """
    Eski sütunları tespit edip kaldırır.
    Şu an: dosyalar.tarih / baslangic_saati / bitis_saati → kurallar tablosuna taşındı.
    """
    from sqlalchemy import inspect, text

    try:
        inspector = inspect(engine)
        if 'dosyalar' not in inspector.get_table_names():
            return

        mevcut = {c['name'] for c in inspector.get_columns('dosyalar')}
        kaldirilacak = [c for c in ('tarih', 'baslangic_saati', 'bitis_saati')
                        if c in mevcut]
        if not kaldirilacak:
            return

        db_type = _current_cfg.get('db_type', 'sqlite')

        with engine.begin() as conn:
            if db_type == 'mssql':
                for col in kaldirilacak:
                    conn.execute(text(f"""
                        IF EXISTS (
                            SELECT 1 FROM sys.columns
                            WHERE object_id = OBJECT_ID(N'dosyalar') AND name = N'{col}'
                        )
                        ALTER TABLE dosyalar DROP COLUMN [{col}]
                    """))
            elif db_type == 'postgresql':
                for col in kaldirilacak:
                    conn.execute(text(
                        f'ALTER TABLE dosyalar DROP COLUMN IF EXISTS "{col}"'
                    ))
            elif db_type == 'mysql':
                for col in kaldirilacak:
                    # MySQL 8+ IF EXISTS desteği yok, önce kontrol et
                    conn.execute(text(
                        f'ALTER TABLE dosyalar DROP COLUMN `{col}`'
                    ))
            elif db_type == 'sqlite':
                for col in kaldirilacak:
                    try:
                        conn.execute(text(
                            f'ALTER TABLE dosyalar DROP COLUMN {col}'
                        ))
                    except Exception:
                        pass  # SQLite 3.35 öncesi desteklemez
    except Exception:
        pass  # Şema güncellemesi başarısız olsa da uygulama çalışmaya devam eder


def get_session():
    return Session()


_DRIVER_HINTS = {
    "psycopg2":  "PostgreSQL sürücüsü eksik.\nKurmak için:  pip install psycopg2-binary",
    "pymysql":   "MySQL sürücüsü eksik.\nKurmak için:  pip install pymysql",
    "pyodbc":    "MSSQL sürücüsü eksik.\nKurmak için:  pip install pyodbc\n"
                 "Ayrıca 'Microsoft ODBC Driver 17 for SQL Server' kurulu olmalıdır.",
}

# Sunucu türüne göre yönetim (admin) veritabanı
_ADMIN_DB = {
    "postgresql": "postgres",
    "mysql":      "mysql",
    "mssql":      "master",
}

_CONNECT_ARGS = {
    "sqlite":     {},
    "postgresql": {"connect_timeout": 5},
    "mysql":      {"connect_timeout": 5},
    "mssql":      {"login_timeout": 5},
}


def _ensure_database(cfg: dict) -> None:
    """
    Hedef veritabanı yoksa sunucu üzerinde oluşturur.
    Önce admin DB'ye bağlanır, ardından CREATE DATABASE çalıştırır.
    """
    db_type = cfg.get("db_type", "sqlite")
    db_name = cfg.get("database", "").strip()
    if db_type == "sqlite" or not db_name:
        return

    admin_db = _ADMIN_DB.get(db_type, "")
    admin_cfg = {**cfg, "database": admin_db}
    admin_url = _cfg.build_url(admin_cfg)
    args = _CONNECT_ARGS.get(db_type, {})

    # CREATE DATABASE transaction dışında çalışmalı — AUTOCOMMIT zorunlu
    admin_engine = create_engine(
        admin_url, echo=False,
        connect_args=args,
        isolation_level="AUTOCOMMIT",
    )
    try:
        with admin_engine.connect() as conn:
            if db_type == "postgresql":
                exists = conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :n"),
                    {"n": db_name}
                ).fetchone()
                if not exists:
                    conn.execute(text(f'CREATE DATABASE "{db_name}"'))
            elif db_type == "mysql":
                conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{db_name}`"))
            elif db_type == "mssql":
                exists = conn.execute(
                    text("SELECT 1 FROM sys.databases WHERE name = :n"),
                    {"n": db_name}
                ).fetchone()
                if not exists:
                    conn.execute(text(f"CREATE DATABASE [{db_name}]"))
    finally:
        admin_engine.dispose()


def test_connection(cfg: dict) -> tuple[bool, str]:
    """
    Verilen config ile bağlantıyı test eder.
    Veritabanı yoksa bunu açıkça belirtir.
    (ok, mesaj) döner.
    """
    try:
        url = _cfg.build_url(cfg)
        db_type = cfg.get("db_type", "sqlite")
        args = _CONNECT_ARGS.get(db_type, {})
        test_engine = create_engine(url, echo=False, connect_args=args)
        with test_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        test_engine.dispose()
        return True, "Bağlantı başarılı."
    except ModuleNotFoundError as e:
        mod = e.name or str(e)
        for key, hint in _DRIVER_HINTS.items():
            if key in mod:
                return False, hint
        return False, f"Gerekli Python paketi bulunamadı: {mod}"
    except Exception as e:
        msg = str(e)
        # Veritabanı bulunamadı hatası için özel mesaj
        if any(k in msg for k in ("explicitly specified database",
                                   "database", "does not exist",
                                   "Unknown database")):
            db_name = cfg.get("database", "")
            return False, (
                f"'{db_name}' veritabanı sunucuda bulunamadı.\n\n"
                "'Kaydet ve Bağlan'a bastıktan sonra 'Tabloları Oluştur' "
                "butonu ile veritabanını ve tabloları otomatik oluşturabilirsiniz."
            )
        return False, msg


def reconnect(cfg: dict) -> None:
    """
    Yeni bağlantı ayarlarıyla engine ve Session'ı yeniden oluşturur.
    Veritabanı yoksa önce oluşturur, ardından tabloları create_all ile kurar.
    """
    global engine, Session

    _ensure_database(cfg)

    url = _cfg.build_url(cfg)
    engine.dispose()
    engine  = create_engine(url, echo=False, pool_pre_ping=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)


def create_tables() -> None:
    """
    Mevcut engine üzerinde tüm tabloları oluşturur (yoksa).
    Veritabanı yoksa önce oluşturur. Şema güncellemelerini de uygular.
    """
    _ensure_database(_cfg.load())
    Base.metadata.create_all(engine)
    _upgrade_schema()


def clear_all_data() -> int:
    """
    Tüm tablolardaki verileri siler, tablo yapısını korur.
    Silinen toplam satır sayısını döner.
    """
    s = get_session()
    try:
        toplam = 0
        for table in reversed(Base.metadata.sorted_tables):
            sonuc = s.execute(table.delete())
            toplam += sonuc.rowcount
        s.commit()
        return toplam
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def backup_database(filepath: str) -> int:
    """
    Tüm tabloların verilerini JSON dosyasına yazar.
    Kaydedilen toplam satır sayısını döner.
    """
    def _serialize(val):
        if isinstance(val, (datetime, date, time)):
            return val.isoformat()
        return val

    s = get_session()
    try:
        yedek = {
            "__meta__": {
                "netyok_backup": True,
                "tarih": datetime.now().isoformat(),
                "tablolar": [],
            }
        }
        toplam = 0
        for table in Base.metadata.sorted_tables:
            satirlar = [
                {k: _serialize(v) for k, v in row._mapping.items()}
                for row in s.execute(table.select()).fetchall()
            ]
            yedek[table.name] = satirlar
            yedek["__meta__"]["tablolar"].append(table.name)
            toplam += len(satirlar)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(yedek, f, ensure_ascii=False, indent=2)
        return toplam
    finally:
        s.close()


def restore_database(filepath: str) -> int:
    """
    JSON yedek dosyasından veritabanını geri yükler.
    Mevcut veriler silinir, yedekteki veriler eklenir.
    Eklenen toplam satır sayısını döner.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        yedek = json.load(f)

    if not yedek.get("__meta__", {}).get("netyok_backup"):
        raise ValueError("Geçersiz yedek dosyası.")

    s = get_session()
    try:
        # FK kısıtları için ters sırada sil
        for table in reversed(Base.metadata.sorted_tables):
            s.execute(table.delete())
        s.commit()

        toplam = 0
        for table in Base.metadata.sorted_tables:
            satirlar = yedek.get(table.name, [])
            if satirlar:
                # Tip dönüşümleri: ISO string → Python tipi
                cols = {c.name: c.type for c in table.columns}
                donusturulmus = []
                for satir in satirlar:
                    yeni = {}
                    for k, v in satir.items():
                        if v is None:
                            yeni[k] = None
                        elif k in cols:
                            ct = cols[k]
                            ct_name = type(ct).__name__
                            try:
                                if ct_name == "Date":
                                    yeni[k] = date.fromisoformat(v)
                                elif ct_name == "Time":
                                    yeni[k] = time.fromisoformat(v)
                                elif ct_name == "DateTime":
                                    yeni[k] = datetime.fromisoformat(v)
                                else:
                                    yeni[k] = v
                            except (TypeError, ValueError):
                                yeni[k] = v
                        else:
                            yeni[k] = v
                    donusturulmus.append(yeni)
                s.execute(table.insert(), donusturulmus)
                toplam += len(donusturulmus)
        s.commit()
        return toplam
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def generate_migration_files(output_dir: str) -> list[str]:
    """
    Desteklenen tüm veritabanı türleri için DDL SQL dosyaları oluşturur.
    Oluşturulan dosya yollarının listesini döner.
    """
    from sqlalchemy.schema import CreateTable
    from sqlalchemy.dialects import (
        sqlite      as d_sqlite,
        postgresql  as d_pg,
        mysql       as d_mysql,
        mssql       as d_mssql,
    )

    dialects = [
        ("sqlite",     d_sqlite.dialect()),
        ("postgresql", d_pg.dialect()),
        ("mysql",      d_mysql.dialect()),
        ("mssql",      d_mssql.dialect()),
    ]

    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    olusturulanlar: list[str] = []

    for name, dialect in dialects:
        satirlar = [
            f"-- NetYok Migration — {name.upper()}",
            f"-- Oluşturulma tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
            "",
        ]
        for table in Base.metadata.sorted_tables:
            ddl = str(CreateTable(table).compile(dialect=dialect))
            satirlar.append(ddl.strip() + ";")
            satirlar.append("")

        dosya_yolu = os.path.join(output_dir, f"migration_{name}_{ts}.sql")
        with open(dosya_yolu, "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar))
        olusturulanlar.append(dosya_yolu)

    return olusturulanlar
