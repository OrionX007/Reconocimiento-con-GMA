"""Proceso independiente de ajuste de YOLO para capturas de TV."""
from pathlib import Path
import sys
from ultralytics.utils import YAML
from app.ai.runtime import device
from app.image.image_loader import ImageLoader


def validate(file):
    file = Path(file).resolve()
    data = YAML.load(file)
    names = data["names"]
    if isinstance(names, dict):
        names = [names[i] for i in range(len(names))]
    if not isinstance(names, list) or not names or not all(
        isinstance(n, str) and n.strip() for n in names
    ) or len(set(names)) != len(names):
        raise ValueError("Revisa los nombres de las clases.")
    root = (file.parent / data.get("path", ".")).resolve()
    result = {"names": names, "path": root.as_posix()}
    for split in ("train", "val"):
        folder = (root / data[split]).resolve()
        if folder.parent.name != "images":
            raise ValueError("Usa carpetas images/train e images/val.")
        labels = folder.parent.parent / "labels" / folder.name
        images = ImageLoader().list_images(folder)
        boxes = 0
        for image in images:
            label = labels / (image.stem + ".txt")
            if not label.is_file():
                raise ValueError(f"Falta {label}. Para una captura normal usa un TXT vacío.")
            for line in label.read_text("utf-8-sig").splitlines():
                if not line.strip():
                    continue
                try:
                    cls, *coords = line.split()
                    x, y, w, h = map(float, coords)
                    if not (0 <= int(cls) < len(names) and 0 < w <= 1 and 0 < h <= 1
                            and w/2 - 1e-6 <= x <= 1 - w/2 + 1e-6
                            and h/2 - 1e-6 <= y <= 1 - h/2 + 1e-6):
                        raise ValueError()
                except ValueError:
                    raise ValueError(f"Etiqueta inválida en {label}: {line}") from None
                boxes += 1
        print(f"{split}: {len(images)} imágenes, {boxes} objetos")
        if not boxes:
            raise ValueError(f"Marca al menos un objeto en {split}.")
        result[split] = folder.as_posix()
    if result["train"] == result["val"]:
        raise ValueError("Usa imágenes distintas para entrenamiento y validación.")
    return result


def train(file, model, output, epochs, batch, size):
    from ultralytics import YOLO

    data = validate(file)
    output = Path(output).resolve()
    output.mkdir(parents=True)
    config = output / "datos.yaml"
    YAML.save(config, data)
    net = YOLO(model)
    net.train(data=str(config), epochs=int(epochs), batch=int(batch), imgsz=int(size),
              device=device(), workers=0, project=str(output.parent), name=output.name,
              exist_ok=True, amp=False, plots=False, mosaic=0, fliplr=0,
              hsv_h=0, hsv_s=0, hsv_v=0, translate=0, scale=0)
    if not (output / "weights/best.pt").is_file():
        raise RuntimeError("No se generó best.pt.")


    (output / 'completado').touch()


if __name__ == "__main__":
    train(*sys.argv[1:])

