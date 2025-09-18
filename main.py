import sys
import time
from pathlib import Path

from PySide6.QtCore import QStringListModel
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6 import QtCore

from src.core.app_core import AppCore
from src.core.app_core import Connector
from src.core.app_core import VideoModel
from src.core.app_core import SettingsModel

class Recorder():
    def __init__(self):
        app = QGuiApplication(sys.argv)
        engine = QQmlApplicationEngine()
        # Подгрузка ядра приложения
        connector = Connector()
        # Создаем фиктивную очередь для совместимости
        from queue import Queue
        q = Queue()
        appCore = AppCore(connector, engine, q)
        videoModel = VideoModel(connector)
        # Подгрузка данных камер с API
        data = appCore.getCameras()
        #    models = CamerModel(data)

        # Запуск приложения

        qml_file = Path(__file__).resolve().parent / "src" / "ui" / "main.qml"

        # Подсчет свободного места на диске
        # freeSpace = appCore.getFreeSpace()
        # engine.rootContext().setContextProperty("freeSpace", freeSpace)

        # Подключение ядра к QML
        engine.rootContext().setContextProperty("appCore", appCore)

        #
        rooms = list(data.keys())
        rooms_model = QStringListModel()
        rooms_model.setStringList(rooms)
        engine.rootContext().setContextProperty("listModel", rooms_model)

        engine.rootContext().setContextProperty("videoModel", videoModel)

        engine.load(str(qml_file))
        if not engine.rootObjects():
            sys.exit(-1)
        sys.exit(app.exec_())



def start(q):
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    # Подгрузка ядра приложения
    connector = Connector()
    appCore = AppCore(connector, engine, q)

    videoModel = VideoModel(connector)
    # Подгрузка данных камер с API
    data = appCore.getCameras()

    data_rtsp = [
            {'name': 'Alice', 'gender': 'female', 'age': 25},
            {'name': 'Bob', 'gender': 'male', 'age': 30},
            {'name': 'Charlie', 'gender': 'male', 'age': 35},
        ]
    model_setting = SettingsModel(data_rtsp)
    engine.rootContext().setContextProperty('settingModel', model_setting)

    # Запуск приложения

    qml_file = Path(__file__).resolve().parent / "src" / "ui" / "main.qml"

    # Подсчет свободного места на диске
    # freeSpace = appCore.getFreeSpace()
    # engine.rootContext().setContextProperty("freeSpace", freeSpace)

    # Подключение ядра к QML
    engine.rootContext().setContextProperty("appCore", appCore)

    #
    rooms = list(data.keys())
    rooms_model = QStringListModel()
    rooms_model.setStringList(rooms)
    engine.rootContext().setContextProperty("listModel", rooms_model)

    engine.rootContext().setContextProperty("videoModel", videoModel)

    engine.load(str(qml_file))

    if not engine.rootObjects():
        sys.exit(-1)
    sys.exit(app.exec_())


if __name__ == "__main__":
    recorder = Recorder()