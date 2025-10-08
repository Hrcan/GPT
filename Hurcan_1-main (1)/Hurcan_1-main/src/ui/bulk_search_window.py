from tkinter import *
from tkinter import ttk, messagebox
import logging
from datetime import datetime

class BulkSearchWindow(Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.main_window = None  # MainWindow referansı sonradan atanacak
        self.title("Toplu JCL Arama")
        self.setup_window()
        self.create_widgets()
        self.logger = logging.getLogger(__name__)
        
    def setup_window(self):
        """Pencere özelliklerini ayarla"""
        window_width = 600
        window_height = 800
        
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        center_x = int(screen_width/2 - window_width/2)
        center_y = int(screen_height/2 - window_height/2)
        
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        
    def create_widgets(self):
        """Arayüz bileşenlerini oluştur"""
        # Ana container
        main_container = ttk.Frame(self)
        main_container.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # Butonlar için frame
        button_frame = ttk.Frame(main_container)
        button_frame.pack(side=TOP, fill=X, pady=(0, 10))
        
        # Tek kopyalama butonu
        ttk.Button(button_frame, text="JCL ve Ekip Bilgilerini Kopyala", 
                  command=self._copy_jcl_team_pairs).pack(side=LEFT, padx=5)
        
        # Canvas
        canvas = Canvas(main_container)
        scrollbar = ttk.Scrollbar(main_container, orient=VERTICAL, command=canvas.yview)
        
        # Grid Frame
        self.grid_frame = ttk.Frame(canvas)
        
        # Scrollbar yapılandırması
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Başlıklar
        ttk.Label(self.grid_frame, text="JCL Adı").grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(self.grid_frame, text="Ekip Adı").grid(row=0, column=1, padx=5, pady=5)
        
        # Entry kutularını oluştur
        self.jcl_entries = []
        self.team_entries = []
        
        for i in range(50):  # 50 satır oluştur
            # JCL Entry - StringVar ile kontrol
            jcl_var = StringVar()
            jcl_var.trace('w', lambda *args, var=jcl_var, row=i: self._validate_jcl(var, row))
            
            jcl_entry = ttk.Entry(self.grid_frame, width=30, textvariable=jcl_var)
            jcl_entry.grid(row=i+1, column=0, padx=5, pady=2)
            jcl_entry.bind('<KeyRelease>', lambda e, row=i: self._on_jcl_change(row))
            jcl_entry.bind('<Control-v>', self._on_paste)  # Yapıştırma olayını yakala
            self.jcl_entries.append(jcl_entry)
            
            # Ekip Entry (readonly)
            team_entry = ttk.Entry(self.grid_frame, width=30, state='readonly')
            team_entry.grid(row=i+1, column=1, padx=5, pady=2)
            self.team_entries.append(team_entry)
        
        # Canvas'a frame'i ekle
        canvas.create_window((0, 0), window=self.grid_frame, anchor='nw')
        
        # Grid frame'in boyutunu güncelle
        self.grid_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        
        # Yerleşim
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        # Arama butonu
        self.search_button = ttk.Button(self, text="Ara", command=self._search)
        self.search_button.pack(pady=10)
        
    def _validate_jcl(self, var: StringVar, row: int):
        """JCL adının uzunluğunu kontrol eder"""
        value = var.get()
        if len(value) > 8:
            # 8 karakterden fazlasını kes
            var.set(value[:8])
        
        # Büyük harfe çevir
        if value != value.upper():
            var.set(value.upper())

    def _on_paste(self, event):
        """Yapıştırma işlemini yönetir"""
        try:
            clipboard = event.widget.clipboard_get()
            lines = clipboard.strip().split('\n')
            
            # Her satırı ayrı Entry'ye ekle
            current_row = self.jcl_entries.index(event.widget)
            for i, line in enumerate(lines):
                if current_row + i < len(self.jcl_entries):
                    # Satırı temizle ve büyük harfe çevir
                    clean_line = line.strip().upper()[:8]  # Max 8 karakter
                    self.jcl_entries[current_row + i].delete(0, END)
                    self.jcl_entries[current_row + i].insert(0, clean_line)
                    # Ekip adını güncelle
                    self._on_jcl_change(current_row + i)
            
            return 'break'  # Normal yapıştırma işlemini engelle
        except Exception as e:
            self.logger.error(f"Yapıştırma hatası: {str(e)}")
            return

    def _on_jcl_change(self, row):
        """JCL adı değiştiğinde ekip adını otomatik doldur"""
        jcl_name = self.jcl_entries[row].get().strip()
        if jcl_name:
            try:
                # Veritabanından ekip adını al
                team_name = self.main_window.db.get_team_by_jcl(jcl_name)  # main_window üzerinden db'ye eriş
                if team_name:
                    # Ekip adını readonly entry'e yaz
                    self.team_entries[row].config(state='normal')
                    self.team_entries[row].delete(0, END)
                    self.team_entries[row].insert(0, team_name)
                    self.team_entries[row].config(state='readonly')
            except Exception as e:
                self.logger.error(f"Ekip adı arama hatası: {str(e)}")
        else:
            # JCL adı boşsa ekip adını da temizle
            self.team_entries[row].config(state='normal')
            self.team_entries[row].delete(0, END)
            self.team_entries[row].config(state='readonly')
            
    def _search(self):
        """Girilen tüm JCL'leri ara"""
        try:
            results = []
            has_valid_jcl = False
            
            for i in range(50):
                jcl_name = self.jcl_entries[i].get().strip()
                if jcl_name:  # JCL adı girilmişse
                    has_valid_jcl = True
                    # Veritabanından bilgileri al
                    jcl_info = self.main_window.db.get_jcl_info(jcl_name)
                    if jcl_info:
                        results.append(jcl_info)
                    else:
                        # JCL bulunamadıysa boş ekip adı ve güncel tarihle ekle
                        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        results.append((jcl_name, "", current_time))
            
            if has_valid_jcl:  # En az bir JCL adı girilmişse
                # Ana penceredeki tabloyu güncelle
                self.main_window.update_search_results(results)
                self.destroy()
            else:
                messagebox.showwarning("Uyarı", "Lütfen en az bir JCL adı girin")
            
        except Exception as e:
            self.logger.error(f"Arama hatası: {str(e)}")
            messagebox.showerror("Hata", f"Arama hatası: {str(e)}")

    def _copy_jcl_team_pairs(self):
        """JCL ve ekip adı eşleşmelerini kopyalar"""
        try:
            # JCL-Ekip eşleşmelerini orijinal sırayla topla
            pairs = []
            for i in range(len(self.jcl_entries)):
                jcl = self.jcl_entries[i].get().strip()
                team = self.team_entries[i].get().strip()
                if jcl and team:  # İkisi de boş değilse
                    # Ekip adlarını tekil hale getir (sıralamadan)
                    team_names = []
                    seen = set()  # Tekrar edenleri kontrol için
                    
                    # Her ekip adını kontrol et
                    for t in team.split('|'):
                        t = t.strip()
                        if t and t not in seen:  # Boş değilse ve daha önce görülmediyse
                            team_names.append(t)
                            seen.add(t)
                    
                    # Ekip adlarını orijinal sırayla birleştir
                    unique_team = ' | '.join(team_names)
                    pairs.append((jcl, unique_team))
            
            if pairs:
                # Formatlı metin oluştur (sırayı koruyarak)
                text = []
                for jcl, team in pairs:
                    text.append(f"{jcl:<10} {team}")  # JCL adını 10 karaktere sabitle
                
                formatted_text = '\n'.join(text)
                
                # Clipboard'a kopyala
                self.clipboard_clear()
                self.clipboard_append(formatted_text)
                
                # Kullanıcıya bilgi ver
                messagebox.showinfo("Bilgi", "JCL ve ekip bilgileri kopyalandı!")
            else:
                messagebox.showwarning("Uyarı", "Kopyalanacak veri bulunamadı!")
            
        except Exception as e:
            self.logger.error(f"Kopyalama hatası: {str(e)}")
            messagebox.showerror("Hata", "Kopyalama işlemi başarısız oldu!") 