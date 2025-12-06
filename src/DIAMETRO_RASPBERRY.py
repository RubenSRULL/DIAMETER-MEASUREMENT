# Author: Ruben Sahuquillo Redondo
# Date: 24 / 05 / 2025
#
# Description: This sketch captures an image from a web server created by ESP32 camera and calculates the filament's diameterin front of the camera
#
# Considerations:
#   - Filament must cross the image horizontaly
#   - Minimaze filament angle
#   - Sucure uniform light
#
# Licence: CCBY (Creative Commons Atribution)


# ------------------------------------------- #
# ---------------- LIBRARIES ---------------- #
# ------------------------------------------- #
import cv2
import numpy as np
import requests
import time
import csv
from RPLCD.i2c import CharLCD


# ------------------------------------------- #
# ------------- GLOBAL VARIABLE ------------- #
# ------------------------------------------- #
LOG_FILENAME = "diameters_log_RP.csv"
ESP32_IP   = '192.168.66.12'
BASE_URL   = f'http://{ESP32_IP}'


# --------------------------------------------------- #
# ------------------- RESOLUTIONS ------------------- #
# --------------------------------------------------- #
RESOLUTIONS = {
    "96X96": 0, "QQVGA": 1, "QCIF": 2, "HQVGA": 3,
    "QVGA": 4, "CIF": 5, "VGA": 6, "SVGA": 7,
    "XGA": 8, "SXGA": 9, "UXGA": 10, "FHD": 11,
    "PHD": 12, "HD": 13, "VGA2": 14, "QVGA2": 15
}


# ------------------------------------------------------ #
# ------------------- CAMERA CONTROL ------------------- #
# ------------------------------------------------------ #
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
            return None
    except requests.exceptions.Timeout:
        return None
    except Exception as e:
        return None


# -------------------------------------------------------- #
# ------------------- IMAGE PROCESSING ------------------- #
# -------------------------------------------------------- #
def subpixel_peak(gradient, edge_index) -> float:
    if edge_index <= 0 or edge_index >= len(gradient) - 1:
        return float(edge_index)
    y0, y1, y2 = gradient[edge_index - 1], gradient[edge_index], gradient[edge_index + 1]
    offset = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    return edge_index + offset

def diameter_in_pixels(frame) -> float:
    height, width = frame.shape[:2]
    roi_top    = int(height * 0.22)
    roi_bottom = int(height * 0.45)

    roi = frame[roi_top:roi_bottom, :].copy()

    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    center_x = gray.shape[1] // 2
    column   = gray[:, center_x]
    gradient = np.gradient(column)

    top_idx = np.argmax(gradient)
    bot_idx = np.argmin(gradient)
    top_sub = subpixel_peak(gradient, top_idx)
    bot_sub = subpixel_peak(gradient, bot_idx)

    return float(bot_sub - top_sub)


def convert_to_mm(diameter_pixels: float, cal_factor: float) -> float:
    return diameter_pixels * 1.75 / cal_factor


# --------------------------------------------------- #
# ------------------- CALIBRATION ------------------- #
# --------------------------------------------------- #
def calibrate(url, samples_per_round: int, rounds: int = 5) -> float:
    for rnd in range(rounds):
        dp_total, valid = 0, 0
        for _ in range(samples_per_round):
            frame = take_photo(url)
            if frame is not None:
                dp = diameter_in_pixels(frame)
                if dp:
                    dp_total += dp
                    valid  += 1

        if valid:
            cal_factor = dp_total / valid

    return cal_factor


# ------------------------------------------------------ #
# ---------------------- INIT LCD ---------------------- #
# ------------------------------------------------------ #
def init_lcd():
    lcd = CharLCD('PCF8574', 0x27)
    time.sleep(1)
    lcd.clear()
    lcd.write_string("LCD READY")
    time.sleep(1)
    return lcd

def lcd_message(lcd, lines, delay=2):
    lcd.clear()
    for i, line in enumerate(lines):
        lcd.cursor_pos = (i, 0)
        lcd.write_string(line)
    time.sleep(delay)


# -------------------------------------------------- #
# ---------------------- MAIN ---------------------- #
# -------------------------------------------------- #
def main():
    #GPIO.setmode(GPIO.BCM)
    #GPIO.setup(14, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    set_resolution(BASE_URL, resolution_name="XGA")
    lcd = init_lcd()
    #lcd_message(lcd, ["MATERIAL SELECTION"], delay = 5)

  
        #set_camera_param(BASE_URL, "contrast", 1)
        #set_camera_param(BASE_URL, "saturation", 0)
        #set_camera_param(BASE_URL, "brightness", 0)
        #set_camera_param(BASE_URL, "ae_level", 0)
   
    set_camera_param(BASE_URL, "contrast", 1) 
    set_camera_param(BASE_URL, "saturation", 0)  
    set_camera_param(BASE_URL, "brightness", 2)  
    set_camera_param(BASE_URL, "ae_level", 2)


    lcd_message(lcd, ["CALIBRATING..."])
    time.sleep(5)
    cal_factor = calibrate(BASE_URL, samples_per_round=5)
    lcd_message(lcd, [f"CAL FACTOR:{cal_factor:.2f}"])   


    with open(LOG_FILENAME, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Sample", "Time (s)", "Diameter (mm)"])


    start_time = time.time()
    n = 0


    while True:
        try:
            frame = take_photo(BASE_URL)

            if frame is not None:
                dp = diameter_in_pixels(frame)
                dm = convert_to_mm(dp, cal_factor)
                elapsed = time.time() - start_time

                lcd_message(lcd, [f"Dia:{dm:.2f}mm", f"Time:{elapsed:.1f}s"], delay=0.3)

                with open(LOG_FILENAME, 'a', newline='') as f:
                    csv.writer(f).writerow([n, round(elapsed,2), round(dm,2)])
                    n += 1

            time.sleep(0.3)

        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()