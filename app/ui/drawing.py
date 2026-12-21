import math
from PySide6.QtCore import Qt, QRect, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QWidget, QComboBox, QHBoxLayout, QPushButton, QLabel


class Canvas(QWidget):
    def __init__(self, classes):
        super().__init__()
        self.classes = classes
        self.setMinimumSize(480, 270)
        self.setMouseTracking(True)
        self.image = QPixmap()
        self.shapes = []
        self.pending = []
        self.tool = QComboBox()
        self.tool.addItems(["Rectángulo", "Elipse", "Círculo", "Polígono", "Mano alzada", "Seleccionar"])
        self.tool.currentIndexChanged.connect(self.reset)
        self.reset()

    def toolbar(self):
        row = QHBoxLayout()
        row.addWidget(self.tool)
        for title, callback in [("Cerrar trazado", self.finish), ("Deshacer", self.undo),
                                ("Eliminar selección", self.remove)]:
            btn = QPushButton(title)
            btn.clicked.connect(callback)
            row.addWidget(btn)
        return row

    def reset(self):
        self.pending.clear()
        self.selected = -1
        self.drag = None
        self.update()

    def clear(self):
        self.shapes.clear()
        self.reset()

    @property
    def boxes(self):
        boxes = []
        for cls, points in self.shapes:
            xs, ys = zip(*points)
            boxes.append((cls, (min(xs)+max(xs))/2, (min(ys)+max(ys))/2,
                            max(xs)-min(xs), max(ys)-min(ys)))
        return boxes

    def frame(self):
        rect = QRect(self.rect())
        if not self.image.isNull():
            rect.setSize(self.image.size().scaled(self.size(), Qt.KeepAspectRatio))
            rect.moveCenter(self.rect().center())
        return rect

    def coords(self, event):
        f = self.frame()
        p = event.position()
        return (min(1, max(0, (p.x()-f.x())/max(1, f.width()-1))),
                min(1, max(0, (p.y()-f.y())/max(1, f.height()-1))))

    def polygon(self, points):
        f = self.frame()
        return QPolygonF([QPointF(f.x()+x*(f.width()-1), f.y()+y*(f.height()-1))
                          for x, y in points])

    def mousePressEvent(self, event):
        if self.image.isNull() or not self.frame().contains(event.position().toPoint()):
            return
        if event.button() == Qt.RightButton and self.tool.currentIndex() == 3:
            self.finish()
            return
        mode = self.tool.currentIndex()
        p = self.coords(event)
        if mode == 5:
            self.selected = -1
            for i in reversed(range(len(self.shapes))):
                polygon = self.polygon(self.shapes[i][1])
                if polygon.containsPoint(event.position(), Qt.OddEvenFill):
                    self.selected = i
                    self.drag = p
                    break
        elif mode == 3:
            if len(self.pending) >= 3 and (self.polygon(self.pending).first()-event.position()).manhattanLength() < 12:
                self.finish()
            else:
                self.pending.append(p)
        else:
            self.drag = p
            self.pending = [p]
        self.update()

    def trace(self, point):
        x, y = self.drag
        u, v = point
        mode = self.tool.currentIndex()
        if mode == 5:
            pts = self.shapes[self.selected][1]
            xs, ys = zip(*pts)
            dx = max(-min(xs), min(1-max(xs), u-x))
            dy = max(-min(ys), min(1-max(ys), v-y))
            pts[:] = [(a+dx, b+dy) for a, b in pts]
            self.drag = point
        elif mode == 4:
            self.pending.append(point)
        elif mode == 0:
            self.pending = [(x,y), (u,y), (u,v), (x,v)]
        else:
            if mode == 2:
                ratio = self.image.width()/self.image.height()
                radius = min(abs(u-x), abs(v-y)/ratio)
                u, v = x+math.copysign(radius,u-x), y+math.copysign(radius*ratio,v-y)
            self.pending = [((x+u+(u-x)*math.cos(i*math.pi/32))/2,
                             (y+v+(v-y)*math.sin(i*math.pi/32))/2) for i in range(64)]
        self.update()

    def mouseMoveEvent(self, event):
        if self.drag is not None:
            self.trace(self.coords(event))

    def mouseReleaseEvent(self, event):
        if self.drag is not None:
            self.trace(self.coords(event))
            self.drag = None
            if self.tool.currentIndex() != 5:
                self.finish()

    def finish(self):
        if len(self.pending) >= 3:
            poly = self.polygon(self.pending)
            area = abs(sum(a.x()*b.y()-b.x()*a.y()
                           for a,b in zip(poly, list(poly)[1:]+[poly[0]])))/2
            if area >= 6:
                self.shapes.append((self.classes.currentIndex(), self.pending.copy()))
        self.reset()

    def undo(self):
        if self.pending:
            self.pending.pop()
        elif self.shapes:
            self.shapes.pop()
            self.selected = -1
        self.update()

    def remove(self):
        if self.selected >= 0:
            self.shapes.pop(self.selected)
            self.reset()

    def paintEvent(self, event):
        p = QPainter(self)
        if self.image.isNull():
            p.setPen(self.palette().text().color())
            p.drawText(self.rect(), Qt.AlignCenter, "Abre una imagen para empezar a dibujar")
            p.end()
            return
        p.setRenderHint(QPainter.Antialiasing)
        p.drawPixmap(self.frame(), self.image)
        for i, (cls, points) in enumerate(self.shapes):
            color = QColor.fromHsv((176+cls*101)%360, 210, 245)
            poly = self.polygon(points)
            p.setPen(QPen(Qt.yellow if i == self.selected else color, 3))
            color.setAlpha(64)
            p.setBrush(color)
            p.drawPolygon(poly)
            name = self.classes.itemText(cls)
            bounds = poly.boundingRect()
            tag = QRect(int(bounds.x()), max(0,int(bounds.y())-22), p.fontMetrics().horizontalAdvance(name)+12, 22)
            p.fillRect(tag, QColor("#14202D"))
            p.setPen(Qt.white)
            p.drawText(tag, Qt.AlignCenter, name)
        if self.pending:
            p.setPen(QPen(Qt.cyan, 3))
            p.setBrush(Qt.white)
            poly = self.polygon(self.pending)
            p.drawPolyline(poly)
            if self.tool.currentIndex() == 3:
                for point in poly:
                    p.drawEllipse(point, 4, 4)
        p.end()

