# API Документация RecorderPy

## Обзор

RecorderPy предоставляет API для управления записью RTSP потоков и взаимодействия с системой видеонаблюдения.

## Основные классы API

### AppCore

Главный класс для управления приложением.

#### Методы

##### `getCameras() -> dict`
Получить список доступных камер.

**Возвращает:**
```python
{
    "camera_id": {
        "name": "Camera Name",
        "rtsp": "rtsp://...",
        "status": "online|offline"
    }
}
```

##### `StartRecording()`
Начать запись выбранных камер.

**Использование:**
```python
app_core.StartRecording()
```

##### `recStop()`
Остановить все активные записи.

**Использование:**
```python
app_core.recStop()
```

##### `addSelect(rtsp: str, name: str)`
Добавить камеру в список для записи.

**Параметры:**
- `rtsp` (str): RTSP URL камеры
- `name` (str): Имя камеры

##### `clearSelected(room: str)`
Очистить выбранные камеры для комнаты.

**Параметры:**
- `room` (str): Идентификатор комнаты

##### `getFreeSpace() -> str`
Получить информацию о свободном месте на диске.

**Возвращает:**
- Строка с информацией о свободном месте

### MediaPlayer

Класс для воспроизведения медиа контента.

#### Методы

##### `play(path: str = None) -> int`
Начать воспроизведение.

**Параметры:**
- `path` (str, optional): Путь к медиафайлу или RTSP URL

**Возвращает:**
- `0`: Успех
- `-1`: Ошибка

##### `pause()`
Приостановить воспроизведение.

##### `stop()`
Остановить воспроизведение.

##### `set_volume(volume: int) -> int`
Установить громкость.

**Параметры:**
- `volume` (int): Громкость от 0 до 100

##### `get_volume() -> int`
Получить текущую громкость.

**Возвращает:**
- Текущая громкость (0-100)

##### `set_position(position: float) -> int`
Установить позицию воспроизведения.

**Параметры:**
- `position` (float): Позиция от 0.0 до 1.0

##### `get_position() -> float`
Получить текущую позицию.

**Возвращает:**
- Текущая позиция (0.0-1.0)

### RecordingManager

Менеджер для управления записями.

#### Методы

##### `start_recording(camera_name: str, rtsp_url: str) -> bool`
Начать запись камеры.

**Параметры:**
- `camera_name` (str): Имя камеры
- `rtsp_url` (str): RTSP URL

**Возвращает:**
- `True`: Запись начата успешно
- `False`: Ошибка начала записи

##### `stop_recording(camera_name: str) -> bool`
Остановить запись камеры.

**Параметры:**
- `camera_name` (str): Имя камеры

**Возвращает:**
- `True`: Запись остановлена успешно
- `False`: Ошибка остановки записи

##### `stop_all_recordings()`
Остановить все активные записи.

##### `get_active_recordings() -> list`
Получить список активных записей.

**Возвращает:**
- Список имен камер с активными записями

##### `is_recording(camera_name: str) -> bool`
Проверить, идет ли запись камеры.

**Параметры:**
- `camera_name` (str): Имя камеры

**Возвращает:**
- `True`: Запись активна
- `False`: Запись не активна

### ConfigManager

Менеджер конфигурации приложения.

#### Методы

##### `get(section: str, key: str, fallback: Any = None) -> Any`
Получить значение из конфигурации.

**Параметры:**
- `section` (str): Секция конфигурации
- `key` (str): Ключ параметра
- `fallback` (Any): Значение по умолчанию

**Пример:**
```python
save_path = config_manager.get("main", "savePath", "recordings/")
```

##### `getint(section: str, key: str, fallback: int = 0) -> int`
Получить целое число из конфигурации.

##### `getboolean(section: str, key: str, fallback: bool = False) -> bool`
Получить булево значение из конфигурации.

##### `set(section: str, key: str, value: str)`
Установить значение в конфигурации.

##### `save()`
Сохранить конфигурацию в файл.

### Logger

Система логирования приложения.

#### Методы

##### `debug(message: str)`
Записать отладочное сообщение.

##### `info(message: str)`
Записать информационное сообщение.

##### `warning(message: str)`
Записать предупреждение.

##### `error(message: str)`
Записать ошибку.

##### `critical(message: str)`
Записать критическую ошибку.

## Сигналы Qt

### RecordingThread

#### `recording_finished(str)`
Сигнал завершения записи.

**Параметры:**
- `camera_name` (str): Имя камеры

#### `recording_error(str, str)`
Сигнал ошибки записи.

**Параметры:**
- `camera_name` (str): Имя камеры
- `error` (str): Описание ошибки

## Примеры использования

### Начать запись камеры

```python
from src.core.recording_manager import recording_manager

# Начать запись
success = recording_manager.start_recording(
    "Camera_01", 
    "rtsp://192.168.1.100/stream"
)

if success:
    print("Запись начата")
else:
    print("Ошибка начала записи")
```

### Воспроизведение RTSP потока

```python
from src.core.media_player import MediaPlayer

player = MediaPlayer()
player.set_uri("rtsp://192.168.1.100/stream")
player.play()
player.set_volume(50)
```

### Работа с конфигурацией

```python
from src.utils.config_manager import config_manager

# Получить настройки
save_path = config_manager.get("main", "savePath", "recordings/")
fps = config_manager.getint("recording", "fps", 30)

# Установить настройки
config_manager.set("recording", "quality", "high")
config_manager.save()
```

### Логирование

```python
from src.utils.logger import logger

logger.info("Приложение запущено")
logger.warning("Низкое место на диске")
logger.error("Ошибка подключения к камере")
```

## Обработка ошибок

### Типичные ошибки

1. **Ошибка подключения к RTSP**
   - Проверить URL и доступность камеры
   - Проверить сетевое соединение

2. **Ошибка записи**
   - Проверить свободное место на диске
   - Проверить права доступа к папке записи

3. **Ошибка конфигурации**
   - Проверить синтаксис config.ini
   - Проверить существование файлов конфигурации

### Рекомендации

- Всегда проверяйте возвращаемые значения методов
- Используйте try-catch блоки для критических операций
- Мониторьте логи для диагностики проблем
- Регулярно проверяйте свободное место на диске

## Конфигурационные файлы

### config.ini

```ini
[main]
disk = C:
cameras = config/db-rooms.json
savePath = recordings/

[recording]
output_format = mp4
quality = high
fps = 30
```

### db-rooms.json

```json
{
    "room_1": {
        "name": "Комната 1",
        "cameras": [
            {
                "name": "Camera_01",
                "rtsp": "rtsp://192.168.1.100/stream"
            }
        ]
    }
}
```