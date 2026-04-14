import sys
import os

# PyInstaller ile paketlendiğinde kaynak dizini
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

os.chdir(os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, 'frozen', False) else __file__
)))

from PyQt6.QtWidgets import QApplication, QStyleFactory
from PyQt6.QtGui import QFont
from database import init_db
from ui.main_window import MainWindow


def main():
    init_db()

    app = QApplication(sys.argv)
    app.setApplicationName("NetYok")
    app.setOrganizationName("NetYok")

    # Fusion stili — macOS/Windows/Linux'ta tutarlı görünüm sağlar
    app.setStyle(QStyleFactory.create("Fusion"))

    # Yazı tipi (macOS'ta SF Pro, Windows'ta Segoe UI)
    import platform
    if platform.system() == "Darwin":
        font = QFont(".AppleSystemUIFont", 13)
    else:
        font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Stil
    qss_path = os.path.join(BASE_DIR, "styles", "app.qss")
    if os.path.exists(qss_path):
        with open(qss_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
