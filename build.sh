#!/bin/bash
# macOS için .app paketi oluşturur
# Windows'ta build.bat kullanın

echo "=== NetYok Build Başlıyor ==="

# Temizle
rm -rf dist/ build/

# PyInstaller ile paketle
.venv/bin/pyinstaller netyok.spec --clean --noconfirm

echo ""
echo "=== Build Tamamlandı ==="
echo "Çalıştırılabilir dosya: dist/NetYok"
