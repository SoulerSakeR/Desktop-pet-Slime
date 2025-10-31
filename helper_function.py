# helper function used to draw eyes and mouth and body
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen

def make_pen(color, width = 2, cap = Qt.FlatCap, join = Qt.RoundJoin):
    pen = QPen(color)
    pen.setWidth(width)
    pen.setCapStyle(cap)
    pen.setJoinStyle(join)
    return pen