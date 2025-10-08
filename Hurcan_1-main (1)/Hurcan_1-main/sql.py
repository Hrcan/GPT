import sqlite3
import os
from src.utils.path_manager import PathManager

def update_database():
    try:
        # Veritabanı yolunu al
        path_manager = PathManager()
        db_path = path_manager.get_path("data", "db")
        
        print(f"\nVeritabanı yolu: {db_path}")
        
        # Veritabanı bağlantısı
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Mevcut tabloyu yedekle
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jcl_teams_backup AS 
            SELECT * FROM jcl_teams
        """)
        
        # Eski tabloyu sil
        cursor.execute("DROP TABLE jcl_teams")
        
        # Yeni tablo oluştur
        cursor.execute('''
            CREATE TABLE jcl_teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                jcl_name TEXT NOT NULL,
                team_name TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(jcl_name, team_name)
            )
        ''')
        
        # Yedekteki verileri geri yükle
        cursor.execute("""
            INSERT INTO jcl_teams (jcl_name, team_name)
            SELECT jcl_name, team_name FROM jcl_teams_backup
        """)
        
        # Yedek tabloyu sil
        cursor.execute("DROP TABLE jcl_teams_backup")
        
        conn.commit()
        print("\nVeritabanı başarıyla güncellendi!")
        
        conn.close()
        
    except Exception as e:
        print(f"Hata oluştu: {str(e)}")

if __name__ == "__main__":
    update_database()