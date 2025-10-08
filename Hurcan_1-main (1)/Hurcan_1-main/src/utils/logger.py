import logging
import os
from datetime import datetime
import sys

class CustomLogger:
    def __init__(self):
        self.logged_messages = set()  # Tekrar eden mesajları önlemek için set kullan
        
    def log_message(self, message, level=logging.INFO):
        """Mesajı loglar, tekrarları önler"""
        if message not in self.logged_messages:
            logging.log(level, message)
            self.logged_messages.add(message)
            
    def clear_logged_messages(self):
        """Kaydedilen mesajları temizler"""
        self.logged_messages.clear()

# Global logger instance
logger = CustomLogger()

class Logger:
    def __init__(self):
        """Logger'ı başlat"""
        try:
            # Log klasörünü oluştur
            log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "logs")
            os.makedirs(log_dir, exist_ok=True)
            
            # Log dosya adını tarih ile oluştur
            log_file = os.path.join(log_dir, f"jcl_analiz_{datetime.now().strftime('%Y%m%d')}.log")
            
            # Logger'ı yapılandır
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(log_file, encoding='utf-8'),
                    logging.StreamHandler()  # Konsola da yazdır
                ]
            )
            
            self.logger = logging.getLogger(__name__)
            self.logger.info("Logger başlatıldı")
            
        except Exception as e:
            print(f"Logger başlatma hatası: {str(e)}")
            raise
    
    def info(self, message):
        """Bilgi mesajı logla"""
        self.logger.info(message)
    
    def error(self, message):
        """Hata mesajı logla"""
        self.logger.error(message)
    
    def warning(self, message):
        """Uyarı mesajı logla"""
        self.logger.warning(message)
    
    def debug(self, message):
        """Debug mesajı logla"""
        self.logger.debug(message)
