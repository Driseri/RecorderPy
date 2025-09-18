import vlc
from PySide6.QtCore import QThread
from ..utils.logger import logger
import os
import time


class MediaPlayer(QThread):
    """
    Медиаплеер для воспроизведения RTSP потоков
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        try:
            # Инициализация VLC с обработкой ошибок
            self.instance = None
            self.media = None
            self.player = None
            self._is_initialized = False
            
            # Попытка создания экземпляра VLC
            try:
                self.instance = vlc.Instance(['--no-xlib'])  # Для совместимости с различными системами
                if not self.instance:
                    raise RuntimeError("Не удалось создать экземпляр VLC")
                
                self.player = self.instance.media_player_new()
                if not self.player:
                    raise RuntimeError("Не удалось создать медиаплеер VLC")
                
                self._is_initialized = True
                logger.info("MediaPlayer успешно инициализирован")
                
            except Exception as vlc_error:
                logger.error(f"Критическая ошибка инициализации VLC: {vlc_error}")
                # Попытка создания минимального экземпляра
                try:
                    self.instance = vlc.Instance()
                    self.player = self.instance.media_player_new()
                    self._is_initialized = True
                    logger.warning("MediaPlayer инициализирован с базовыми настройками")
                except Exception as fallback_error:
                    logger.critical(f"Полный сбой инициализации MediaPlayer: {fallback_error}")
                    self._is_initialized = False
                    
        except Exception as e:
            logger.critical(f"Критическая ошибка конструктора MediaPlayer: {e}")
            self._is_initialized = False

    def _check_initialization(self):
        """Проверка инициализации плеера"""
        if not self._is_initialized or not self.player:
            logger.error("MediaPlayer не инициализирован")
            return False
        return True

    def set_uri(self, uri):
        """Установить URI для воспроизведения"""
        try:
            if not self._check_initialization():
                return False
                
            # Валидация URI
            if not uri or not isinstance(uri, str):
                logger.error("Некорректный URI")
                return False
                
            uri = uri.strip()
            if not uri:
                logger.error("Пустой URI")
                return False
            
            # Проверка доступности файла для локальных путей
            if not uri.startswith(('http://', 'https://', 'rtsp://', 'rtmp://')):
                if not os.path.exists(uri):
                    logger.error(f"Файл не найден: {uri}")
                    return False
                if not os.access(uri, os.R_OK):
                    logger.error(f"Нет доступа к файлу: {uri}")
                    return False
            
            # Освобождение предыдущего медиа
            if self.media:
                try:
                    self.media.release()
                except:
                    pass
            
            # Создание нового медиа
            self.media = self.instance.media_new(uri)
            if not self.media:
                logger.error(f"Не удалось создать медиа для URI: {uri}")
                return False
                
            self.player.set_media(self.media)
            logger.info(f"URI успешно установлен: {uri}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки URI '{uri}': {e}")
            return False

    def play(self, path=None):
        """Начать воспроизведение"""
        try:
            if not self._check_initialization():
                return -1
            
            # Установка нового пути если указан
            if path:
                if not self.set_uri(path):
                    return -1
            
            # Проверка наличия медиа
            if not self.media:
                logger.warning("Медиа не установлено для воспроизведения")
                return -1
            
            # Попытка воспроизведения
            result = self.player.play()
            if result == 0:
                # Ожидание начала воспроизведения
                max_wait = 50  # 5 секунд
                wait_count = 0
                while wait_count < max_wait:
                    state = self.player.get_state()
                    if state == vlc.State.Playing:
                        logger.info("Воспроизведение успешно начато")
                        return 0
                    elif state == vlc.State.Error:
                        logger.error("Ошибка при запуске воспроизведения")
                        return -1
                    time.sleep(0.1)
                    wait_count += 1
                
                logger.warning("Воспроизведение запущено, но состояние неопределенно")
                return 0
            else:
                logger.error(f"Не удалось запустить воспроизведение, код: {result}")
                return -1
                
        except Exception as e:
            logger.error(f"Критическая ошибка воспроизведения: {e}")
            return -1

    def pause(self):
        """Приостановить воспроизведение"""
        try:
            if not self._check_initialization():
                return False
                
            if not self.is_playing():
                logger.warning("Воспроизведение уже приостановлено или остановлено")
                return True
            
            self.player.pause()
            logger.info("Воспроизведение приостановлено")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка паузы: {e}")
            return False

    def resume(self):
        """Возобновить воспроизведение"""
        try:
            if not self._check_initialization():
                return False
                
            state = self.get_state()
            if state == 1:  # Уже воспроизводится
                logger.info("Воспроизведение уже активно")
                return True
            elif state == 0:  # На паузе
                self.player.play()
                logger.info("Воспроизведение возобновлено")
                return True
            else:
                logger.warning("Невозможно возобновить воспроизведение в текущем состоянии")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка возобновления: {e}")
            return False

    def stop(self):
        """Остановить воспроизведение"""
        try:
            if not self._check_initialization():
                return False
                
            self.player.stop()
            
            # Ожидание остановки
            max_wait = 30
            wait_count = 0
            while wait_count < max_wait:
                if not self.is_playing():
                    break
                time.sleep(0.1)
                wait_count += 1
            
            logger.info("Воспроизведение остановлено")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка остановки: {e}")
            return False

    def release(self):
        """Освободить ресурсы"""
        try:
            logger.info("Начинаем освобождение ресурсов MediaPlayer")
            
            # Остановка воспроизведения
            try:
                if self.player and self.is_playing():
                    self.stop()
            except:
                pass
            
            # Освобождение плеера
            if self.player:
                try:
                    self.player.release()
                    logger.debug("Плеер освобожден")
                except Exception as e:
                    logger.warning(f"Ошибка освобождения плеера: {e}")
                finally:
                    self.player = None
            
            # Освобождение медиа
            if self.media:
                try:
                    self.media.release()
                    logger.debug("Медиа освобождено")
                except Exception as e:
                    logger.warning(f"Ошибка освобождения медиа: {e}")
                finally:
                    self.media = None
            
            # Освобождение экземпляра VLC
            if self.instance:
                try:
                    self.instance.release()
                    logger.debug("Экземпляр VLC освобожден")
                except Exception as e:
                    logger.warning(f"Ошибка освобождения экземпляра VLC: {e}")
                finally:
                    self.instance = None
            
            self._is_initialized = False
            logger.info("Ресурсы MediaPlayer успешно освобождены")
            return True
            
        except Exception as e:
            logger.error(f"Критическая ошибка освобождения ресурсов: {e}")
            return False

    def is_playing(self):
        """Проверить, воспроизводится ли медиа"""
        try:
            if not self._check_initialization():
                return False
            return bool(self.player.is_playing())
        except Exception as e:
            logger.error(f"Ошибка проверки состояния воспроизведения: {e}")
            return False

    def get_time(self):
        """Получить текущее время воспроизведения"""
        try:
            if not self._check_initialization():
                return 0
            time_ms = self.player.get_time()
            return max(0, time_ms)  # Защита от отрицательных значений
        except Exception as e:
            logger.error(f"Ошибка получения времени: {e}")
            return 0

    def set_time(self, ms):
        """Установить время воспроизведения"""
        try:
            if not self._check_initialization():
                return -1
                
            if not isinstance(ms, (int, float)) or ms < 0:
                logger.error(f"Некорректное значение времени: {ms}")
                return -1
            
            # Проверка длительности медиа
            length = self.get_length()
            if length > 0 and ms > length:
                logger.warning(f"Время {ms} превышает длительность медиа {length}")
                ms = length
            
            result = self.player.set_time(int(ms))
            if result == 0:
                logger.debug(f"Время установлено: {ms}ms")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка установки времени: {e}")
            return -1

    def get_length(self):
        """Получить общую длительность медиа"""
        try:
            if not self._check_initialization():
                return 0
            length = self.player.get_length()
            return max(0, length)  # Защита от отрицательных значений
        except Exception as e:
            logger.error(f"Ошибка получения длительности: {e}")
            return 0

    def get_volume(self):
        """Получить текущую громкость"""
        try:
            if not self._check_initialization():
                return 0
            volume = self.player.audio_get_volume()
            return max(0, min(100, volume))  # Ограничение 0-100
        except Exception as e:
            logger.error(f"Ошибка получения громкости: {e}")
            return 0

    def set_volume(self, volume):
        """Установить громкость (0-100)"""
        try:
            if not self._check_initialization():
                return -1
                
            if not isinstance(volume, (int, float)):
                logger.error(f"Некорректный тип громкости: {type(volume)}")
                return -1
            
            # Ограничение диапазона
            volume = max(0, min(100, int(volume)))
            
            result = self.player.audio_set_volume(volume)
            if result == 0:
                logger.debug(f"Громкость установлена: {volume}")
            else:
                logger.warning(f"Не удалось установить громкость: {volume}")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка установки громкости: {e}")
            return -1

    def get_state(self):
        """Получить текущее состояние плеера"""
        try:
            if not self._check_initialization():
                return -1
                
            state = self.player.get_state()
            if state == vlc.State.Playing:
                return 1
            elif state == vlc.State.Paused:
                return 0
            elif state == vlc.State.Error:
                logger.warning("Плеер в состоянии ошибки")
                return -1
            else:
                return -1
                
        except Exception as e:
            logger.error(f"Ошибка получения состояния: {e}")
            return -1

    def get_position(self):
        """Получить текущую позицию (0.0-1.0)"""
        try:
            if not self._check_initialization():
                return 0.0
            position = self.player.get_position()
            return max(0.0, min(1.0, position))  # Ограничение 0.0-1.0
        except Exception as e:
            logger.error(f"Ошибка получения позиции: {e}")
            return 0.0

    def set_position(self, position):
        """Установить позицию (0.0-1.0)"""
        try:
            if not self._check_initialization():
                return -1
                
            if not isinstance(position, (int, float)):
                logger.error(f"Некорректный тип позиции: {type(position)}")
                return -1
            
            # Ограничение диапазона
            position = max(0.0, min(1.0, float(position)))
            
            result = self.player.set_position(position)
            if result == 0:
                logger.debug(f"Позиция установлена: {position}")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка установки позиции: {e}")
            return -1

    def get_rate(self):
        """Получить скорость воспроизведения"""
        try:
            if not self._check_initialization():
                return 1.0
            rate = self.player.get_rate()
            return max(0.1, min(10.0, rate))  # Разумные ограничения
        except Exception as e:
            logger.error(f"Ошибка получения скорости: {e}")
            return 1.0

    def set_rate(self, rate):
        """Установить скорость воспроизведения"""
        try:
            if not self._check_initialization():
                return -1
                
            if not isinstance(rate, (int, float)):
                logger.error(f"Некорректный тип скорости: {type(rate)}")
                return -1
            
            # Ограничение разумными значениями
            rate = max(0.1, min(10.0, float(rate)))
            
            result = self.player.set_rate(rate)
            if result == 0:
                logger.debug(f"Скорость установлена: {rate}")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка установки скорости: {e}")
            return -1

    def set_ratio(self, ratio):
        """Установить соотношение сторон"""
        try:
            if not self._check_initialization():
                return False
                
            if not ratio or not isinstance(ratio, str):
                logger.error("Некорректное соотношение сторон")
                return False
            
            self.player.video_set_scale(0)
            self.player.video_set_aspect_ratio(ratio)
            logger.info(f"Соотношение сторон установлено: {ratio}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки соотношения сторон: {e}")
            return False

    def add_callback(self, event_type, callback):
        """Добавить обработчик события"""
        try:
            if not self._check_initialization():
                return False
                
            if not callable(callback):
                logger.error("Обработчик должен быть вызываемым объектом")
                return False
            
            event_manager = self.player.event_manager()
            if not event_manager:
                logger.error("Не удалось получить менеджер событий")
                return False
                
            event_manager.event_attach(event_type, callback)
            logger.debug(f"Обработчик события {event_type} добавлен")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка добавления обработчика события: {e}")
            return False

    def remove_callback(self, event_type, callback):
        """Удалить обработчик события"""
        try:
            if not self._check_initialization():
                return False
                
            event_manager = self.player.event_manager()
            if not event_manager:
                logger.error("Не удалось получить менеджер событий")
                return False
                
            event_manager.event_detach(event_type, callback)
            logger.debug(f"Обработчик события {event_type} удален")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка удаления обработчика события: {e}")
            return False

    def run(self):
        """Запуск потока"""
        try:
            if not self._check_initialization():
                logger.error("Невозможно запустить поток - MediaPlayer не инициализирован")
                return
                
            logger.info("MediaPlayer поток запущен")
            
            # Основной цикл потока с обработкой ошибок
            try:
                self.exec()
            except Exception as e:
                logger.error(f"Ошибка в основном цикле MediaPlayer: {e}")
            finally:
                logger.info("MediaPlayer поток завершен")
                
        except Exception as e:
            logger.critical(f"Критическая ошибка запуска потока MediaPlayer: {e}")

    def __del__(self):
        """Деструктор с безопасным освобождением ресурсов"""
        try:
            if hasattr(self, '_is_initialized') and self._is_initialized:
                self.release()
        except:
            pass  # Игнорируем ошибки в деструкторе