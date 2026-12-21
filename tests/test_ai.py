from ultralytics import YOLO


model = YOLO("yolo26n.pt")

results = model("data/samples/prueba.jpg")

for result in results:
    print(result)