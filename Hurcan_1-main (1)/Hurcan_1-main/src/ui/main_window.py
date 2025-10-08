import sys
import os
import subprocess
import json

# Ana dizini Python path'ine ekle
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from typing import Optional, Dict, List
from src.utils.excel_handler import ExcelHandler
from src.database.db_manager import DatabaseManager
from src.utils.logger import Logger
from src.utils.path_manager import PathManager
from .bulk_search_window import BulkSearchWindow

class MainWindow:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("JCL Analiz")
        
        try:
            # Logger'ı başlat
            self.logger = Logger()
            
            # Config dosyasını kontrol et
            self.config_file = os.path.join(os.path.expanduser("~"), "jcl_analiz_config.json")
            self.app_dir = self._get_or_create_app_dir()
            
            # Uygulama klasör yapısını oluştur
            self.data_dir = os.path.join(self.app_dir, "data")
            self.excel_dir = os.path.join(self.data_dir, "excel")
            self.db_dir = os.path.join(self.data_dir, "db")
            self.logs_dir = os.path.join(self.data_dir, "logs")
            
            # Klasörleri oluştur
            os.makedirs(self.excel_dir, exist_ok=True)
            os.makedirs(self.db_dir, exist_ok=True)
            os.makedirs(self.logs_dir, exist_ok=True)
            
            # İlk çalıştırmada kullanıcıyı bilgilendir
            if not os.listdir(self.excel_dir):
                message = (
                    "Uygulama ilk kez çalıştırılıyor!\n\n"
                    f"Excel dosyalarınızı aşağıdaki klasöre kopyalayınız:\n"
                    f"{self.excel_dir}\n\n"
                    "Not: Excel dosyaları JCL ve ekip bilgilerini içermelidir."
                )
                messagebox.showinfo("Bilgi", message)
                
                # Excel klasörünü aç
                self.show_app_dir()
            
            # Database Manager'ı başlat
            self.db = DatabaseManager()
            
            # Excel klasör yolunu sakla
            self.excel_dir = self.excel_dir
            
            sys.stderr = sys.stdout  # Terminal loglarını stdout'a yönlendir
            
            # UI'ı başlat
            self._init_ui()
            self._setup_shortcuts()
            
            # Başlangıçta toplam JCL sayısını güncelle
            self.refresh_table()
            
        except Exception as e:
            messagebox.showerror("Hata", f"Uygulama başlatılamadı: {str(e)}")
            sys.exit(1)
        
        # Diğer özellikleri tanımla
        self.excel_handler = ExcelHandler()
        self.selected_files = []
        
        # Veritabanı silme butonu ekle
        self.delete_db_button = ttk.Button(self.window, text="Veritabanını Sil", command=self.delete_database)
        self.delete_db_button.pack(side='bottom', padx=5, pady=5)
    
    def _init_ui(self):
        """UI bileşenlerini oluştur"""
        # Menu bar oluştur
        self.menubar = tk.Menu(self.window)
        self.window.config(menu=self.menubar)
        
        # Dosya menüsü
        self.file_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Dosya", menu=self.file_menu)
        
        # Dosya menüsü öğeleri
        self.file_menu.add_command(
            label="Uygulama Dizinini Göster",
            command=self.show_app_dir
        )
        self.file_menu.add_separator()
        self.file_menu.add_command(
            label="Çıkış",
            command=self.window.quit
        )
        
        # Ana frame
        main_frame = ttk.Frame(self.window, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Excel işlemleri sekmesi
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Excel İşlemleri sekmesi
        self.excel_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.excel_frame, text='Excel İşlemleri')
        
        # JCL Arama sekmesi
        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text='JCL Arama')
        
        # Log Görüntüle sekmesi
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text='Log Görüntüle')
        
        self._init_excel_frame()
        self._init_search_frame()
        self._init_log_frame()
    
    def _init_excel_frame(self):
        """Excel işlemleri sekmesini oluşturur"""
        # Excel dosyaları listesi
        excel_files_frame = ttk.LabelFrame(self.excel_frame, text="Excel Dosyaları")
        excel_files_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Listbox ve Scrollbar için frame
        listbox_frame = ttk.Frame(excel_files_frame)
        listbox_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Listbox
        self.file_listbox = tk.Listbox(listbox_frame)
        
        # Scrollbar'lar
        y_scrollbar = ttk.Scrollbar(listbox_frame, orient='vertical', command=self.file_listbox.yview)
        x_scrollbar = ttk.Scrollbar(listbox_frame, orient='horizontal', command=self.file_listbox.xview)
        
        # Listbox'ı yapılandır
        self.file_listbox.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        
        # Grid yerleşimi
        self.file_listbox.grid(row=0, column=0, sticky='nsew')
        y_scrollbar.grid(row=0, column=1, sticky='ns')
        x_scrollbar.grid(row=1, column=0, sticky='ew')
        
        # Grid ağırlıkları
        listbox_frame.grid_rowconfigure(0, weight=1)
        listbox_frame.grid_columnconfigure(0, weight=1)
        
        # Butonlar
        button_frame = ttk.Frame(excel_files_frame)
        button_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(button_frame, text="Excel Dosyalarını Yenile", command=self._select_files).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Seçili Dosyayı Analiz Et", command=self._analyze_selected_file).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Tüm Dosyaları Analiz Et", command=self._analyze_excel_files).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Veritabanına Kaydet", command=self._save_current_results).pack(side='right', padx=5)
        
        # Analiz sonuçları
        results_frame = ttk.LabelFrame(self.excel_frame, text="Analiz Sonuçları")
        results_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Text widget ve Scrollbar için frame
        text_frame = ttk.Frame(results_frame)
        text_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Text widget
        self.result_text = tk.Text(text_frame, wrap='none', height=20)
        
        # Scrollbar'lar
        y_scrollbar = ttk.Scrollbar(text_frame, orient='vertical', command=self.result_text.yview)
        x_scrollbar = ttk.Scrollbar(text_frame, orient='horizontal', command=self.result_text.xview)
        
        # Text widget'ı yapılandır
        self.result_text.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        
        # Grid yerleşimi
        self.result_text.grid(row=0, column=0, sticky='nsew')
        y_scrollbar.grid(row=0, column=1, sticky='ns')
        x_scrollbar.grid(row=1, column=0, sticky='ew')
        
        # Grid ağırlıkları
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)
        
        # Alt bilgi frame'i
        info_frame = ttk.Frame(results_frame)
        info_frame.pack(fill='x', padx=5, pady=5)
        
        # Log kopyalama butonu
        ttk.Button(info_frame, text="Logu Kopyala", 
                   command=lambda: self._copy_log(self.result_text)).pack(side='right', padx=5)
        
        # Durum ve toplam kayıt bilgisi
        self.status_label = ttk.Label(info_frame, text="Hazır", anchor='w')
        self.status_label.pack(side='left', fill='x', expand=True, padx=5)
        
        self.total_count_label = ttk.Label(info_frame, text="Toplam Kayıt: 0", anchor='e')
        self.total_count_label.pack(side='right', padx=5)
    
    def _init_search_frame(self):
        """JCL arama sekmesini oluşturur"""
        try:
            # Arama çerçevesi
            search_frame = ttk.LabelFrame(self.search_frame, text="JCL Arama")
            search_frame.pack(fill='x', padx=5, pady=5)
            
            # Arama kutusu ve butonlar
            self.search_entry = ttk.Entry(search_frame)
            self.search_entry.pack(side='left', padx=5, pady=5, fill='x', expand=True)
            
            ttk.Button(search_frame, text="Ara", command=self._search_jcl).pack(side='left', padx=5, pady=5)
            ttk.Button(search_frame, text="Tümünü Listele", command=self._list_all_jcl).pack(side='left', padx=5, pady=5)
            ttk.Button(search_frame, text="Toplu Arama", command=self.show_bulk_search).pack(side='left', padx=5, pady=5)
            
            # Toplam JCL sayısı etiketi
            self.total_jcl_label = ttk.Label(search_frame, text="Toplam JCL: 0")
            self.total_jcl_label.pack(side='right', padx=10, pady=5)
            
            # Sonuç tablosu
            self.tree = ttk.Treeview(self.search_frame, columns=('JCL', 'Ekip', 'Güncelleme'), show='headings')
            
            # Sütun başlıkları
            self.tree.heading('JCL', text='JCL Adı')
            self.tree.heading('Ekip', text='Ekip Adı')
            self.tree.heading('Güncelleme', text='Son Güncelleme')
            
            # Sütun genişlikleri
            self.tree.column('JCL', width=150)
            self.tree.column('Ekip', width=300)
            self.tree.column('Güncelleme', width=150)
            
            # Scrollbar
            scrollbar = ttk.Scrollbar(self.search_frame, orient='vertical', command=self.tree.yview)
            self.tree.configure(yscrollcommand=scrollbar.set)
            
            # Yerleşim
            self.tree.pack(side='left', fill='both', expand=True, padx=5, pady=5)
            scrollbar.pack(side='right', fill='y', pady=5)
            
        except Exception as e:
            self.logger.error(f"Arama sekmesi oluşturma hatası: {str(e)}")

    def _init_log_frame(self):
        """Log görüntüleme sekmesini oluşturur"""
        # Ana frame'i ikiye böl
        main_paned = ttk.PanedWindow(self.log_frame, orient='vertical')
        main_paned.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Üst frame - Sistem Logları
        top_frame = ttk.LabelFrame(main_paned, text="Sistem Logları")
        main_paned.add(top_frame, weight=1)
        
        # Alt frame - Detaylı Analiz Logları
        bottom_frame = ttk.LabelFrame(main_paned, text="Detaylı Analiz Logları")
        main_paned.add(bottom_frame, weight=1)
        
        # Üst log alanı
        top_log_frame = ttk.Frame(top_frame)
        top_log_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.system_log = tk.Text(top_log_frame, wrap='none')
        
        top_y_scrollbar = ttk.Scrollbar(top_log_frame, orient='vertical', command=self.system_log.yview)
        top_x_scrollbar = ttk.Scrollbar(top_log_frame, orient='horizontal', command=self.system_log.xview)
        
        self.system_log.configure(yscrollcommand=top_y_scrollbar.set, xscrollcommand=top_x_scrollbar.set)
        
        self.system_log.grid(row=0, column=0, sticky='nsew')
        top_y_scrollbar.grid(row=0, column=1, sticky='ns')
        top_x_scrollbar.grid(row=1, column=0, sticky='ew')
        
        top_log_frame.grid_rowconfigure(0, weight=1)
        top_log_frame.grid_columnconfigure(0, weight=1)
        
        # Alt log alanı
        bottom_log_frame = ttk.Frame(bottom_frame)
        bottom_log_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.detail_log = tk.Text(bottom_log_frame, wrap='none')
        
        bottom_y_scrollbar = ttk.Scrollbar(bottom_log_frame, orient='vertical', command=self.detail_log.yview)
        bottom_x_scrollbar = ttk.Scrollbar(bottom_log_frame, orient='horizontal', command=self.detail_log.xview)
        
        self.detail_log.configure(yscrollcommand=bottom_y_scrollbar.set, xscrollcommand=bottom_x_scrollbar.set)
        
        self.detail_log.grid(row=0, column=0, sticky='nsew')
        bottom_y_scrollbar.grid(row=0, column=1, sticky='ns')
        bottom_x_scrollbar.grid(row=1, column=0, sticky='ew')
        
        bottom_log_frame.grid_rowconfigure(0, weight=1)
        bottom_log_frame.grid_columnconfigure(0, weight=1)
        
        # Butonlar
        button_frame = ttk.Frame(self.log_frame)
        button_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(button_frame, text="Sistem Loglarını Kopyala", 
                   command=lambda: self._copy_log(self.system_log)).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Detay Loglarını Kopyala", 
                   command=lambda: self._copy_log(self.detail_log)).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Tüm Logları Temizle", 
                   command=self._clear_logs).pack(side='right', padx=5)
    
    def _setup_shortcuts(self):
        """Klavye kısayollarını ayarlar"""
        self.window.bind('<Control-c>', lambda e: self._copy_log(self._get_active_text_widget()))
        self._init_shortcuts()

    def _init_shortcuts(self):
        """Kısayolları tanımlar"""
        # Ctrl+A: Tümünü seç
        def select_all(event):
            widget = event.widget
            if isinstance(widget, tk.Text):
                widget.tag_add('sel', '1.0', 'end')
                return "break"
        
        self.window.bind('<Control-a>', select_all)

    def _get_active_text_widget(self) -> Optional[tk.Text]:
        """Aktif sekmedeki text widget'ı döndürür"""
        current_tab = self.notebook.select()
        if current_tab == str(self.excel_frame):
            return self.result_text
        elif current_tab == str(self.log_frame):
            return self.system_log
        return None

    def _copy_log(self, text_widget: Optional[tk.Text]):
        """Log içeriğini panoya kopyalar"""
        try:
            content = text_widget.get(1.0, tk.END)
            self.window.clipboard_clear()  # window nesnesini kullan
            self.window.clipboard_append(content)  # window nesnesini kullan
            self.status_label.config(text="Log panoya kopyalandı")
            messagebox.showinfo("Bilgi", "Log panoya kopyalandı")
        except Exception as e:
            messagebox.showerror("Hata", f"Log kopyalanırken hata oluştu: {str(e)}")

    def _refresh_current_tab(self):
        """Aktif sekmeyi yeniler"""
        current_tab = self.notebook.select()
        if current_tab == str(self.excel_frame):
            self._refresh_excel_files()
        elif current_tab == str(self.log_frame):
            self._refresh_log()

    def _clear_current_tab(self):
        """Aktif sekmedeki içeriği temizler"""
        text_widget = self._get_active_text_widget()
        if text_widget:
            text_widget.delete("1.0", tk.END)
            self.status_label.config(text="İçerik temizlendi")

    def _refresh_excel_files(self):
        """Excel dosyalarını yeniler"""
        try:
            # Excel listesini temizle
            self.file_listbox.delete(0, tk.END)
            
            # Excel dizinindeki dosyaları listele
            excel_dir = self.excel_dir
            if os.path.exists(excel_dir):
                excel_files = [f for f in os.listdir(excel_dir) 
                             if f.startswith('SAO_') and f.endswith('.xlsx')]
                
                for file in sorted(excel_files):
                    self.file_listbox.insert(tk.END, file)
                
                self.status_label.config(text=f"{len(excel_files)} Excel dosyası bulundu")
                self.logger.info(f"{len(excel_files)} Excel dosyası listelendi")
            else:
                self.status_label.config(text="Excel dizini bulunamadı")
                self.logger.info("Excel dizini bulunamadı")
        
        except Exception as e:
            self.status_label.config(text="Hata: Excel dosyaları listelenirken hata oluştu")
            self.logger.error(f"Excel dosyaları listelenirken hata: {str(e)}")
            messagebox.showerror("Hata", f"Excel dosyaları listelenirken hata oluştu:\n{str(e)}")

    def _analyze_selected_file(self):
        """Seçili Excel dosyasını analiz eder"""
        try:
            # Seçili dosyayı al
            selection = self.file_listbox.curselection()
            if not selection:
                messagebox.showwarning("Uyarı", "Lütfen bir Excel dosyası seçin!")
                return
            
            file_name = self.file_listbox.get(selection[0])
            file_path = os.path.join(self.excel_dir, file_name)
            
            self.logger.info(f"Seçili dosya analiz ediliyor: {file_name}")
            
            # Analiz sonuçları text widget'ını temizle
            self.result_text.delete('1.0', tk.END)
            
            # Excel'den verileri oku
            jcl_data = self.excel_handler.analyze_excel(file_path)
            
            # Analiz sonuçlarını sakla
            self.current_results = jcl_data
            
            # Sonuçları ekranda göster
            self.result_text.insert(tk.END, f"\nDosya: {file_name}\n")
            self.result_text.insert(tk.END, "-" * 50 + "\n")
            
            # Her bir JCL için sonuçları göster
            for data in jcl_data:
                jcl_name = data['jcl_name']
                team_name = data['team_name']
                self.result_text.insert(tk.END, f"JCL: {jcl_name} - Ekip: {team_name}\n")
            
            # Dosya özeti
            summary = f"\nToplam {len(jcl_data)} JCL analiz edildi\n"
            self.result_text.insert(tk.END, summary)
            
            self.logger.info(f"Analiz tamamlandı - {len(jcl_data)} JCL bulundu")
            
            # Sonuçları göster
            self.result_text.see(tk.END)  # Son eklenen kısmı göster
            
        except Exception as e:
            error_msg = f"Excel analiz hatası: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _display_analysis_results(self, results: Dict):
        """Analiz sonuçlarını gösterir"""
        # Önceki sonuçları temizle
        self.result_text.delete("1.0", tk.END)
        
        # Başlık ve özet bilgiler
        self.result_text.insert(tk.END, f"\n{'='*50}\n")
        self.result_text.insert(tk.END, f"EXCEL ANALİZ SONUÇLARI\n")
        self.result_text.insert(tk.END, f"{'='*50}\n\n")
        
        self.result_text.insert(tk.END, f"Dosya: {results['file_name']}\n")
        self.result_text.insert(tk.END, f"Toplam Sheet Sayısı: {len(results['sheets'])}\n")
        self.result_text.insert(tk.END, f"Toplam Kayıt Sayısı: {results['total_jcl_count']}\n")
        self.result_text.insert(tk.END, f"Benzersiz JCL Sayısı: {results['unique_jcl_count']}\n")
        self.result_text.insert(tk.END, f"\n{'-'*50}\n\n")
        
        # Kolon başlıkları
        jcl_col_width = 10
        ekip_col_width = 35
        
        header = f"{'JCL':<{jcl_col_width}}{'EKİP ADI':<{ekip_col_width}}\n"
        self.result_text.insert(tk.END, header)
        self.result_text.insert(tk.END, "-" * (jcl_col_width + ekip_col_width) + "\n")
        
        # JCL'leri alfabetik sırala ve listele
        sorted_jcls = sorted(results['jcl_ekip_map'].items())
        for jcl, teams in sorted_jcls:
            teams_str = " | ".join(sorted(teams)) if isinstance(teams, set) else teams
            row = f"{jcl:<{jcl_col_width}}{teams_str:<{ekip_col_width}}\n"
            self.result_text.insert(tk.END, row)
        
        self.result_text.insert(tk.END, "-" * (jcl_col_width + ekip_col_width) + "\n")
        self.result_text.see("1.0")

    def _save_to_database(self, jcl_data: Dict):
        """Analiz sonuçlarını veritabanına kaydeder"""
        try:
            print(f"Veritabanına kaydediliyor: {len(jcl_data)} JCL")  # Debug log
            self.db.save_jcl_data(jcl_data)
            messagebox.showinfo("Başarılı", f"{len(jcl_data)} JCL verisi veritabanına kaydedildi.")
        except Exception as e:
            messagebox.showerror("Hata", f"Veritabanı kayıt hatası: {str(e)}")

    def _search_jcl(self):
        """JCL arama işlemini gerçekleştirir"""
        try:
            search_term = self.search_entry.get().strip()
            if not search_term:
                messagebox.showwarning("Uyarı", "Lütfen bir arama terimi girin!")
                return
            
            self.logger.info(f"JCL aranıyor: {search_term}")
            
            # Mevcut sonuçları temizle
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Arama yap
            results = self.db.search_jcl(search_term)
            
            # Sonuçları göster
            for jcl_name, team_names, updated_at in results:
                self.tree.insert('', 'end', values=(
                    jcl_name,
                    team_names,
                    updated_at
                ))
            
            # Toplam JCL sayısını güncelle
            self.total_jcl_label.config(text=f"Bulunan JCL: {len(results)}")
            
            if not results:
                messagebox.showinfo("Bilgi", "Arama kriterine uygun JCL bulunamadı.")
            else:
                self.logger.info(f"Toplam {len(results)} sonuç bulundu")
            
        except Exception as e:
            error_msg = f"Arama hatası: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _list_all_jcl(self):
        """Tüm JCL'leri listeler"""
        try:
            # Mevcut verileri temizle
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            self.logger.info("Tüm JCL'ler listeleniyor...")
            
            # Veritabanından verileri al
            results = self.db.get_all_jcl()
            
            # Verileri tabloya ekle
            for jcl_name, team_names, updated_at in results:
                self.tree.insert('', 'end', values=(
                    jcl_name,
                    team_names,
                    updated_at
                ))
            
            self.logger.info(f"Toplam {len(results)} JCL listelendi")
            
        except Exception as e:
            self.logger.error(f"Listeleme hatası: {str(e)}")

    def _refresh_log(self):
        """Log görüntüsünü yeniler"""
        try:
            self.system_log.delete(1.0, tk.END)
            self.detail_log.delete(1.0, tk.END)
            
            log_file = os.path.join(self.logs_dir, "application.log")
            if os.path.exists(log_file):
                with open(log_file, 'r', encoding='utf-8') as f:
                    self.system_log.insert(tk.END, f.read())
                
                self.status_label.config(text="Log yenilendi")
                self.logger.info("Log görüntüsü yenilendi")
            else:
                self.status_label.config(text="Log dosyası bulunamadı")
                self.logger.info("Log dosyası bulunamadı")
                
        except Exception as e:
            error_msg = f"Log yenilenirken hata oluştu: {str(e)}"
            self.status_label.config(text="Hata: Log yenilenemedi")
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _analyze_all_files(self):
        """Tüm Excel dosyalarını analiz eder"""
        try:
            # Başlangıçta log'u temizle
            self.result_text.delete("1.0", tk.END)
            
            total_files = self.file_listbox.size()
            
            # Tüm dosyaları analiz et
            for i in range(total_files):
                file_name = self.file_listbox.get(i)
                file_path = os.path.join(self.excel_dir, file_name)
                
                self.status_label.config(text=f"Analiz ediliyor: {file_name} ({i+1}/{total_files})")
                results = self.excel_handler.analyze_excel(file_path)
                
                # Dosyalar arası ayraç
                if i > 0:
                    self.result_text.insert(tk.END, f"\n\n{'#'*70}\n\n")
                
                # Her dosya için başlık ve sonuçları ekle
                self.result_text.insert(tk.END, f"\n{'='*50}\n")
                self.result_text.insert(tk.END, f"EXCEL ANALİZ SONUÇLARI\n")
                self.result_text.insert(tk.END, f"{'='*50}\n\n")
                
                self.result_text.insert(tk.END, f"Dosya: {results['file_name']}\n")
                self.result_text.insert(tk.END, f"Toplam Sheet Sayısı: {len(results['sheets'])}\n")
                self.result_text.insert(tk.END, f"Toplam Kayıt Sayısı: {results['total_jcl_count']}\n")
                self.result_text.insert(tk.END, f"Benzersiz JCL Sayısı: {results['unique_jcl_count']}\n")
                self.result_text.insert(tk.END, f"\n{'-'*50}\n\n")
                
                # Kolon başlıkları
                jcl_col_width = 10
                ekip_col_width = 35
                
                header = f"{'JCL':<{jcl_col_width}}{'EKİP ADI':<{ekip_col_width}}\n"
                self.result_text.insert(tk.END, header)
                self.result_text.insert(tk.END, "-" * (jcl_col_width + ekip_col_width) + "\n")
                
                # JCL'leri alfabetik sırala ve listele
                sorted_jcls = sorted(results['jcl_ekip_map'].items())
                for jcl, teams in sorted_jcls:
                    teams_str = " | ".join(sorted(teams)) if isinstance(teams, set) else teams
                    row = f"{jcl:<{jcl_col_width}}{teams_str:<{ekip_col_width}}\n"
                    self.result_text.insert(tk.END, row)
                
                self.result_text.insert(tk.END, "-" * (jcl_col_width + ekip_col_width) + "\n")
                
            self.status_label.config(text=f"Tüm dosyalar analiz edildi ({total_files} dosya)")
            self.logger.info(f"Tüm Excel dosyaları analiz edildi ({total_files} dosya)")
            self.result_text.see("1.0")  # En başa scroll yap
            
        except Exception as e:
            error_msg = f"Toplu analiz sırasında hata: {str(e)}"
            self.status_label.config(text="Hata: Analiz başarısız")
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _analyze_excel_files(self):
        """Excel dosyalarını analiz eder ve veritabanına kaydeder"""
        try:
            self.logger.info("Excel analizi başlatıldı")
            
            # Analiz sonuçları text widget'ını temizle
            self.result_text.delete('1.0', tk.END)
            
            for file_path in self.selected_files:
                filename = os.path.basename(file_path)
                self.logger.info(f"Analiz ediliyor: {filename}")
                
                # Excel'den verileri oku
                jcl_data = self.excel_handler.analyze_excel(file_path)
                
                # Analiz sonuçlarını sakla
                self.current_results = jcl_data
                
                # Sonuçları ekranda göster
                self.result_text.insert(tk.END, f"\nDosya: {filename}\n")
                self.result_text.insert(tk.END, "-" * 50 + "\n")
                
                # Her bir JCL için sonuçları göster ve kaydet
                for data in jcl_data:
                    jcl_name = data['jcl_name']
                    team_name = data['team_name']
                    
                    # Ekranda göster
                    self.result_text.insert(tk.END, f"JCL: {jcl_name} - Ekip: {team_name}\n")
                    
                    try:
                        self.db.save_jcl_data(jcl_name=jcl_name, team_name=team_name)
                        self.logger.info(f"JCL kaydedildi: {jcl_name} - {team_name}")
                    except Exception as e:
                        self.logger.error(f"JCL kayıt hatası ({jcl_name}, {team_name}): {str(e)}")
                
                # Dosya özeti
                summary = f"\nToplam {len(jcl_data)} JCL analiz edildi\n"
                self.result_text.insert(tk.END, summary)
                self.logger.info(summary)
            
            self.logger.info("Excel analizi tamamlandı")
            self.refresh_table()  # Tabloyu güncelle
            messagebox.showinfo("Başarılı", "Excel analizi tamamlandı!")
            
        except Exception as e:
            self.logger.error(f"Excel analiz hatası: {str(e)}")
            messagebox.showerror("Hata", f"Excel analizi sırasında hata oluştu: {str(e)}")

    def _select_files(self):
        """Dizindeki Excel dosyalarını listeler"""
        try:
            self._log_and_display("Excel dosyaları listeleniyor...")
            excel_path = self.excel_dir
            excel_files = [f for f in os.listdir(excel_path) if f.endswith('.xlsx')]
            
            self.file_listbox.delete(0, tk.END)
            self.selected_files.clear()
            
            for file in excel_files:
                self.file_listbox.insert(tk.END, file)
                self.selected_files.append(os.path.join(excel_path, file))
                self._log_and_display(f"Excel dosyası bulundu: {file}", detail=True)
            
            self._log_and_display(f"{len(excel_files)} Excel dosyası listelendi")
            
        except Exception as e:
            self._log_and_display(f"Excel dosyaları listelenirken hata: {str(e)}", "ERROR")

    def _display_results(self, results: List[Dict]):
        """Analiz sonuçlarını ekranda gösterir"""
        self.result_text.delete(1.0, tk.END)
        
        for result in results:
            self.result_text.insert(tk.END, "="*50 + "\n")
            self.result_text.insert(tk.END, f"EXCEL ANALİZ SONUÇLARI\n")
            self.result_text.insert(tk.END, "="*50 + "\n\n")
            
            self.result_text.insert(tk.END, f"Dosya: {result['file_name']}\n")
            self.result_text.insert(tk.END, f"Toplam Sheet Sayısı: {len(result['sheets'])}\n")
            self.result_text.insert(tk.END, f"Toplam Kayıt Sayısı: {result['total_jcl_count']}\n")
            self.result_text.insert(tk.END, f"Benzersiz JCL Sayısı: {result['unique_jcl_count']}\n\n")
            
            self.result_text.insert(tk.END, "-"*50 + "\n\n")
            self.result_text.insert(tk.END, f"{'JCL':<10} {'EKİP ADI':<35}\n")
            self.result_text.insert(tk.END, "-"*45 + "\n")
            
            for jcl, ekip in result['jcl_ekip_map'].items():
                if isinstance(ekip, set):
                    ekip = " | ".join(sorted(ekip))
                self.result_text.insert(tk.END, f"{jcl:<10} {ekip:<35}\n")
            
            self.result_text.insert(tk.END, "-"*45 + "\n\n")
            self.result_text.insert(tk.END, "#"*70 + "\n\n")

    def _save_current_results(self):
        """Mevcut analiz sonuçlarını veritabanına kaydeder"""
        try:
            if not hasattr(self, 'current_results') or not self.current_results:
                self.logger.warning("Kaydedilecek analiz sonucu bulunamadı!")
                messagebox.showwarning("Uyarı", "Kaydedilecek analiz sonucu bulunamadı!")
                return
            
            self.logger.info("Veritabanına kayıt başlatıldı...")
            
            # Toplu kayıt yap
            result = self.db.save_bulk_jcl_data(self.current_results)
            
            if result:
                message = f"Toplam {len(self.current_results)} JCL kaydedildi"
                self.logger.info(message)
                messagebox.showinfo("Başarılı", message)
                self.status_label.config(text=message)
                self.refresh_table()  # Tabloyu güncelle
            
        except Exception as e:
            error_msg = f"Veritabanı kayıt hatası: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def _clear_logs(self):
        """Log alanlarını temizler"""
        try:
            # Text widget'ları temizle
            self.system_log.delete('1.0', tk.END)
            self.detail_log.delete('1.0', tk.END)
            
            # Yeni log mesajı
            self.logger.info("Loglar temizlendi")
            
        except Exception as e:
            self.logger.error(f"Log temizleme hatası: {str(e)}")

    def _load_previous_logs(self):
        """Önceki logları yükler"""
        try:
            # Sistem loglarını yükle
            if os.path.exists(os.path.join(self.logs_dir, "system.log")):
                with open(os.path.join(self.logs_dir, "system.log"), 'r', encoding='utf-8') as f:
                    self.system_log.insert(tk.END, f.read())
                    self.system_log.see(tk.END)
            
            # Detay loglarını yükle
            if os.path.exists(os.path.join(self.logs_dir, "detail.log")):
                with open(os.path.join(self.logs_dir, "detail.log"), 'r', encoding='utf-8') as f:
                    self.detail_log.insert(tk.END, f.read())
                    self.detail_log.see(tk.END)
        except Exception as e:
            messagebox.showerror("Hata", f"Log yükleme hatası: {str(e)}")

    def _log_and_display(self, message: str, level: str = "INFO", detail: bool = False):
        """Log kaydeder ve ekranda gösterir"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if detail:
            # Detay log
            self.detail_log.insert(tk.END, f"{timestamp} - {message}\n")
            self.detail_log.see(tk.END)
            self.logger.info(message)  # log_detail yerine info kullan
        else:
            # Sistem log
            log_message = f"{timestamp} - {level} - {message}\n"
            self.system_log.insert(tk.END, log_message)
            self.system_log.see(tk.END)
            
            # level'a göre doğru log metodunu çağır
            if level == "ERROR":
                self.logger.error(message)
            elif level == "WARNING":
                self.logger.warning(message)
            else:
                self.logger.info(message)

    def _open_bulk_search(self):
        """Toplu JCL arama penceresini açar"""
        bulk_search = BulkSearchWindow(self)
        bulk_search.grab_set()  # Modal pencere yap

    def delete_database(self):
        """Veritabanını temizler"""
        try:
            if messagebox.askyesno("Onay", "Veritabanındaki tüm veriler silinecek. Emin misiniz?"):
                self.db.clear_database()  # delete_database yerine clear_database kullan
                self.logger.info("Veritabanı temizlendi")
                messagebox.showinfo("Başarılı", "Veritabanı başarıyla temizlendi!")
                
                # Tabloyu güncelle
                self.refresh_table()
                
                # Sonuç alanını temizle
                self.result_text.delete('1.0', tk.END)
                
        except Exception as e:
            error_msg = f"Veritabanı temizleme hatası: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("Hata", error_msg)

    def run(self):
        """Uygulamayı başlatır"""
        self._log_and_display("Uygulama başlatıldı")
        self.window.mainloop()

    def __del__(self):
        """Destructor - kaynakları temizle"""
        if hasattr(self, 'db'):
            self.db.close()

    def refresh_table(self):
        """Tablo verilerini günceller"""
        try:
            # Mevcut verileri temizle
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Veritabanından verileri al
            results = self.db.get_all_jcl()
            
            # Verileri tabloya ekle
            for jcl_name, team_names, updated_at in results:
                self.tree.insert('', 'end', values=(
                    jcl_name, 
                    team_names,
                    updated_at
                ))
            
            # Toplam JCL sayısını güncelle
            self.total_jcl_label.config(text=f"Toplam JCL: {len(results)}")
            
            self.logger.info("Tablo güncellendi")
            
        except Exception as e:
            self.logger.error(f"Tablo güncelleme hatası: {str(e)}")

    def _process_excel(self):
        """Excel dosyalarını işler"""
        try:
            excel_handler = ExcelHandler()  # ExcelManager yerine ExcelHandler kullan
            excel_handler.process_excel_files()
            self.refresh_table()
        except Exception as e:
            self.logger.error(f"Excel işleme hatası: {str(e)}")

    def show_bulk_search(self):
        """Toplu arama penceresini göster"""
        bulk_search = BulkSearchWindow(self.window)  # self.root yerine self.window kullan
        bulk_search.main_window = self  # Ana pencere referansını aktar
        bulk_search.grab_set()  # Modal pencere yap
    
    def update_search_results(self, results):
        """Toplu arama sonuçlarını tabloya ekle"""
        try:
            # Mevcut verileri temizle
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Yeni sonuçları ekle
            for jcl_info in results:
                if jcl_info:  # None değilse
                    jcl_name, team_name, updated_at = jcl_info
                    self.tree.insert('', 'end', values=(jcl_name, team_name, updated_at))
            
            # Toplam sayıyı güncelle
            self.total_jcl_label.config(text=f"Toplam JCL: {len(results)}")
            
        except Exception as e:
            self.logger.error(f"Arama sonuçları güncelleme hatası: {str(e)}")
            messagebox.showerror("Hata", "Sonuçlar güncellenirken hata oluştu")

    def _get_or_create_app_dir(self):
        """Uygulama dizinini al veya oluştur"""
        try:
            # Config dosyası varsa oku
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    app_dir = config.get('app_dir')
                    
                    # Dizin hala geçerliyse kullan
                    if app_dir and os.path.exists(app_dir):
                        self.logger.info(f"Uygulama dizini: {app_dir}")
                        return app_dir
            
            # Config yoksa veya geçersizse yeni dizin seç
            message = (
                "Uygulama dizinini seçiniz.\n\n"
                "Bu dizinde aşağıdaki klasörler oluşturulacak:\n"
                "- data/excel (Excel dosyaları)\n"
                "- data/db (Veritabanı)\n"
                "- data/logs (Log dosyaları)\n\n"
                "Not: Excel dosyalarınızı data/excel klasörüne kopyalamanız gerekmektedir."
            )
            messagebox.showinfo("Bilgi", message)
            
            # Dizin seçtir
            app_dir = filedialog.askdirectory(
                title="JCL Analiz - Uygulama Dizini Seç",
                mustexist=True
            )
            
            if not app_dir:
                self.logger.error("Uygulama dizini seçilmedi!")
                messagebox.showerror("Hata", "Uygulama dizini seçilmedi!")
                sys.exit(1)
            
            self.logger.info(f"Yeni uygulama dizini seçildi: {app_dir}")
            
            # Config'i kaydet
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump({'app_dir': app_dir}, f, ensure_ascii=False, indent=4)
            
            # Excel klasörünü göster
            excel_dir = os.path.join(app_dir, "data", "excel")
            os.makedirs(excel_dir, exist_ok=True)
            
            message = (
                f"Excel dosyalarınızı aşağıdaki klasöre kopyalayınız:\n\n"
                f"{excel_dir}\n\n"
                "Not: Excel dosyaları JCL ve ekip bilgilerini içermelidir."
            )
            messagebox.showinfo("Bilgi", message)
            
            # Excel klasörünü aç
            if sys.platform == "win32":
                os.startfile(excel_dir)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", excel_dir])
            else:
                subprocess.Popen(["xdg-open", excel_dir])
            
            return app_dir
            
        except Exception as e:
            self.logger.error(f"Dizin seçme hatası: {str(e)}")
            messagebox.showerror("Hata", f"Dizin seçme hatası: {str(e)}")
            sys.exit(1)

    def show_app_dir(self):
        """Uygulama dizinini göster"""
        try:
            message = (
                f"Uygulama dizini: {self.app_dir}\n\n"
                f"Excel klasörü: {self.excel_dir}\n"
                f"Veritabanı klasörü: {self.db_dir}\n"
                f"Log klasörü: {self.logs_dir}"
            )
            messagebox.showinfo("Uygulama Dizinleri", message)
            
            # Dizini aç
            if sys.platform == "win32":
                os.startfile(self.app_dir)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", self.app_dir])
            else:
                subprocess.Popen(["xdg-open", self.app_dir])
            
        except Exception as e:
            self.logger.error(f"Dizin gösterme hatası: {str(e)}")
            messagebox.showerror("Hata", f"Dizin gösterme hatası: {str(e)}")

if __name__ == "__main__":
    app = MainWindow()
    app.run()
