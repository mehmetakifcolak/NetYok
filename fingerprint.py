"""
Parmak izi cihazı entegrasyonu - ZKTeco protokolü
pyzk kütüphanesi ile ZKTeco cihazlarına bağlanır.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def get_zk_connection(ip, port=4370, timeout=10):
    """ZKTeco cihazına bağlantı kurar."""
    try:
        from zk import ZK
        zk = ZK(ip, port=port, timeout=timeout, password=0, force_udp=False, ommit_ping=False)
        conn = zk.connect()
        return conn, zk
    except ImportError:
        raise RuntimeError("pyzk kütüphanesi yüklü değil. 'pip install pyzk' ile yükleyin.")
    except Exception as e:
        raise RuntimeError(f"Cihaza bağlanılamadı ({ip}:{port}): {str(e)}")


def test_connection(ip, port=4370):
    """Cihaz bağlantısını test eder."""
    try:
        conn, zk = get_zk_connection(ip, port, timeout=5)
        info = {
            "firmware": conn.get_firmware_version(),
            "seri_no": conn.get_serialnumber(),
            "platform": conn.get_platform(),
            "kullanici_sayisi": len(conn.get_users()),
        }
        conn.disconnect()
        return True, info
    except Exception as e:
        return False, str(e)


def get_users_from_device(ip, port=4370):
    """Cihazdaki tüm kullanıcıları çeker."""
    conn, zk = get_zk_connection(ip, port)
    try:
        users = conn.get_users()
        result = []
        for user in users:
            result.append({
                "uid": user.uid,
                "user_id": user.user_id,
                "name": user.name,
                "privilege": user.privilege,
            })
        return result
    finally:
        conn.disconnect()


def get_attendance_logs(ip, port=4370, clear_after=False):
    """
    Cihazdaki devam/giriş kayıtlarını çeker.
    clear_after=True ise çektikten sonra cihazdan siler.
    """
    conn, zk = get_zk_connection(ip, port)
    try:
        attendance = conn.get_attendance()
        result = []
        for record in attendance:
            result.append({
                "user_id": record.user_id,
                "timestamp": record.timestamp,
                "status": record.status,
                "punch": record.punch,
            })
        if clear_after:
            conn.clear_attendance()
        return result
    finally:
        conn.disconnect()


def enroll_user(ip, port, uid, user_id, name, privilege=0):
    """Cihaza yeni kullanıcı kaydeder."""
    conn, zk = get_zk_connection(ip, port)
    try:
        conn.set_user(uid=uid, name=name, privilege=privilege, user_id=str(user_id))
        return True, "Kullanıcı cihaza kaydedildi."
    except Exception as e:
        return False, str(e)
    finally:
        conn.disconnect()


def delete_user_from_device(ip, port, uid):
    """Cihazdan kullanıcı siler."""
    conn, zk = get_zk_connection(ip, port)
    try:
        conn.delete_user(uid=uid)
        return True, "Kullanıcı cihazdan silindi."
    except Exception as e:
        return False, str(e)
    finally:
        conn.disconnect()


def sync_attendance_to_db(ip, port, db_session, Kisi, Okuma):
    """
    Cihazdaki parmak izi okuma kayıtlarını veritabanına aktarır.
    TC numarasını user_id olarak kullanır.
    """
    from database import Okuma as OkumaModel

    try:
        records = get_attendance_logs(ip, port)
        synced = 0
        errors = []

        for record in records:
            try:
                kisi = Kisi.query.filter_by(tc_no=str(record["user_id"])).first()
                if not kisi:
                    errors.append(f"TC {record['user_id']} bulunamadı")
                    continue

                # Aynı kayıt daha önce eklenmiş mi kontrol et
                mevcut = OkumaModel.query.filter_by(
                    kisi_id=kisi.id,
                    okuma_zamani=record["timestamp"]
                ).first()

                if not mevcut:
                    okuma = OkumaModel(
                        kisi_id=kisi.id,
                        cihaz_id=f"{ip}:{port}",
                        okuma_zamani=record["timestamp"],
                        durum="basarili"
                    )
                    db_session.add(okuma)
                    synced += 1

            except Exception as e:
                errors.append(str(e))

        db_session.commit()
        return synced, errors

    except Exception as e:
        return 0, [str(e)]
