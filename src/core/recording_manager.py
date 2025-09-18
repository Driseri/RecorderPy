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
        try:
            self.is_recording = False
            if self.process and self.process.poll() is None:
                try:
                    # Пытаемся корректно завершить процесс
                    self.process.communicate(input=b'q', timeout=5)
                    logger.info(f"Запись {self.name} корректно остановлена")
                except subprocess.TimeoutExpired:
                    # Если процесс не отвечает, принудительно завершаем
                    logger.warning(f"Принудительное завершение записи {self.name}")
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        logger.error(f"Принудительное убийство процесса записи {self.name}")
                        self.process.kill()
                        self.process.wait()
                except Exception as e:
                    logger.error(f"Ошибка при корректном завершении записи {self.name}: {e}")
                    # Пытаемся принудительно завершить
                    try:
                        self.process.terminate()
                        self.process.wait(timeout=3)
                    except Exception:
                        self.process.kill()
                        self.process.wait()
        except Exception as e:
            logger.error(f"Критическая ошибка остановки записи {self.name}: {e}")
    
    def run(self):
        """Запуск записи"""
        try:
            # Валидация входных параметров
            if not self.rtsp_url or not self.output_path:
                error_msg = f"Некорректные параметры записи: rtsp_url='{self.rtsp_url}', output_path='{self.output_path}'"
                logger.error(error_msg)
                self.recording_error.emit(self.name, error_msg)
                return
            
            # Создаем директорию если не существует
            try:
                os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
            except (OSError, PermissionError) as e:
                error_msg = f"Не удалось создать директорию для записи: {e}"
                logger.error(error_msg)
                self.recording_error.emit(self.name, error_msg)
                return
            
            # Команда FFmpeg для записи
            cmd = [
                'ffmpeg',
                '-thread_queue_size', '1024',
                '-use_wallclock_as_timestamps', '1',
                '-rtsp_transport', 'tcp',
                '-i', self.rtsp_url,
                '-map_metadata', '0',
                '-c', 'copy',
                '-y',  # Перезаписывать файл если существует
                self.output_path
            ]
            
            logger.info(f"Начинаю запись {self.name}: {self.rtsp_url} -> {self.output_path}")
            
            try:
                self.process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=False
                )
            except FileNotFoundError:
                error_msg = "FFmpeg не найден в системе. Убедитесь, что FFmpeg установлен и доступен в PATH"
                logger.error(error_msg)
                self.recording_error.emit(self.name, error_msg)
                return
            except Exception as e:
                error_msg = f"Ошибка запуска процесса FFmpeg: {e}"
                logger.error(error_msg)
                self.recording_error.emit(self.name, error_msg)
                return
            
            # Ожидаем завершения процесса
            error_output = []
            while self.is_recording and self.process.poll() is None:
                try:
                    # Читаем stderr для отслеживания ошибок
                    if self.process.stderr:
                        stderr_line = self.process.stderr.readline()
                        if stderr_line:
                            error_output.append(stderr_line.decode('utf-8', errors='ignore'))
                            # Ограничиваем размер буфера ошибок
                            if len(error_output) > 100:
                                error_output = error_output[-50:]
                except Exception:
                    pass  # Игнорируем ошибки чтения stderr
                
                self.msleep(100)
            
            # Проверяем код завершения процесса
            if self.process.poll() is not None and self.process.returncode != 0:
                error_msg = f"FFmpeg завершился с ошибкой (код {self.process.returncode})"
                if error_output:
                    error_msg += f": {''.join(error_output[-5:])}"  # Последние 5 строк ошибок
                logger.error(error_msg)
                self.recording_error.emit(self.name, error_msg)
                return
            
            if not self.is_recording:
                # Корректное завершение по запросу пользователя
                try:
                    self.process.communicate(input=b'q', timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.terminate()
                    self.process.wait(timeout=3)
                except Exception:
                    pass
            
            self.recording_finished.emit(self.name)
            logger.info(f"Запись {self.name} успешно завершена")
            
        except Exception as e:
            error_msg = f"Критическая ошибка записи {self.name}: {e}"
            logger.error(error_msg)
            self.recording_error.emit(self.name, error_msg)
        finally:
            # Убеждаемся что процесс завершен
            if self.process and self.process.poll() is None:
                try:
                    self.process.terminate()
                    self.process.wait(timeout=3)
                except Exception:
                    try:
                        self.process.kill()
                        self.process.wait()
                    except Exception:
                        pass


class RecordingManager:
    """
    Менеджер для управления множественными записями
    """
    
    def __init__(self):
        try:
            self.active_recordings = {}
            self.save_path = config_manager.get("main", "savePath", "recordings/")
            
            # Проверяем и создаем директорию для сохранения
            try:
                os.makedirs(self.save_path, exist_ok=True)
                logger.info(f"Директория для записей: {self.save_path}")
            except (OSError, PermissionError) as e:
                logger.error(f"Не удалось создать директорию для записей {self.save_path}: {e}")
                # Используем временную директорию как fallback
                import tempfile
                self.save_path = os.path.join(tempfile.gettempdir(), "recorder_py")
                os.makedirs(self.save_path, exist_ok=True)
                logger.warning(f"Используется временная директория: {self.save_path}")
                
        except Exception as e:
            logger.error(f"Критическая ошибка инициализации RecordingManager: {e}")
            self.active_recordings = {}
            self.save_path = "recordings/"
        
    def start_recording(self, camera_name, rtsp_url):
        """Начать запись камеры"""
        try:
            # Валидация входных параметров
            if not camera_name or not rtsp_url:
                logger.error(f"Некорректные параметры записи: camera_name='{camera_name}', rtsp_url='{rtsp_url}'")
                return False
                
            if camera_name in self.active_recordings:
                logger.warning(f"Запись {camera_name} уже активна")
                return False
            
            # Проверяем доступность директории для сохранения
            if not os.path.exists(self.save_path):
                try:
                    os.makedirs(self.save_path, exist_ok=True)
                except (OSError, PermissionError) as e:
                    logger.error(f"Не удалось создать директорию для записи: {e}")
                    return False
            
            # Генерируем имя файла
            try:
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                # Очищаем имя камеры от недопустимых символов
                safe_camera_name = "".join(c for c in camera_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                filename = f"{safe_camera_name}_{timestamp}.mp4"
                output_path = os.path.join(self.save_path, filename)
                
                # Проверяем что файл не существует (на случай быстрых повторных запусков)
                counter = 1
                base_output_path = output_path
                while os.path.exists(output_path):
                    name, ext = os.path.splitext(base_output_path)
                    output_path = f"{name}_{counter}{ext}"
                    counter += 1
                    
            except Exception as e:
                logger.error(f"Ошибка генерации имени файла для {camera_name}: {e}")
                return False
            
            # Создаем поток записи
            try:
                recording_thread = RecordingThread(rtsp_url, output_path, camera_name)
                recording_thread.recording_finished.connect(self._on_recording_finished)
                recording_thread.recording_error.connect(self._on_recording_error)
                
                # Запускаем запись
                recording_thread.start()
                self.active_recordings[camera_name] = recording_thread
                
                logger.info(f"Запись {camera_name} начата: {output_path}")
                return True
                
            except Exception as e:
                logger.error(f"Ошибка создания потока записи для {camera_name}: {e}")
                return False
             
        except Exception as e:
            logger.error(f"Критическая ошибка начала записи {camera_name}: {e}")
            return False
    
    def stop_recording(self, camera_name):
        """Остановить запись камеры"""
        try:
            if not camera_name:
                logger.error("Не указано имя камеры для остановки записи")
                return False
                
            if camera_name not in self.active_recordings:
                logger.warning(f"Запись {camera_name} не найдена")
                return False
            
            recording_thread = self.active_recordings[camera_name]
            if recording_thread and recording_thread.isRunning():
                recording_thread.stop_recording()
                # Ждем завершения потока с таймаутом
                if not recording_thread.wait(5000):  # 5 секунд
                    logger.warning(f"Поток записи {camera_name} не завершился в течение 5 секунд")
                    recording_thread.terminate()
                    if not recording_thread.wait(2000):  # еще 2 секунды
                        logger.error(f"Принудительное завершение потока записи {camera_name}")
                        
            # Удаляем из активных записей
            if camera_name in self.active_recordings:
                del self.active_recordings[camera_name]
                
            logger.info(f"Запись {camera_name} остановлена")
            return True
            
        except Exception as e:
            logger.error(f"Критическая ошибка остановки записи {camera_name}: {e}")
            # Принудительно удаляем из активных записей
            if camera_name in self.active_recordings:
                del self.active_recordings[camera_name]
            return False
    
    def stop_all_recordings(self):
        """Остановить все активные записи"""
        try:
            camera_names = list(self.active_recordings.keys())
            success_count = 0
            
            for camera_name in camera_names:
                try:
                    if self.stop_recording(camera_name):
                        success_count += 1
                except Exception as e:
                    logger.error(f"Ошибка остановки записи {camera_name}: {e}")
            
            logger.info(f"Остановлено {success_count} из {len(camera_names)} записей")
            return success_count == len(camera_names)
            
        except Exception as e:
            logger.error(f"Критическая ошибка остановки всех записей: {e}")
            # Принудительно очищаем все активные записи
            self.active_recordings.clear()
            return False
    
    def get_active_recordings(self):
        """Получить список активных записей"""
        try:
            # Проверяем что потоки действительно активны
            active_names = []
            for camera_name, thread in list(self.active_recordings.items()):
                if thread and thread.isRunning():
                    active_names.append(camera_name)
                else:
                    # Удаляем неактивные потоки
                    del self.active_recordings[camera_name]
            
            return active_names
            
        except Exception as e:
            logger.error(f"Ошибка получения списка активных записей: {e}")
            return []
    
    def is_recording(self, camera_name):
        """Проверить, идет ли запись камеры"""
        try:
            if not camera_name or camera_name not in self.active_recordings:
                return False
                
            thread = self.active_recordings[camera_name]
            if thread and thread.isRunning():
                return True
            else:
                # Удаляем неактивный поток
                del self.active_recordings[camera_name]
                return False
                
        except Exception as e:
            logger.error(f"Ошибка проверки статуса записи {camera_name}: {e}")
            return False
    
    def _on_recording_finished(self, camera_name):
        """Обработчик завершения записи"""
        try:
            if camera_name in self.active_recordings:
                del self.active_recordings[camera_name]
            logger.info(f"Запись {camera_name} завершена")
        except Exception as e:
            logger.error(f"Ошибка обработки завершения записи {camera_name}: {e}")
    
    def _on_recording_error(self, camera_name, error):
        """Обработчик ошибки записи"""
        try:
            if camera_name in self.active_recordings:
                del self.active_recordings[camera_name]
            logger.error(f"Ошибка записи {camera_name}: {error}")
        except Exception as e:
            logger.error(f"Ошибка обработки ошибки записи {camera_name}: {e}")


# Глобальный экземпляр менеджера записи
recording_manager = RecordingManager()