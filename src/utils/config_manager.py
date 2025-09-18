import configparser
import os
from pathlib import Path
from typing import Any, Optional


class ConfigManager:
    """
    Централизованный менеджер конфигурации приложения
    """
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self._load_config()
    
    def _load_config(self):
        """Загрузка конфигурации"""
        self._config = configparser.ConfigParser()
        
        # Путь к конфигурационному файлу
        config_path = Path(__file__).parent.parent.parent / "config" / "config.ini"
        template_path = Path(__file__).parent.parent.parent / "config" / "config_template.ini"
        
        # Если основной конфиг не существует, копируем из шаблона
        if not config_path.exists() and template_path.exists():
            import shutil
            shutil.copy2(template_path, config_path)
        
        # Загружаем конфигурацию
        if config_path.exists():
            self._config.read(config_path, encoding='utf-8')
        else:
            # Создаем базовую конфигурацию
            self._create_default_config(config_path)
    
    def _create_default_config(self, config_path: Path):
        """Создание конфигурации по умолчанию"""
        config_path.parent.mkdir(exist_ok=True)
        
        self._config['DEFAULT'] = {
            'app_name': 'RecorderPy',
            'version': '1.0.0',
            'debug': 'False'
        }
        
        self._config['RECORDING'] = {
            'output_format': 'mp4',
            'quality': 'high',
            'fps': '30'
        }
        
        self._config['PATHS'] = {
            'output_dir': 'recordings',
            'temp_dir': 'temp'
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            self._config.write(f)
    
    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        """Получить значение из конфигурации"""
        try:
            return self._config.get(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def getint(self, section: str, key: str, fallback: int = 0) -> int:
        """Получить целое число из конфигурации"""
        try:
            return self._config.getint(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def getboolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """Получить булево значение из конфигурации"""
        try:
            return self._config.getboolean(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def set(self, section: str, key: str, value: str):
        """Установить значение в конфигурации"""
        if not self._config.has_section(section):
            self._config.add_section(section)
        self._config.set(section, key, str(value))
    
    def save(self):
        """Сохранить конфигурацию"""
        config_path = Path(__file__).parent.parent.parent / "config" / "config.ini"
        with open(config_path, 'w', encoding='utf-8') as f:
            self._config.write(f)


# Глобальный экземпляр менеджера конфигурации
config_manager = ConfigManager()