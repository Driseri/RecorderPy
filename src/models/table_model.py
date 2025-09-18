from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from typing import Any, List, Dict


class TableModel(QAbstractTableModel):
    """
    Базовая модель таблицы для отображения данных в табличном виде
    """
    
    def __init__(self, data: List[Dict[str, Any]] = None, headers: List[str] = None, parent=None):
        super().__init__(parent)
        self._data = data or []
        self._headers = headers or []
    
    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._data)
    
    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self._headers) if self._headers else 0
    
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid():
            return None
        
        if role == Qt.DisplayRole:
            row = index.row()
            col = index.column()
            if 0 <= row < len(self._data) and 0 <= col < len(self._headers):
                key = self._headers[col]
                return self._data[row].get(key, "")
        
        return None
    
    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            if 0 <= section < len(self._headers):
                return self._headers[section]
        return None
    
    def setData(self, data: List[Dict[str, Any]], headers: List[str] = None):
        """Обновить данные модели"""
        self.beginResetModel()
        self._data = data
        if headers:
            self._headers = headers
        self.endResetModel()