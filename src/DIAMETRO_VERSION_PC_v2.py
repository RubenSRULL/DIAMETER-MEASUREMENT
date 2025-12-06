# ------------------- LIBRARIES ------------------- #
import cv2
import numpy as np
import requests
import csv


LOG_FILENAME = "diameters_log_PC.csv"


# ------------------- CONFIG ------------------- #
RESOLUTIONS = {
    "96X96": 0, "QQVGA": 1, "QCIF": 2, "HQVGA": 3,
    "QVGA": 4, "CIF": 5, "VGA": 6, "SVGA": 7,
    "XGA": 8, "SXGA": 9, "UXGA": 10, "FHD": 11,
    "PHD": 12, "HD": 13, "VGA2": 14, "QVGA2": 15
}


ESP32_IP   = '10.47.11.12'
BASE_URL   = f'http://{ESP32_IP}'

# ------------------- CAMERA CONTROL ------------------- #
def set_resolution(url, resolution_name="SVGA"):
    res_code = RESOLUTIONS.get(resolution_name.upper(), 5)
    requests.get(f"{url}/control?var=framesize&val={res_code}")

def set_camera_param(url, param: str, value: int):
    requests.get(f"{url}/control?var={param}&val={value}")

def take_photo(url):
    try:
        response = requests.get(f"{url}/capture", stream=True, timeout=3)
        if response.status_code == 200:
            img_array = np.asarray(bytearray(response.content), dtype=np.uint8)
            return cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        else:
            print("Error al capturar la imagen.")
            return None
    except requests.exceptions.Timeout:
        print("Timeout en la captura.")
        return None
    except Exception as e:
        print(f"Excepción al capturar: {e}")
        return None

# ------------------- IMAGE PROCESSING ------------------- #
def subpixel_peak(gradient, edge_index) -> float:
    if edge_index <= 0 or edge_index >= len(gradient) - 1:
        return float(edge_index)
    y0, y1, y2 = gradient[edge_index - 1], gradient[edge_index], gradient[edge_index + 1]
    offset = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    return edge_index + offset

def diameter_in_pixels(frame) -> float:
    height, width = frame.shape[:2]
    roi_top    = int(height * 0.25)
    roi_bottom = int(height * 0.5)

    roi = frame[roi_top:roi_bottom, :].copy()

    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    cv2.namedWindow("gray", cv2.WINDOW_NORMAL)
    cv2.imshow("gray", gray)

    center_x = gray.shape[1] // 2
    column   = gray[:, center_x]
    gradient = np.gradient(column)

    top_idx = np.argmax(gradient)
    bot_idx = np.argmin(gradient)
    top_sub = subpixel_peak(gradient, top_idx)
    bot_sub = subpixel_peak(gradient, bot_idx)

    # 3) Dibujamos el ROI y la línea en el frame original
    cv2.rectangle(frame, (0, roi_top), (width - 1, roi_bottom), (0, 255, 0), 1)
    y1 = int(top_sub + roi_top)
    y2 = int(bot_sub + roi_top)
    cv2.line(frame, (center_x, y1), (center_x, y2), (255, 0, 0), 1)

    return float(bot_sub - top_sub)


def convert_to_mm(diameter_pixels: float, cal_factor: float) -> float:
    return diameter_pixels * 1.75 / cal_factor

# ------------------- CALIBRATION ------------------- #
def calibrate(url, samples_per_round: int, rounds: int = 5) -> float:
    cv2.namedWindow("Calibración", cv2.WINDOW_NORMAL)
    for rnd in range(rounds):
        dp_total, valid = 0, 0
        for _ in range(samples_per_round):
            frame = take_photo(url)
            if frame is not None:
                dp = diameter_in_pixels(frame)
                if dp:
                    dp_total += dp
                    valid  += 1
                    cv2.imshow("Calibración", frame)
                    cv2.waitKey(300)
        if valid:
            cal_factor = dp_total / valid
            print(f"Ronda {rnd+1} completada. Factor: {cal_factor:.2f}")
        else:
            print(f"Ronda {rnd+1}: Sin mediciones válidas.")
    cv2.destroyWindow("Calibración")
    return cal_factor

# ------------------- MAIN ------------------- #
def main():
    set_resolution(BASE_URL, resolution_name="XGA")
    set_camera_param(BASE_URL, "contrast", 0) 
    set_camera_param(BASE_URL, "saturation", 0)  
    set_camera_param(BASE_URL, "brightness", 0)  
    set_camera_param(BASE_URL, "ae_level", 0)
    
    #set_resolution(BASE_URL, resolution_name="XGA")
    #set_camera_param(BASE_URL, "contrast", 2)     
    #set_camera_param(BASE_URL, "saturation", 0)  
    #set_camera_param(BASE_URL, "brightness", 0)
    #set_camera_param(BASE_URL, "ae_level", 0)   

    cal_factor = calibrate(BASE_URL, samples_per_round=5)
    print(f"Factor de calibración final: {cal_factor:.2f}")

    with open(LOG_FILENAME, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Time (s)", "Diameter (mm)"])

    n = 0

    cv2.namedWindow("Imagen Capturada", cv2.WINDOW_NORMAL)
    while True:
        try:
            frame = take_photo(BASE_URL)
            if frame is not None:
                dp = diameter_in_pixels(frame)
                dm = convert_to_mm(dp, cal_factor)
                print(f"Diámetro en px: {dp:.2f}")
                print(f"Diámetro en mm: {dm:.2f}")
                cv2.imshow("Imagen Capturada", frame)

                with open(LOG_FILENAME, 'a', newline='') as f:
                    csv.writer(f).writerow([round(n,2), round(dm,2)])
                    n += 1
            
            if cv2.waitKey(10) & 0xFF == 27:
                break
        
        except Exception as e:
            print(f"Error en bucle principal: {e}")

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
