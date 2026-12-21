import cv2


imagen = cv2.imread("data/samples/prueba.jpg")

if imagen is None:
    print("No se pudo cargar la imagen")
else:
    print("Imagen cargada correctamente")
    print("Ancho:", imagen.shape[1])
    print("Alto:", imagen.shape[0])