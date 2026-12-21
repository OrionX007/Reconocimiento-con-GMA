import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
import tempfile
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QPoint,QTimer
from PySide6.QtTest import QTest
from PySide6.QtGui import QPixmap
from app.ui.main_window import MainWindow
from app.ui.annotation import AnnotationDialog
from app.ui import training
from app.ai import runtime
from app.ai.object_detector import ObjectDetector

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory(dir=runtime.BASE.parent) as temp:
 root=Path(temp).resolve()
 runtime.CONFIG=root/"config.json"
 training.RUNS=root/"runs"
 w=MainWindow()
 w.show()
 for i in range(9):
  w.change_page(i)
  for x,y in [(800,550),(1300,760)]:
   w.resize(x,y)
   app.processEvents()
   assert w.width()==x and w.height()==y
 w.change_page(2)
 t=w.ai_page.training
 t.parentWidget().setCurrentWidget(t)
 for split in ["train","val"]:
  src=root/split
  src.mkdir()
  for i in range(4):
   p=QPixmap(128,96)
   p.fill(Qt.blue if i%2 else Qt.red)
   p.save(str(src/f"{i}.png"))
  d=AnnotationDialog(t,root/"tv",["logo"],src,1,split)
  d.show()
  app.processEvents()
  for i in range(4):
   pos=d.canvas.frame().center()
   QTest.mousePress(d.canvas,Qt.LeftButton,pos=pos-QPoint(50,50))
   QTest.mouseRelease(d.canvas,Qt.LeftButton,pos=pos+QPoint(50,50))
   assert len(d.canvas.boxes)==1
   d.save()
 t.file.setText(str(root/"tv/data.yaml"))
 t.epochs.setValue(1)
 t.size.setValue(96)
 t.batch.setValue(2)
 t.process.finished.connect(app.quit)
 t.run()
 QTimer.singleShot(60000,app.quit)
 app.exec()
 print(t.log.toPlainText()[-900:])
 assert t.models.count()==2
 t.use_model()
 det=ObjectDetector()
 assert det.model.names[0]=="logo"
 print(det.detect(src/"0.png")['count'])
 w.close()
