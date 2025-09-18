import vlc
from PySide6.QtCore import QThread
from ..utils.logger import logger


class MediaPlayer(QThread):
    """
    Медиаплеер для воспроизведения RTSP потоков
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.instance = vlc.Instance()
        self.media = None
        self.player = self.instance.media_player_new()
        logger.info("MediaPlayer инициализирован")

    def set_uri(self, uri):
        """Установить URI для воспроизведения"""
        try:
            self.media = self.instance.media_new(uri)
            self.player.set_media(self.media)
            logger.info(f"URI установлен: {uri}")
        except Exception as e:
            logger.error(f"Ошибка установки URI: {e}")

    def play(self, path=None):
        """Начать воспроизведение"""
        try:
            if path:
                self.set_uri(path)
            
            if self.media:
                self.player.play()
                logger.info("Воспроизведение начато")
                return 0
            else:
                logger.warning("Медиа не установлено")
                return -1
        except Exception as e:
            logger.error(f"Ошибка воспроизведения: {e}")
            return -1

    def pause(self):
        """Приостановить воспроизведение"""
        try:
            self.player.pause()
            logger.info("Воспроизведение приостановлено")
        except Exception as e:
            logger.error(f"Ошибка паузы: {e}")

    def resume(self):
        """Возобновить воспроизведение"""
        try:
            self.player.play()
            logger.info("Воспроизведение возобновлено")
        except Exception as e:
            logger.error(f"Ошибка возобновления: {e}")

    def stop(self):
        """Остановить воспроизведение"""
        try:
            self.player.stop()
            logger.info("Воспроизведение остановлено")
        except Exception as e:
            logger.error(f"Ошибка остановки: {e}")

    def release(self):
        """Освободить ресурсы"""
        try:
            if self.player:
                self.player.release()
            if self.media:
                self.media.release()
            logger.info("Ресурсы медиаплеера освобождены")
        except Exception as e:
            logger.error(f"Ошибка освобождения ресурсов: {e}")

    def is_playing(self):
        """Проверить, воспроизводится ли медиа"""
        try:
            return self.player.is_playing()
        except Exception as e:
            logger.error(f"Ошибка проверки состояния: {e}")
            return False

    def get_time(self):
        """Получить текущее время воспроизведения"""
        try:
            return self.player.get_time()
        except Exception as e:
            logger.error(f"Ошибка получения времени: {e}")
            return 0

    def set_time(self, ms):
        """Установить время воспроизведения"""
        try:
            return self.player.set_time(ms)
        except Exception as e:
            logger.error(f"Ошибка установки времени: {e}")
            return -1

    def get_length(self):
        """Получить общую длительность медиа"""
        try:
            return self.player.get_length()
        except Exception as e:
            logger.error(f"Ошибка получения длительности: {e}")
            return 0

    def get_volume(self):
        """Получить текущую громкость"""
        try:
            return self.player.audio_get_volume()
        except Exception as e:
            logger.error(f"Ошибка получения громкости: {e}")
            return 0

    def set_volume(self, volume):
        """Установить громкость (0-100)"""
        try:
            return self.player.audio_set_volume(volume)
        except Exception as e:
            logger.error(f"Ошибка установки громкости: {e}")
            return -1

    def get_state(self):
        """Получить текущее состояние плеера"""
        try:
            state = self.player.get_state()
            if state == vlc.State.Playing:
                return 1
            elif state == vlc.State.Paused:
                return 0
            else:
                return -1
        except Exception as e:
            logger.error(f"Ошибка получения состояния: {e}")
            return -1

    def get_position(self):
        """Получить текущую позицию (0.0-1.0)"""
        try:
            return self.player.get_position()
        except Exception as e:
            logger.error(f"Ошибка получения позиции: {e}")
            return 0.0

    def set_position(self, position):
        """Установить позицию (0.0-1.0)"""
        try:
            return self.player.set_position(position)
        except Exception as e:
            logger.error(f"Ошибка установки позиции: {e}")
            return -1

    def get_rate(self):
        """Получить скорость воспроизведения"""
        try:
            return self.player.get_rate()
        except Exception as e:
            logger.error(f"Ошибка получения скорости: {e}")
            return 1.0

    def set_rate(self, rate):
        """Установить скорость воспроизведения"""
        try:
            return self.player.set_rate(rate)
        except Exception as e:
            logger.error(f"Ошибка установки скорости: {e}")
            return -1

    def set_ratio(self, ratio):
        """Установить соотношение сторон"""
        try:
            self.player.video_set_scale(0)
            self.player.video_set_aspect_ratio(ratio)
            logger.info(f"Соотношение сторон установлено: {ratio}")
        except Exception as e:
            logger.error(f"Ошибка установки соотношения сторон: {e}")

    def add_callback(self, event_type, callback):
        """Добавить обработчик события"""
        try:
            self.player.event_manager().event_attach(event_type, callback)
        except Exception as e:
            logger.error(f"Ошибка добавления обработчика: {e}")

    def remove_callback(self, event_type, callback):
        """Удалить обработчик события"""
        try:
            self.player.event_manager().event_detach(event_type, callback)
        except Exception as e:
            logger.error(f"Ошибка удаления обработчика: {e}")

    def run(self):
        """Запуск потока"""
        logger.info("MediaPlayer поток запущен")