import sqlite3
from typing import Dict, List, Union
import logging
import os
from src.utils.path_manager import PathManager

class DatabaseHandler:
    def __init__(self, db_path: str = None):
        """Veritabanı bağlantısını başlatır"""
        try:
            # Path Manager ile doğru veritabanı yolunu al
            if db_path is None:
                path_manager = PathManager()
                self.db_path = path_manager.get_path("data", "db")
            else:
                self.db_path = db_path
                
            self.logger = logging.getLogger(__name__)
            
            # Veritabanı dizinini oluştur
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            # Bağlantıyı kapat ve dosyayı serbest bırak
            self._close_existing_connections()
            
            # Yeni bağlantı oluştur
            self.conn = sqlite3.connect(self.db_path, timeout=20)
            self.cursor = self.conn.cursor()
            
            # Tabloyu oluştur
            self._create_tables()
            print(f"Veritabanı başarıyla başlatıldı: {self.db_path}")
            
        except Exception as e:
            print(f"Veritabanı başlatma hatası: {str(e)}")
            self._safe_close()
            raise

    def _close_existing_connections(self):
        """Mevcut bağlantıları güvenli bir şekilde kapatır"""
        try:
            if hasattr(self, 'cursor') and self.cursor:
                self.cursor.close()
            if hasattr(self, 'conn') and self.conn:
                self.conn.close()
        except Exception as e:
            print(f"Bağlantı kapatma hatası: {str(e)}")

    def _safe_close(self):
        """Bağlantıyı güvenli bir şekilde kapatır"""
        try:
            if hasattr(self, 'cursor') and self.cursor:
                self.cursor.close()
            if hasattr(self, 'conn') and self.conn:
                self.conn.commit()
                self.conn.close()
        except Exception as e:
            print(f"Bağlantı kapatma hatası: {str(e)}")

    def _create_tables(self):
        """Gerekli tabloları oluşturur"""
        try:
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS jcl_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    jcl TEXT NOT NULL,
                    ekip TEXT NOT NULL,
                    dosya TEXT,
                    tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            self.conn.commit()
            print("Tablo başarıyla oluşturuldu")
        except Exception as e:
            print(f"Tablo oluşturma hatası: {str(e)}")
            raise
    
    def save_jcl_data(self, data):
        """JCL verilerini veritabanına kaydeder"""
        try:
            if isinstance(data, dict):
                # Eğer data bir dictionary ise
                jcl_ekip_map = data.get('jcl_ekip_map', {})
                dosya = data.get('file_name', '')
                
                for jcl, ekipler in jcl_ekip_map.items():
                    if isinstance(ekipler, set):
                        for ekip in ekipler:
                            self.cursor.execute(
                                'INSERT INTO jcl_data (jcl, ekip, dosya) VALUES (?, ?, ?)',
                                (str(jcl).strip(), str(ekip).strip(), dosya)
                            )
                    else:
                        self.cursor.execute(
                            'INSERT INTO jcl_data (jcl, ekip, dosya) VALUES (?, ?, ?)',
                            (str(jcl).strip(), str(ekipler).strip(), dosya)
                        )
            
            elif isinstance(data, list):
                # Eğer data bir liste ise
                for item in data:
                    if isinstance(item, dict):
                        jcl = item.get('jcl', '')
                        ekip = item.get('ekip', '')
                        dosya = item.get('dosya', '')
                        
                        self.cursor.execute(
                            'INSERT INTO jcl_data (jcl, ekip, dosya) VALUES (?, ?, ?)',
                            (str(jcl).strip(), str(ekip).strip(), dosya)
                        )
            
            self.conn.commit()
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"Veritabanı kayıt hatası: {str(e)}")
            return False
    
    def get_all_jcl_data(self) -> List[Dict]:
        """Tüm JCL verilerini getirir"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT j.jcl_name, GROUP_CONCAT(t.team_name, ' | ') as teams
                    FROM jcl_list j
                    LEFT JOIN jcl_team_relation r ON j.id = r.jcl_id
                    LEFT JOIN team_list t ON r.team_id = t.id
                    GROUP BY j.jcl_name
                    ORDER BY j.jcl_name
                ''')
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'jcl': row[0],
                        'teams': row[1]
                    })
                
                return results
                
        except Exception as e:
            self.logger.error(f"Veri getirme hatası: {str(e)}")
            raise
    
    def __del__(self):
        """Destructor - nesne silinirken bağlantıyı kapat"""
        self._safe_close()

    def close(self):
        """Manuel olarak bağlantıyı kapatmak için"""
        self._safe_close() 