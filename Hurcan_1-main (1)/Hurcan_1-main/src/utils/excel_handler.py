import os
import sys

# Proje kök dizinini Python yoluna ekle
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(project_root)

import pandas as pd
from typing import Dict, List, Tuple
import logging
from openpyxl import load_workbook
from src.utils.db_handler import DatabaseHandler
from tkinter import messagebox
from src.database.db_manager import DatabaseManager
from src.utils.path_manager import PathManager

class ExcelHandler:
    def __init__(self):
        """Excel işlemleri için gerekli başlatma işlemleri"""
        self.db = DatabaseManager()
        self.path_manager = PathManager()
        self.logger = logging.getLogger(__name__)

    def analyze_excel(self, file_path: str) -> List[Dict]:
        """Excel dosyasını analiz eder ve JCL-Ekip eşleşmelerini döndürür"""
        try:
            print(f"\nDosya analiz ediliyor: {file_path}")
            workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
            
            results = []
            total_jcl_count = 0
            
            for sheet in workbook.sheetnames:
                print(f"\nSheet analiz ediliyor: {sheet}")
                worksheet = workbook[sheet]
                
                # Başlık satırını bul
                jcl_col = None
                ekip_col = None
                
                # İlk satırı kontrol et
                first_row = next(worksheet.iter_rows())
                for i, cell in enumerate(first_row):
                    cell_value = str(cell.value).upper() if cell.value else ''
                    
                    if 'JCL ADI' in cell_value:
                        jcl_col = i
                        print(f"JCL kolonu bulundu: {cell_value}")
                    elif 'SORUMLU EKIP' in cell_value:
                        ekip_col = i
                        print(f"Ekip kolonu bulundu: {cell_value}")
                
                if jcl_col is None or ekip_col is None:
                    print(f"Gerekli kolonlar bulunamadı: {sheet}")
                    continue
                
                # Veri satırlarını işle
                for row in worksheet.iter_rows(min_row=2):
                    jcl = str(row[jcl_col].value).strip() if row[jcl_col].value else None
                    ekip = str(row[ekip_col].value).strip() if row[ekip_col].value else None
                    
                    # Geçersiz verileri filtrele
                    if not jcl or not ekip:
                        continue
                        
                    # Sayısal değerleri ve "Toplam" satırlarını atla
                    if jcl.isdigit() or 'TOPLAM' in jcl.upper():
                        continue
                    
                    # JCL formatını kontrol et
                    if not (jcl.startswith('P') or jcl.startswith('T') or jcl.startswith('B') or 
                           jcl.startswith('M') or jcl.startswith('I') or jcl.startswith('C') or
                           jcl.startswith('R')):
                        continue
                        
                    total_jcl_count += 1
                    ekip = self._standardize_team_name(ekip)
                    
                    print(f"JCL bulundu: {jcl} - Ekip: {ekip}")
                    
                    results.append({
                        'jcl_name': jcl.upper(),
                        'team_name': ekip
                    })
            
            print(f"\nAnaliz tamamlandı - Toplam JCL: {total_jcl_count}, Benzersiz: {len(results)}")
            return results
            
        except Exception as e:
            print(f"Excel analiz hatası: {str(e)}")
            self.logger.error(f"Excel analiz hatası: {str(e)}")
            raise

    def _analyze_sheet(self, df: pd.DataFrame) -> Dict:
        """Tek bir sheet'i analiz eder"""
        try:
            # JCL ve Ekip kolonlarını bul
            jcl_col = self._find_column(df, ['Jcl Adı', 'JCL ADI', 'JCL'])
            ekip_col = self._find_column(df, ['Sorumlu Ekip', 'SORUMLU EKIP', 'EKİP'])
            
            if not jcl_col or not ekip_col:
                raise ValueError("JCL veya Ekip kolonu bulunamadı")
            
            # Boş satırları temizle
            df = df.dropna(subset=[jcl_col, ekip_col])
            
            # JCL-Ekip eşleşmelerini topla
            jcl_ekip_map = {}
            for _, row in df.iterrows():
                jcl = str(row[jcl_col]).strip().upper()
                ekip = str(row[ekip_col]).strip()
                jcl_ekip_map[jcl] = ekip
            
            return {
                'total_rows': len(df),
                'jcl_list': list(jcl_ekip_map.keys()),
                'jcl_ekip_map': jcl_ekip_map
            }
            
        except Exception as e:
            self.logger.error(f"Sheet analizi sırasında hata: {str(e)}")
            raise

    def _find_column(self, df: pd.DataFrame, possible_names: List[str]) -> str:
        """Verilen isimlerden birine sahip kolonu bulur"""
        for col in df.columns:
            if any(name.lower() in str(col).lower() for name in possible_names):
                return col
        return None

    def get_sheet_names(self, file_path: str) -> List[str]:
        """Excel dosyasındaki sheet isimlerini döndürür"""
        try:
            excel_data = pd.read_excel(file_path, sheet_name=None)
            return list(excel_data.keys())
        except Exception as e:
            self.logger.error(f"Sheet isimleri alınırken hata: {str(e)}")
            raise

    def _standardize_team_name(self, team_name: str) -> str:
        """Ekip isimlerini standart formata çevirir"""
        team_name = str(team_name).strip()
        
        # Özel durumlar için mapping
        team_mapping = {
            "Ana Sistemler SMS": "AnaSistemlerSMS",
            "Ana Sistemler VTS": "AnaSistemlerVTS",
            "Ana Sistemler TIS": "AnaSistemlerTIS",
            "Ana Sistemler ISS": "AnaSistemlerISS",
            "MF Networking": "MFNetworking",
            "Sistem Güvenliği": "SistemGuvenligi"
        }
        
        return team_mapping.get(team_name, team_name)

    def process_excel_files(self):
        """Excel dosyalarını işler ve veritabanına kaydeder"""
        try:
            total_unique_jcls = set()  # Benzersiz JCL'leri tutacak set
            
            # Excel dosyalarını bul
            excel_files = self._find_excel_files()
            
            if not excel_files:
                self.logger.warning("İşlenecek Excel dosyası bulunamadı!")
                return
                
            for excel_file in excel_files:
                try:
                    # Excel'i oku ve verileri al
                    df = pd.read_excel(excel_file)
                    
                    # Sütun isimlerini kontrol et ve düzelt
                    df = self._validate_columns(df)
                    
                    if df is not None and not df.empty:
                        # Verileri işle
                        jcl_data = self._process_data(df)
                        
                        # Mevcut JCL'leri sete ekle
                        current_jcls = {jcl[0] for jcl in jcl_data}
                        total_unique_jcls.update(current_jcls)
                        
                        # Veritabanına kaydet
                        self.db.save_jcl_data(jcl_data)
                        
                        self.logger.info(f"Excel analizi tamamlandı: {excel_file}")
                        
                except Exception as e:
                    self.logger.error(f"Excel dosyası işlenirken hata: {str(e)}")
                    continue
                    
            # Toplam benzersiz JCL sayısını göster
            messagebox.showinfo("Başarılı", f"Toplam {len(total_unique_jcls)} benzersiz JCL kaydedildi")
            self.logger.info(f"Toplam {len(total_unique_jcls)} benzersiz JCL kaydedildi")
            
        except Exception as e:
            error_msg = f"Excel dosyaları işlenirken hata: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _find_excel_files(self) -> List[str]:
        """Excel dosyalarını bulur"""
        excel_dir = self.path_manager.get_path("data", "excel")
        excel_files = []
        
        for file in os.listdir(excel_dir):
            if file.endswith(('.xlsx', '.xls')):
                excel_files.append(os.path.join(excel_dir, file))
                
        return excel_files

    def _validate_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Excel sütunlarını kontrol eder ve düzeltir"""
        required_columns = {'JCL ADI', 'EKIP ADI'}
        
        # Sütun isimlerini büyük harfe çevir
        df.columns = [col.upper().strip() for col in df.columns]
        
        # Gerekli sütunların varlığını kontrol et
        if not required_columns.issubset(set(df.columns)):
            self.logger.error("Gerekli sütunlar bulunamadı!")
            return None
            
        return df

    def _process_data(self, df: pd.DataFrame) -> List[Tuple[str, str]]:
        """Excel verilerini işler"""
        jcl_data = []
        
        for _, row in df.iterrows():
            jcl_name = str(row['JCL ADI']).strip()
            team_name = str(row['EKIP ADI']).strip()
            
            if jcl_name and team_name and jcl_name.upper() != 'NAN' and team_name.upper() != 'NAN':
                jcl_data.append((jcl_name, team_name))
                
        return jcl_data
