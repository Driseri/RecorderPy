import subprocess
import os
from PySide6.QtCore import QThread, Signal
from ..utils.logger import logger
from ..utils.config_manager import config_manager


class RecordingThread(QThread):
    """
    Поток для записи одного RTSP потока
    """
    
    recording_finished = Signal(str)
    recording_error = Signal(str, str)
    
    def __init__(self, rtsp_url, output_path, name, parent=None):
        super().__init__(parent)
        self.rtsp_url = rtsp_url
        self.output_path = output_path
        self.name = name
        self.is_recording = True
        self.process = None
        
    def stop_recording(self):
        """Остановить запись"""
        self.is_recording = False
        if self.process:
            try:
                self.process.communicate(b'q')
                logger.info(f"Запись {self.name} остановлена")
            except Exception as e:
                logger.error(f"Ошибка остановки записи {self.name}: {e}")
    
    def run(self):
        """Запуск записи"""
        try:
            # Создаем директорию если не существует
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
            
            # Команда FFmpeg для записи
            cmd = [
                'ffmpeg',
                '-thread_queue_size', '1024',
                '-use_wallclock_as_timestamps', '1',
                '-rtsp_transport', 'tcp',
                '-i', self.rtsp_url,
                '-map_metadata', '0',
                '-c', 'copy',
                self.output_path
            ]
            
            logger.info(f"Начинаю запись {self.name}: {self.rtsp_url}")
            
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Ожидаем завершения процесса
            while self.is_recording and self.process.poll() is None:
                self.msleep(100)
            
            if not self.is_recording:
                self.process.communicate(b'q')
            
            self.recording_finished.emit(self.name)
            
        except Exception as e:
            error_msg = f"Ошибка записи {self.name}: {e}"
            logger.error(error_msg)
            self.recording_error.emit(self.name, str(e))


class RecordingManager:
    """
    Менеджер для управления множественными записями
    """
    
    def __init__(self):
        self.active_recordings = {}
        self.save_path = config_manager.get("main", "savePath", "recordings/")
        
    def start_recording(self, camera_name, rtsp_url):
        """Начать запись камеры"""
        if camera_name in self.active_recordings:
            logger.warning(f"Запись {camera_name} уже активна")
            return False
        
        try:
            # Генерируем имя файла
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{camera_name}_{timestamp}.mp4"
            output_path = os.path.join(self.save_path, filename)
            
            # Создаем поток записи
            recording_thread = RecordingThread(rtsp_url, output_path, camera_name)
            recording_thread.recording_finished.connect(self._on_recording_finished)
            recording_thread.recording_error.connect(self._on_recording_error)
            
            # Запускаем запись
            recording_thread.start()
            self.active_recordings[camera_name] = recording_thread
            
            logger.info(f"Запись {camera_name} начата: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка начала записи {camera_name}: {e}")
            return False
    
    def stop_recording(self, camera_name):
        """Остановить запись камеры"""
        if camera_name not in self.active_recordings:
            logger.warning(f"Запись {camera_name} не найдена")
            return False
        
        try:
            recording_thread = self.active_recordings[camera_name]
            recording_thread.stop_recording()
            return True
        except Exception as e:
            logger.error(f"Ошибка остановки записи {camera_name}: {e}")
            return False
    
    def stop_all_recordings(self):
        """Остановить все активные записи"""
        for camera_name in list(self.active_recordings.keys()):
            self.stop_recording(camera_name)
    
    def get_active_recordings(self):
        """Получить список активных записей"""
        return list(self.active_recordings.keys())
    
    def is_recording(self, camera_name):
        """Проверить, идет ли запись камеры"""
        return camera_name in self.active_recordings
    
    def _on_recording_finished(self, camera_name):
        """Обработчик завершения записи"""
        if camera_name in self.active_recordings:
            del self.active_recordings[camera_name]
        logger.info(f"Запись {camera_name} завершена")
    
    def _on_recording_error(self, camera_name, error):
        """Обработчик ошибки записи"""
        if camera_name in self.active_recordings:
            del self.active_recordings[camera_name]
        logger.error(f"Ошибка записи {camera_name}: {error}")


# Глобальный экземпляр менеджера записи
recording_manager = RecordingManager()