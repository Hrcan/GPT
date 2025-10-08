import os
import json
from tkinter import filedialog
import tkinter as tk

class PathManager:
    def __init__(self):
        self.config_file = os.path.join("src", "config", "paths.json")
        self.paths = self._load_paths()
        
    def _load_paths(self) -> dict:
        """Yol konfigürasyonunu yükler"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                paths = json.load(f)
                
            # Base dizin boşsa veya geçersizse kullanıcıdan seç
            if not paths["base_dir"] or not os.path.exists(paths["base_dir"]):
                base_dir = self._get_project_root()
                if not base_dir:
                    base_dir = self._select_base_dir()
                paths["base_dir"] = base_dir
                self._save_paths(paths)
                
            return paths
        except Exception as e:
            # Dosya yoksa veya bozuksa varsayılan yapıyı oluştur
            base_dir = self._get_project_root()
            if not base_dir:
                base_dir = self._select_base_dir()
                
            default_paths = {
                "base_dir": base_dir,
                "paths": {
                    "data": {
                        "excel": "data/excel",
                        "logs": "data/logs",
                        "db": "data/db/jcl.db"
                    },
                    "config": {
                        "main": "data/config.json"
                    }
                },
                "last_selected_dir": ""
            }
            self._save_paths(default_paths)
            return default_paths
    
    def _get_project_root(self) -> str:
        """Proje kök dizinini bulmaya çalışır"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        while current_dir:
            if os.path.exists(os.path.join(current_dir, "main.py")):
                return current_dir
            parent = os.path.dirname(current_dir)
            if parent == current_dir:
                break
            current_dir = parent
        return ""
    
    def _select_base_dir(self) -> str:
        """Kullanıcıdan ana dizin seçmesini ister"""
        root = tk.Tk()
        root.withdraw()
        
        dir_path = filedialog.askdirectory(
            title="Uygulama Ana Dizinini Seçin",
            mustexist=True
        )
        
        if not dir_path:
            raise Exception("Ana dizin seçilmedi!")
            
        return dir_path
    
    def _save_paths(self, paths: dict):
        """Yol konfigürasyonunu kaydeder"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(paths, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Yol konfigürasyonu kaydedilemedi: {str(e)}")
    
    def get_path(self, *path_keys: str) -> str:
        """Belirtilen yolu döndürür"""
        current = self.paths["paths"]
        for key in path_keys[:-1]:
            current = current[key]
        
        path = os.path.join(self.paths["base_dir"], current[path_keys[-1]])
        return os.path.normpath(path)
    
    def update_base_dir(self):
        """Ana dizini günceller"""
        self.paths["base_dir"] = self._select_base_dir()
        self._save_paths(self.paths) 