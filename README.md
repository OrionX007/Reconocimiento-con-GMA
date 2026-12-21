# Gestor Multimedia IA

Ejecuta `.\.venv\Scripts\python.exe main.py` desde la carpeta del proyecto.

## Instalación en Windows

Probado con Python 3.13. Desde PowerShell, en la carpeta del proyecto, ejecuta

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

La primera detección descarga y guarda el modelo base YOLO11n. Para trabajar sin conexión, coloca antes el archivo oficial en `models/yolo11n.pt`. Para entrenar desde cero en esta instalación, ejecuta primero una detección que descargue el modelo base.

En **Reconocimiento IA → Dibujar referencias**, abre una captura, selecciona una clase y dibuja la zona. Guarda la referencia para compararla en los próximos análisis. El repositorio excluye las capturas, referencias, modelos, resultados, registros y ajustes personales.

## Entrenar YOLO con capturas de televisión

1. En **Reconocimiento IA → Entrenar YOLO**, pulsa **Crear conjunto** y elige una carpeta de destino. Ajusta las clases antes de guardar la primera captura. Se crean copias PNG y etiquetas YOLO en un subdirectorio fechado.
2. Elige **Entrenamiento** y pulsa **Etiquetar carpeta**. Con intervalo 30 se muestra una imagen cada 30 archivos ordenados por nombre. Para incidentes breves selecciona 1 o prepara una carpeta con el incidente. El intervalo solo afecta al etiquetado.
3. Selecciona la clase y arrastra sobre cada objeto. Para un aviso de pérdida de señal delimita el aviso. Para una falla global puedes marcar toda la imagen. Guarda ejemplos normales sin cuadros. Saltar omite la imagen. Evita repetir carpetas porque cada guardado crea una copia nueva.
4. Cambia a **Validación** y usa otra grabación con ejemplos de las mismas clases. Evita repartir capturas casi idénticas entre ambos grupos. Para continuar otro día abre el archivo data.yaml del conjunto.
5. Elige épocas, lote y resolución. Reduce el lote si falta memoria. Entrena desde el modelo activo. El registro muestra las métricas de validación. **Ver resultados** abre el directorio con results.csv y weights/best.pt.
6. Pulsa **Activar modelo** para usar el resultado en imágenes, carpetas y análisis integrado. Para volver al original selecciona YOLO11n original y actívalo. El entrenamiento sustituye las clases del detector por las del conjunto. El modelo original queda intacto.

También puedes abrir un YAML de detección con names, train y val. Usa images/train e images/val sin subdirectorios, con los TXT homónimos en labels/train y labels/val. Cada fila contiene el índice de clase desde cero, centro X, centro Y, ancho y alto normalizados. Usa un TXT vacío para imágenes normales.

Las reglas de data/config/alert_rules.json incluyen sin_senal, barras_color, pixelacion y publicidad con confianza mínima de 0.50. Si cambias los nombres, actualiza las reglas. Una detección representa una imagen individual. Determinar la duración de una falla, detectar congelamiento o verificar si una pauta salió a tiempo requiere comparar la secuencia temporal.

La aplicación usa CUDA cuando PyTorch la detecta y CPU en caso contrario. Para comprobar el flujo con datos sintéticos temporales ejecuta `.\.venv\Scripts\python.exe -m tests.smoke_training`.

