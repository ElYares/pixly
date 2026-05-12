import numpy as np
import cv2
from skimage.filters import gaussian
from pixly.processors.base_processor import BaseProcessor

class PectoralDetectorProcessor(BaseProcessor):
    def process(self, image: np.ndarray) -> np.ndarray:
        annotated = cv2.cvtColor(image.copy(), cv2.COLOR_GRAY2BGR)
        h, w = image.shape

        # ROI más grande
        roi_y1, roi_y2 = 0, int(h * 0.8)
        roi_x1, roi_x2 = 0, int(w * 0.6)
        roi = image[roi_y1:roi_y2, roi_x1:roi_x2]

        # Normalización y suavizado
        roi_norm = roi / 255.0
        blurred = gaussian(roi_norm, sigma=1.5)
        roi_blurred = (blurred * 255).astype(np.uint8)

        # Binarización adaptativa para mejor contraste
        binary = cv2.adaptiveThreshold(
            roi_blurred, 255, cv2.ADAPTIVE_THRESH_MEAN_C, 
            cv2.THRESH_BINARY_INV, 31, 5
        )

        # Morfología
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        morph = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
        edges = cv2.Canny(morph, 30, 100)

        # Encontrar contornos
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        best_contour = None
        max_area = 0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 1000:  # descartar contornos pequeños
                continue

            # Ajustar línea para ver si forma un triángulo inclinado
            approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
            if len(approx) >= 3 and area > max_area:
                best_contour = cnt
                max_area = area

        if best_contour is not None:
            # Ajustar contorno a ROI original
            best_contour = np.array([
                [[pt[0][0] + roi_x1, pt[0][1] + roi_y1]] for pt in best_contour
            ])
            cv2.drawContours(annotated, [best_contour], -1, (255, 0, 0), 2)
        else:
            print("[pixly] No se detectó músculo pectoral")

        # Mostrar pasos
        cv2.imshow("Paso 1 - ROI", roi)
        cv2.imshow("Paso 2 - Binarizada", binary)
        cv2.imshow("Paso 3 - Canny", edges)

        # Etiqueta
        cv2.putText(annotated, "Musculo pectoral", (10, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        return annotated

