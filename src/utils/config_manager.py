import configparser
import os
from pathlib import Path
from typing import Any, Optional
from ..utils.logger import logger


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
        try:
            self._config = configparser.ConfigParser()
            
            # Путь к конфигурационному файлу
            config_path = Path(__file__).parent.parent.parent / "config" / "config.ini"
            template_path = Path(__file__).parent.parent.parent / "config" / "config_template.ini"
            
            # Если основной конфиг не существует, копируем из шаблона
            if not config_path.exists() and template_path.exists():
                try:
                    import shutil
                    config_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(template_path, config_path)
                    logger.info(f"Конфигурация скопирована из шаблона: {template_path} -> {config_path}")
                except (OSError, PermissionError) as e:
                    logger.error(f"Ошибка копирования шаблона конфигурации: {e}")
                    # Продолжаем с созданием конфигурации по умолчанию
            
            # Загружаем конфигурацию
            if config_path.exists():
                try:
                    self._config.read(config_path, encoding='utf-8')
                    logger.info(f"Конфигурация успешно загружена из {config_path}")
                except (configparser.Error, UnicodeDecodeError) as e:
                    logger.error(f"Ошибка чтения конфигурации из {config_path}: {e}")
                    logger.info("Создаю конфигурацию по умолчанию")
                    self._create_default_config(config_path)
            else:
                # Создаем базовую конфигурацию
                logger.info("Файл конфигурации не найден, создаю конфигурацию по умолчанию")
                self._create_default_config(config_path)
                
        except Exception as e:
            logger.error(f"Критическая ошибка при загрузке конфигурации: {e}")
            # Создаем минимальную рабочую конфигурацию в памяти
            self._config = configparser.ConfigParser()
            self._create_minimal_config()
    
    def _create_minimal_config(self):
        """Создание минимальной конфигурации в памяти при критических ошибках"""
        try:
            self._config['DEFAULT'] = {
                'app_name': 'RecorderPy',
                'version': '1.0.0',
                'debug': 'False'
            }
            logger.info("Создана минимальная конфигурация в памяти")
        except Exception as e:
            logger.error(f"Не удалось создать даже минимальную конфигурацию: {e}")
    
    def _create_default_config(self, config_path: Path):
        """Создание конфигурации по умолчанию"""
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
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
            
            try:
                with open(config_path, 'w', encoding='utf-8') as f:
                    self._config.write(f)
                logger.info(f"Конфигурация по умолчанию создана: {config_path}")
            except (OSError, PermissionError) as e:
                logger.error(f"Не удалось сохранить конфигурацию в файл {config_path}: {e}")
                logger.info("Конфигурация будет использоваться только в памяти")
                
        except Exception as e:
            logger.error(f"Ошибка создания конфигурации по умолчанию: {e}")
            # Создаем минимальную конфигурацию
            self._create_minimal_config()
    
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
        try:
            if not self._config:
                logger.error("Конфигурация не инициализирована")
                return
                
            if not self._config.has_section(section):
                self._config.add_section(section)
            self._config.set(section, key, str(value))
            logger.debug(f"Установлено значение конфигурации: [{section}] {key} = {value}")
            
        except Exception as e:
            logger.error(f"Ошибка установки значения конфигурации [{section}] {key}: {e}")
    
    def save(self):
        """Сохранить конфигурацию"""
        try:
            if not self._config:
                logger.error("Нет конфигурации для сохранения")
                return False
                
            config_path = Path(__file__).parent.parent.parent / "config" / "config.ini"
            
            # Создаем директорию если не существует
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Создаем резервную копию если файл существует
            if config_path.exists():
                backup_path = config_path.with_suffix('.ini.backup')
                try:
                    import shutil
                    shutil.copy2(config_path, backup_path)
                    logger.debug(f"Создана резервная копия конфигурации: {backup_path}")
                except Exception as e:
                    logger.warning(f"Не удалось создать резервную копию: {e}")
            
            # Сохраняем конфигурацию
            with open(config_path, 'w', encoding='utf-8') as f:
                self._config.write(f)
            logger.info(f"Конфигурация сохранена: {config_path}")
            return True
            
        except (OSError, PermissionError) as e:
            logger.error(f"Ошибка доступа к файлу конфигурации: {e}")
            return False
        except Exception as e:
            logger.error(f"Неожиданная ошибка при сохранении конфигурации: {e}")
            return False


# Глобальный экземпляр менеджера конфигурации
config_manager = ConfigManager()