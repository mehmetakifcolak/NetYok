"""
Uygulama yapılandırma yöneticisi.
Ayarları config.json dosyasında saklar.
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULTS = {
    "db_type":     "sqlite",
    "sqlite_path": os.path.join(BASE_DIR, "netyok.db"),
    "host":        "localhost",
    "port":        5432,
    "database":    "",
    "username":    "",
    "password":    "",
}

# Port defaults per DB type
PORT_DEFAULTS = {
    "postgresql": 5432,
    "mysql":      3306,
    "mssql":      1433,
}


def load() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Eksik anahtarları tamamla
            for k, v in DEFAULTS.items():
                data.setdefault(k, v)
            return data
        except Exception:
            pass
    return dict(DEFAULTS)


def save(cfg: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def build_url(cfg: dict) -> str:
    """SQLAlchemy bağlantı URL'si oluşturur."""
    t = cfg.get("db_type", "sqlite")

    if t == "sqlite":
        path = cfg.get("sqlite_path", DEFAULTS["sqlite_path"])
        return f"sqlite:///{path}"

    host = cfg.get("host", "localhost")
    port = cfg.get("port", PORT_DEFAULTS.get(t, 5432))
    db   = cfg.get("database", "")
    user = cfg.get("username", "")
    pw   = cfg.get("password", "")

    if t == "postgresql":
        return f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{db}"
    if t == "mysql":
        return f"mysql+pymysql://{user}:{pw}@{host}:{port}/{db}"
    if t == "mssql":
        return f"mssql+pymssql://{user}:{pw}@{host}:{port}/{db}"

    raise ValueError(f"Bilinmeyen veritabanı türü: {t}")
