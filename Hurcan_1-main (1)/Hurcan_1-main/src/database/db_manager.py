import sqlite3
from typing import Dict, List, Set, Union, Tuple
import os
import logging
from src.utils.path_manager import PathManager

class DatabaseManager:
    def __init__(self):
        """Veritabanı bağlantısını başlatır"""
        try:
            self.path_manager = PathManager()
            self.db_path = self.path_manager.get_path("data", "db")
            
            # Veritabanı klasörünü oluştur
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            # Bağlantıyı oluştur
            self.conn = sqlite3.connect(self.db_path)
            self.cursor = self.conn.cursor()
            
            # Tabloları oluştur
            self.create_tables()
            
        except Exception as e:
            logging.error(f"Veritabanı başlatma hatası: {str(e)}")
            raise

    def create_tables(self):
        """Gerekli tabloları oluşturur"""
        try:
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS jcl_teams (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    jcl_name TEXT NOT NULL,
                    team_name TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(jcl_name, team_name)
                )
            ''')
            self.conn.commit()
        except Exception as e:
            logging.error(f"Tablo oluşturma hatası: {str(e)}")
            raise

    def save_jcl_data(self, jcl_name: str, team_name: str) -> bool:
        """JCL verilerini veritabanına kaydeder. Aynı JCL için yeni ekip adını ekler."""
        try:
            # Önce bu JCL için mevcut ekipleri kontrol et
            self.cursor.execute("""
                SELECT team_name FROM jcl_teams 
                WHERE jcl_name = ?
            """, (jcl_name,))
            
            existing_teams = self.cursor.fetchall()
            existing_team_names = set(team[0] for team in existing_teams)
            
            # Yeni ekip adını ekle
            if team_name not in existing_team_names:
                # Mevcut ekip isimleri varsa, yeni ekibi ekle
                if existing_team_names:
                    combined_teams = " | ".join(sorted(existing_team_names | {team_name}))
                    
                    # Mevcut kaydı güncelle
                    self.cursor.execute("""
                        UPDATE jcl_teams 
                        SET team_name = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE jcl_name = ?
                    """, (combined_teams, jcl_name))
                else:
                    # İlk kayıt
                    self.cursor.execute("""
                        INSERT INTO jcl_teams (jcl_name, team_name)
                        VALUES (?, ?)
                    """, (jcl_name, team_name))
                
                self.conn.commit()
                print(f"JCL: {jcl_name} için ekip güncellendi/eklendi: {team_name}")
                
            return True
            
        except Exception as e:
            print(f"Kayıt hatası: {str(e)}")
            return False

    def save_bulk_jcl_data(self, jcl_data: List[Dict[str, str]]) -> bool:
        """Birden fazla JCL verisini toplu olarak kaydeder"""
        try:
            # Verileri toplu olarak kaydet
            self.cursor.executemany("""
                INSERT OR REPLACE INTO jcl_teams (jcl_name, team_name)
                VALUES (?, ?)
            """, [(data['jcl_name'], data['team_name']) for data in jcl_data])
            
            self.conn.commit()
            return True
            
        except Exception as e:
            logging.error(f"Toplu kayıt hatası: {str(e)}")
            return False

    def search_jcl(self, search_term: str) -> List[Tuple[str, str, str]]:
        """JCL adına göre arama yapar ve benzersiz sonuçlar döndürür"""
        try:
            search_pattern = f"%{search_term.upper()}%"
            
            self.cursor.execute("""
                SELECT jcl_name, GROUP_CONCAT(team_name, ' | ') as teams, MAX(updated_at) as last_update
                FROM jcl_teams 
                WHERE UPPER(jcl_name) LIKE ?
                GROUP BY jcl_name
                ORDER BY jcl_name ASC
            """, (search_pattern,))
            
            results = []
            for row in self.cursor.fetchall():
                jcl_name = row[0]
                # Tekrar eden ekip isimlerini temizle ve sırala
                team_names = sorted(set(name.strip() for name in row[1].split('|')))
                updated_at = row[2]
                
                # Ekip isimlerini birleştir
                sorted_teams = " | ".join(team_names)
                
                results.append((jcl_name, sorted_teams, updated_at))
            
            return results
            
        except Exception as e:
            print(f"Arama hatası: {str(e)}")
            return []

    def get_all_jcl(self) -> List[Tuple[str, str, str]]:
        """Tüm JCL kayıtlarını benzersiz olarak getirir"""
        try:
            self.cursor.execute("""
                SELECT jcl_name, GROUP_CONCAT(team_name, ' | ') as teams, MAX(updated_at) as last_update
                FROM jcl_teams 
                GROUP BY jcl_name
                ORDER BY jcl_name ASC
            """)
            
            results = []
            for row in self.cursor.fetchall():
                jcl_name = row[0]
                # Tekrar eden ekip isimlerini temizle ve sırala
                team_names = sorted(set(name.strip() for name in row[1].split('|')))
                updated_at = row[2]
                
                # Ekip isimlerini birleştir
                sorted_teams = " | ".join(team_names)
                
                results.append((jcl_name, sorted_teams, updated_at))
            
            return results
            
        except Exception as e:
            print(f"Veri getirme hatası: {str(e)}")
            return []

    def clear_database(self) -> bool:
        """Veritabanındaki tüm kayıtları siler"""
        try:
            # Tüm kayıtları sil
            self.cursor.execute("DELETE FROM jcl_teams")
            
            # Otomatik artan ID'yi sıfırla
            self.cursor.execute("DELETE FROM sqlite_sequence WHERE name='jcl_teams'")
            
            # Değişiklikleri kaydet
            self.conn.commit()
            
            return True
            
        except Exception as e:
            print(f"Temizleme hatası: {str(e)}")
            return False

    def close(self):
        """Veritabanı bağlantısını kapatır"""
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()

    def __del__(self):
        """Destructor - nesne silinirken bağlantıyı kapat"""
        self.close()

    def clean_duplicate_records(self):
        """Aynı JCL ve ekip adına sahip tekrar eden kayıtları temizler"""
        try:
            # Önce tekrar eden kayıtları tespit et
            self.cursor.execute("""
                WITH DuplicateCTE AS (
                    SELECT id,
                           jcl_name,
                           team_name,
                           ROW_NUMBER() OVER (
                               PARTITION BY jcl_name, team_name
                               ORDER BY updated_at DESC
                           ) as row_num
                    FROM jcl_teams
                )
                DELETE FROM jcl_teams
                WHERE id IN (
                    SELECT id 
                    FROM DuplicateCTE 
                    WHERE row_num > 1
                )
            """)
            
            # Değişiklikleri kaydet
            self.conn.commit()
            
            # Silinen kayıt sayısını döndür
            return self.cursor.rowcount
            
        except Exception as e:
            print(f"Tekrar eden kayıtları temizleme hatası: {str(e)}")
            return 0

    def merge_team_names(self):
        """Aynı JCL için farklı ekip adlarını birleştirir"""
        try:
            # Geçici tablo oluştur
            self.cursor.execute("""
                CREATE TEMP TABLE temp_teams AS
                SELECT jcl_name,
                       GROUP_CONCAT(DISTINCT team_name) as merged_teams,
                       MAX(updated_at) as last_update
                FROM jcl_teams
                GROUP BY jcl_name
            """)
            
            # Ana tabloyu güncelle
            self.cursor.execute("""
                UPDATE jcl_teams
                SET team_name = (
                    SELECT merged_teams
                    FROM temp_teams
                    WHERE temp_teams.jcl_name = jcl_teams.jcl_name
                ),
                updated_at = (
                    SELECT last_update
                    FROM temp_teams
                    WHERE temp_teams.jcl_name = jcl_teams.jcl_name
                )
                WHERE EXISTS (
                    SELECT 1
                    FROM temp_teams
                    WHERE temp_teams.jcl_name = jcl_teams.jcl_name
                )
            """)
            
            # Tekrar eden kayıtları temizle
            self.cursor.execute("""
                DELETE FROM jcl_teams
                WHERE id NOT IN (
                    SELECT MIN(id)
                    FROM jcl_teams
                    GROUP BY jcl_name
                )
            """)
            
            # Geçici tabloyu sil
            self.cursor.execute("DROP TABLE temp_teams")
            
            # Değişiklikleri kaydet
            self.conn.commit()
            
        except Exception as e:
            print(f"Ekip adlarını birleştirme hatası: {str(e)}")
            self.conn.rollback()

    def get_team_by_jcl(self, jcl_name: str) -> str:
        """
        JCL adına göre ekip adını getirir
        
        Args:
            jcl_name (str): JCL adı
            
        Returns:
            str: Ekip adı veya boş string
        """
        try:
            query = """
                SELECT team_name 
                FROM jcl_teams 
                WHERE UPPER(jcl_name) = UPPER(?) 
                ORDER BY updated_at DESC 
                LIMIT 1
            """
            
            cursor = self.conn.cursor()
            cursor.execute(query, (jcl_name,))
            result = cursor.fetchone()
            
            return result[0] if result else ""
            
        except Exception as e:
            self.logger.error(f"JCL için ekip adı arama hatası: {str(e)}")
            return ""

    def get_jcl_info(self, jcl_name: str) -> tuple:
        """
        JCL'in tüm bilgilerini getirir
        
        Args:
            jcl_name (str): JCL adı
            
        Returns:
            tuple: (jcl_name, team_name, updated_at) veya None
        """
        try:
            query = """
                SELECT jcl_name, team_name, updated_at 
                FROM jcl_teams 
                WHERE UPPER(jcl_name) = UPPER(?) 
                ORDER BY updated_at DESC 
                LIMIT 1
            """
            
            cursor = self.conn.cursor()
            cursor.execute(query, (jcl_name,))
            result = cursor.fetchone()
            
            if result:
                return result
            else:
                # JCL bulunamadıysa, ekip adını get_team_by_jcl ile deneyelim
                team_name = self.get_team_by_jcl(jcl_name)
                from datetime import datetime
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                return (jcl_name, team_name, current_time)
            
        except Exception as e:
            self.logger.error(f"JCL bilgisi getirme hatası: {str(e)}")
            return None
