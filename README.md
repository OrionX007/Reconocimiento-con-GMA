# Gestor Multimedia IA

Aplicación de escritorio para analizar capturas de televisión, comparar producción y respaldo, detectar objetos con YOLO y revisar alertas.

## Novedades

- Entrenamiento guiado en tres pasos, con opciones avanzadas y registro técnico desplegables.
- Carga de YOLO bajo demanda, fondos escalados y paginación de alertas de 100 en 100.
- Cuatro temas adicionales y pruebas de persistencia, paginación y comparación de imágenes.

## Instalación en Windows

Configuración probada con Windows, Python 3.13 de 64 bits y PowerShell. El entorno virtual se crea en cada equipo. GitHub excluye la carpeta `.venv`, los modelos, los datos personales y los resultados.

### 1. Obtener el proyecto

Con Git instalado y acceso al repositorio privado, ejecuta lo siguiente. Si ya tienes la carpeta, abre PowerShell en ella y ve al paso 2.

```powershell
git clone https://github.com/OrionX007/Reconocimiento-con-GMA.git
Set-Location Reconocimiento-con-GMA
```

### 2. Crear el entorno virtual

Comprueba que tienes Python 3.13. Si ya existe un entorno funcional, omite la creación y continúa con el paso 3.

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

La activación es opcional. Si prefieres usar `python` directamente, ejecuta `.\.venv\Scripts\Activate.ps1`. Para salir del entorno activado usa `deactivate`. Si PowerShell bloquea el script, sigue usando las rutas completas de esta guía.

### 3. Elegir una sola variante de PyTorch

**NVIDIA con CUDA 13.2.** Configuración probada con una RTX 5060 Ti y controlador 621.14. Comprueba que `nvidia-smi` reconoce la GPU. La descarga de bibliotecas CUDA ocupa varios GB.

```powershell
nvidia-smi
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu132 torch==2.16.0+cu132 torchvision==0.29.2+cu132
```

**Solo CPU.** Elige esta opción si no tienes una GPU NVIDIA compatible.

```powershell
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0+cpu torchvision==0.29.2+cpu
```

### 4. Instalar las dependencias y verificar el dispositivo

En ambos casos, ejecuta los siguientes comandos.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import torch; from app.ai.runtime import device; print(torch.__version__, device(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

Con NVIDIA debería aparecer `cuda:0` y el nombre de la tarjeta. Si esperabas CUDA y aparece `cpu`, revisa el controlador y la variante instalada en el paso 3. La detección y el entrenamiento seleccionan el dispositivo automáticamente.

### 5. Iniciar GMA

```powershell
.\.venv\Scripts\python.exe main.py
```

En el primer uso de YOLO, selecciona una imagen y pulsa **Detectar objetos** con conexión a internet. Esto descarga el modelo base. Si trabajas sin conexión, coloca previamente el archivo oficial en `models/yolo11n.pt`. El modelo es necesario también para el primer entrenamiento.

## Pruebas

Desde la raíz del proyecto, ejecuta las pruebas automatizadas.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_app_options tests.test_references tests.test_batch_optimizer tests.test_performance_monitor tests.test_fase7_integracion tests.test_fase8_integracion
```

Con el modelo base descargado, puedes comprobar el flujo de entrenamiento con imágenes temporales mediante `.\.venv\Scripts\python.exe -m tests.smoke_training`.

## Referencias visuales

En **Reconocimiento IA → Dibujar referencias**, abre una captura, selecciona una clase y dibuja la zona. Guarda la referencia para compararla en los próximos análisis. El repositorio excluye las capturas, referencias, modelos, resultados, registros y ajustes personales.

## Apariencia

En **Ajustes → Tema** selecciona Oscuro, Claro, Navidad, Océano, Lavanda o Café y guarda los cambios. Puedes conservar tus imágenes de fondo y modificar la opacidad.

## Entrenar YOLO con capturas de televisión

1. En **Reconocimiento IA → Entrenar YOLO**, pulsa **Crear conjunto** y elige una carpeta de destino. Ajusta las clases antes de guardar la primera captura. Se crean copias PNG y etiquetas YOLO en un subdirectorio fechado.
2. Pulsa **Etiquetar entrenamiento**. Con intervalo 30 se muestra una imagen cada 30 archivos ordenados por nombre. Para incidentes breves selecciona 1 o prepara una carpeta con el incidente. El intervalo solo afecta al etiquetado.
3. Selecciona la clase y arrastra sobre cada objeto. Para un aviso de pérdida de señal delimita el aviso. Para una falla global puedes marcar toda la imagen. Guarda ejemplos normales sin cuadros. Saltar omite la imagen. Evita repetir carpetas porque cada guardado crea una copia nueva.
4. Pulsa **Etiquetar validación** y usa otra grabación con ejemplos de las mismas clases. Evita repartir capturas casi idénticas entre ambos grupos. Para continuar otro día abre el archivo data.yaml del conjunto.
5. Pulsa **Entrenar** para usar los valores iniciales. **Opciones avanzadas** permite cambiar el intervalo de muestreo, las épocas, el lote y la resolución. Reduce el lote si falta memoria. Entrena desde el modelo activo. El registro muestra las métricas de validación. **Ver resultados** abre el directorio con results.csv y weights/best.pt.
6. Pulsa **Activar modelo** para usar el resultado en imágenes, carpetas y análisis integrado. Para volver al original selecciona YOLO11n original y actívalo. El entrenamiento sustituye las clases del detector por las del conjunto. El modelo original queda intacto.

También puedes abrir un YAML de detección con names, train y val. Usa images/train e images/val sin subdirectorios, con los TXT homónimos en labels/train y labels/val. Cada fila contiene el índice de clase desde cero, centro X, centro Y, ancho y alto normalizados. Usa un TXT vacío para imágenes normales.

Las reglas de data/config/alert_rules.json incluyen sin_senal, barras_color, pixelacion y publicidad con confianza mínima de 0.50. Si cambias los nombres, actualiza las reglas. Una detección representa una imagen individual. Determinar la duración de una falla, detectar congelamiento o verificar si una pauta salió a tiempo requiere comparar la secuencia temporal.
