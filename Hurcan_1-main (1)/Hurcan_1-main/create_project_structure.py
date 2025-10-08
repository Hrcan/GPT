import os
import json

def create_directory_structure():
    """Proje dizin yapısını oluşturur"""
    
    # Ana dizin yapısı
    directories = [
        'src',
        'src/database',
        'src/ui',
        'src/utils',
        'src/models',
        'data',
        'data/excel',
        'data/logs',
        'data/db',
        'tests'
    ]
    
    # __init__.py dosyaları için dizinler
    init_directories = [
        'src',
        'src/database',
        'src/ui',
        'src/utils',
        'src/models',
        'tests'
    ]
    
    # Boş Python dosyaları
    python_files = {
        'main.py': '',
        'src/database/db_manager.py': '',
        'src/ui/main_window.py': '',
        'src/ui/excel_tab.py': '',
        'src/ui/search_tab.py': '',
        'src/ui/log_tab.py': '',
        'src/utils/excel_handler.py': '',
        'src/utils/logger.py': '',
        'src/utils/config.py': '',
        'src/models/entities.py': '',
        'tests/test_db.py': ''
    }
    
    # Varsayılan config.json içeriği
    default_config = {
        "excel_dir": "data/excel",
        "log_dir": "data/logs",
        "db_path": "data/db/jcl_veritabani.db",
        "window_size": {
            "width": 1000,
            "height": 800
        },
        "last_directory": None,
        "date_format": "%Y-%m-%d_%H-%M-%S"
    }
    
    # requirements.txt içeriği
    requirements = [
        "pandas",
        "openpyxl",
        "pillow"
    ]
    
    try:
        # Dizinleri oluştur
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            print(f"Dizin oluşturuldu: {directory}")
        
        # __init__.py dosyalarını oluştur
        for init_dir in init_directories:
            init_file = os.path.join(init_dir, '__init__.py')
            if not os.path.exists(init_file):
                with open(init_file, 'w', encoding='utf-8') as f:
                    pass
                print(f"Dosya oluşturuldu: {init_file}")
        
        # Python dosyalarını oluştur
        for file_path, content in python_files.items():
            if not os.path.exists(file_path):
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"Dosya oluşturuldu: {file_path}")
        
        # config.json oluştur
        config_path = 'data/config.json'
        if not os.path.exists(config_path):
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4)
            print(f"Dosya oluşturuldu: {config_path}")
        
        # requirements.txt oluştur
        with open('requirements.txt', 'w', encoding='utf-8') as f:
            f.write('\n'.join(requirements))
        print("Dosya oluşturuldu: requirements.txt")
        
        print("\nProje yapısı başarıyla oluşturuldu!")
        
    except Exception as e:
        print(f"Hata oluştu: {str(e)}")

if __name__ == "__main__":
    create_directory_structure() 