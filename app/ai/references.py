"""Referencias visuales locales. Las coordenadas son relativas al fotograma."""
import json
from uuid import uuid4

import cv2
import numpy as np

from app.ai.runtime import ROOT

FOLDER = ROOT / "data" / "referencias"


def save_reference(image, shapes, anywhere, threshold):
    if not shapes:
        raise ValueError("Dibuja y cierra al menos una figura.")
    FOLDER.mkdir(parents=True, exist_ok=True)
    key = uuid4().hex
    path = FOLDER / (key + ".png")
    if not image.save(str(path), "PNG"):
        raise OSError("No se pudo guardar la captura.")
    data = dict(shapes=shapes, anywhere=anywhere, threshold=threshold, enabled=True)
    write(path.with_suffix(".json"), data)


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False), "utf8")
    temp.replace(path)


def records():
    for path in sorted(FOLDER.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        yield path, json.loads(path.read_text("utf8"))


def load_patterns():
    patterns = []
    for path, data in records():
        if not data["enabled"]:
            continue
        frame = cv2.imdecode(np.fromfile(path.with_suffix(".png"), np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            continue
        h, w = frame.shape[:2]
        for name, points in data["shapes"]:
            poly = np.rint(np.array(points) * [w-1, h-1]).astype(np.int32)
            x, y, width, height = cv2.boundingRect(poly)
            mask = np.zeros((height, width), np.uint8)
            contour = (poly - [x, y]).astype(np.int32)
            cv2.fillPoly(mask, [contour], 255)
            crop = frame[y:y+height, x:x+width].copy()
            patterns.append((name, crop, mask, contour, x, y, w, h, data["anywhere"], data["threshold"]))
    return patterns


def match(image, annotated, patterns, confidence):
    h, w = image.shape[:2]
    for name, crop, mask, contour, x, y, sw, sh, anywhere, minimum in patterns:
        tw, th = crop.shape[1], crop.shape[0]
        if (w, h) != (sw, sh):
            scale = np.array([w/sw, h/sh])
            x, y = round(x*w/sw), round(y*h/sh)
            tw, th = min(w-x, round(tw*w/sw)), min(h-y, round(th*h/sh))
            if min(tw, th) < 2:
                continue
            crop = cv2.resize(crop, (tw, th))
            mask = cv2.resize(mask, (tw, th), interpolation=cv2.INTER_NEAREST)
            contour = np.rint(contour * scale).astype(np.int32)
        area = cv2.countNonZero(mask)
        if not area:
            continue
        if anywhere:
            costs = cv2.matchTemplate(image, crop, cv2.TM_SQDIFF, mask=mask)
            cost, _, (x, y), _ = cv2.minMaxLoc(costs)
            error = max(0, cost) ** 0.5
        else:
            error = cv2.norm(image[y:y+th, x:x+tw], crop, cv2.NORM_L2, mask)
        score = 1 - error / (255 * (3 * area)**0.5)
        if score < max(minimum, confidence):
            continue
        outline = contour + np.array([x, y], np.int32)
        cv2.polylines(annotated, [outline], True, (240, 210, 30), 2)
        cv2.putText(annotated, f"{name} {score:.2f}", (x, max(18, y-5)),
                    cv2.FONT_HERSHEY_SIMPLEX, .55, (240, 210, 30), 2)
        yield dict(class_id=-1, class_name=name, confidence=score,
                   bbox=[x, y, x+tw, y+th], source="referencia")
