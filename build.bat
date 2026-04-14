@echo off
REM Windows için .exe dosyası oluşturur

echo === NetYok Build Baslıyor ===

REM Temizle
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM PyInstaller ile paketle
.venv\Scripts\pyinstaller.exe netyok.spec --clean --noconfirm

echo.
echo === Build Tamamlandi ===
echo Calistirilab dosya: dist\NetYok.exe
pause
