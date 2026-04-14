"""macOS Fusion style için güvenli UI yardımcıları.

setStyleSheet() container widget'lara uygulandığında macOS'ta
child QPushButton'ların stilini bozuyor. Bu modül:
  - _bg()      → QPalette ile arka plan (cascade yok)
  - _btn()     → tam inline stil ile QPushButton
  - _btn_icon() → küçük ikon buton
  - _sep()     → 1px ayırıcı çizgi
"""

from PyQt6.QtWidgets import QWidget, QFrame, QPushButton
from PyQt6.QtGui import QColor, QPalette


def _bg(widget: QWidget, hex_color: str) -> None:
    """setStyleSheet olmadan arka plan — child widget'lara cascade yapmaz."""
    pal = widget.palette()
    for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base):
        pal.setColor(role, QColor(hex_color))
    widget.setPalette(pal)
    widget.setAutoFillBackground(True)


def _btn(text: str, bg: str, hover: str, pressed: str,
         fg: str = "white", h: int = 34, w: int | None = None,
         border: str | None = None, fs: int = 13, fw: int = 600,
         radius: int = 6) -> QPushButton:
    """Tam inline stil ile QPushButton — parent stylesheet'tan bağımsız."""
    border_css = "none" if not border else f"1.5px solid {border}"
    style = (
        f"QPushButton {{ background-color:{bg}; color:{fg};"
        f" border:{border_css}; border-radius:{radius}px;"
        f" font-size:{fs}px; font-weight:{fw}; }}"
        f"QPushButton:hover   {{ background-color:{hover}; }}"
        f"QPushButton:pressed {{ background-color:{pressed}; }}"
        f"QPushButton:disabled {{ background-color:#b0bec5; color:#78909c; }}"
    )
    btn = QPushButton(text)
    btn.setFixedHeight(h)
    if w:
        btn.setFixedWidth(w)
    btn.setStyleSheet(style)
    return btn


def _btn_icon(text: str, bg: str, hover: str, pressed: str,
              size: int = 24) -> QPushButton:
    """Küçük kare ikon buton."""
    style = (
        f"QPushButton {{ background-color:{bg}; color:white; border:none;"
        f" border-radius:4px; font-size:11px; font-weight:700; }}"
        f"QPushButton:hover   {{ background-color:{hover}; }}"
        f"QPushButton:pressed {{ background-color:{pressed}; }}"
    )
    btn = QPushButton(text)
    btn.setFixedSize(size, size)
    btn.setStyleSheet(style)
    return btn


def _sep(color: str = "#dde1e7", vertical: bool = False) -> QFrame:
    """1px ince ayırıcı çizgi."""
    f = QFrame()
    if vertical:
        f.setFixedWidth(1)
    else:
        f.setFixedHeight(1)
    _bg(f, color)
    return f
