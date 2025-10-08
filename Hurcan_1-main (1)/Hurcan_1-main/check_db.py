import sqlite3
import os
from src.utils.path_manager import PathManager
from src.database.db_manager import DatabaseManager

def check_database():
    try:
        # Database Manager'ı başlat
        db = DatabaseManager()
        
        print("\nVeritabanı temizleme işlemi başlatılıyor...")
        
        # Tekrar eden kayıtları temizle
        deleted_count = db.clean_duplicate_records()
        print(f"Tekrar eden {deleted_count} kayıt temizlendi.")
        
        # Ekip adlarını birleştir
        db.merge_team_names()
        print("Ekip adları birleştirildi.")
        
        # Veritabanı yolunu al
        path_manager = PathManager()
        db_path = path_manager.get_path("data", "db")
        
        print(f"\nVeritabanı yolu: {db_path}")
        
        # Veritabanı bağlantısı
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tablo yapısını kontrol et
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='jcl_teams'")
        table_schema = cursor.fetchone()
        print("\nTablo yapısı:")
        print(table_schema[0] if table_schema else "Tablo bulunamadı!")
        
        # Kayıt sayısını kontrol et
        cursor.execute("SELECT COUNT(*) FROM jcl_teams")
        count = cursor.fetchone()[0]
        print(f"\nToplam kayıt sayısı: {count}")
        
        # Tüm kayıtları ekip adına göre sıralı listele
        print("\nTüm Kayıtlar (Ekip adına göre sıralı):")
        print("-" * 70)
        print(f"{'ID':<5} {'JCL ADI':<15} {'EKİP ADI':<30} {'GÜNCELLEME':<20}")
        print("-" * 70)
        
        cursor.execute("""
            SELECT id, jcl_name, team_name, updated_at 
            FROM jcl_teams 
            ORDER BY team_name, jcl_name
        """)
        
        for row in cursor.fetchall():
            print(f"{row[0]:<5} {row[1]:<15} {row[2]:<30} {row[3]:<20}")
        
        print("-" * 70)
        
        # Benzersiz JCL sayısı
        cursor.execute("SELECT COUNT(DISTINCT jcl_name) FROM jcl_teams")
        unique_jcl = cursor.fetchone()[0]
        print(f"\nBenzersiz JCL sayısı: {unique_jcl}")
        
        # Benzersiz ekip sayısı
        cursor.execute("SELECT COUNT(DISTINCT team_name) FROM jcl_teams")
        unique_team = cursor.fetchone()[0]
        print(f"Benzersiz ekip sayısı: {unique_team}")
        
        # Ekiplere göre JCL sayıları
        print("\nEkiplere göre JCL dağılımı:")
        print("-" * 50)
        print(f"{'EKİP ADI':<30} {'JCL SAYISI':<10}")
        print("-" * 50)
        
        cursor.execute("""
            SELECT team_name, COUNT(*) as jcl_count
            FROM jcl_teams
            GROUP BY team_name
            ORDER BY jcl_count DESC, team_name
        """)
        
        for row in cursor.fetchall():
            print(f"{row[0]:<30} {row[1]:<10}")
            
        conn.close()
        
    except Exception as e:
        print(f"Hata oluştu: {str(e)}")
    finally:
        if 'db' in locals():
            db.close()

if __name__ == "__main__":
    check_database() 