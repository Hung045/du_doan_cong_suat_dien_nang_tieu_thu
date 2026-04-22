import time
import serial
import modbus_tk.defines as cst
from modbus_tk import modbus_rtu
from datetime import datetime
from zoneinfo import ZoneInfo
import csv
import os
import threading

from luma.core.interface.serial import i2c
from luma.oled.device import sh1106
from PIL import Image, ImageDraw, ImageFont

import pandas as pd
import smtplib
from email.mime.text import MIMEText

import RPi.GPIO as GPIO
import BlynkLib

# Thong tin email
SEND_EMAIL = True
EMAIL_FROM = "ndhungg204@gmail.com"
EMAIL_PASS = "aoik tbtn xrtt onvd"
EMAIL_TO = "hungngyuendinh65@gmail.com"

# File luu trang thai canh bao de chong lap
ALERT_STATE_FILE = "alert_state.csv"
# File luu lich su gui canh bao
ALERT_LOG_FILE = "alert_log.csv"

# Blynk
BLYNK_AUTH = "9RPtyCx6kP0o7-bbcQfucWJDHgnHeNzL"
BLYNK_VPIN_DRYER = 0  # Virtual pin may say
BLYNK_VPIN_LED = 1    # Virtual pin LED
BLYNK_VPIN_ALERT_LED = 3  # Virtual pin LED ao canh bao

# Relay va nut nhan (BCM)
RELAY_PIN_DRYER = 20      # pin 38
BUTTON_PIN_DRYER = 21     # pin 40
RELAY_PIN_LED = 7         # pin 26
BUTTON_PIN_LED = 16       # pin 36

# Gui email canh bao (chay tren thread rieng)
def send_email_alert(thoi_gian, cong_suat, nguong, alert_type):
    tieu_de = "Phat hien cong suat bat thuong"
    if alert_type == "cao hon":
        noi_dung = (
            f"Cong suat cao hon du bao:\n"
            f"Thoi gian: {thoi_gian}\n"
            f"Cong suat thuc te: {cong_suat} W\n"
            f"Nguong du doan AI (cao): {nguong} W"
        )
    else:
        noi_dung = (
            f"Cong suat thap hon nguong du bao:\n"
            f"Thoi gian: {thoi_gian}\n"
            f"Cong suat thuc te: {cong_suat} W\n"
            f"Nguong du doan AI (thap): {nguong} W"
        )

    msg = MIMEText(noi_dung)
    msg['Subject'] = tieu_de
    msg['From'] = EMAIL_FROM
    msg['To'] = EMAIL_TO

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(EMAIL_FROM, EMAIL_PASS)
            server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())
        if alert_type == "cao hon":
            print("Da canh bao cao hon nguong tren")
        else:
            print("Da canh bao thap hon nguong duoi")
        save_alert_log(thoi_gian, cong_suat, nguong, alert_type)
        return True
    except Exception as e:
        print("Loi gui canh bao:", e)
        return False

# Ham gui email khong block vong lap chinh (chay thread rieng)
def send_email_alert_async(thoi_gian, cong_suat, nguong, alert_type):
    thread = threading.Thread(target=send_email_alert, args=(thoi_gian, cong_suat, nguong, alert_type))
    thread.daemon = True
    thread.start()

def save_alert_log(time, power, limit, status):
    try:
        with open(ALERT_LOG_FILE, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([time, power, limit, status])
    except Exception as e:
        print("Loi ghi log canh bao:", e)

serial_interface = i2c(port=1, address=0x3C)
oled_device = sh1106(serial_interface, width=128, height=64)

def oled(date, hour, von, ampe, power, canh_bao=None):
    image = Image.new("1", (oled_device.width, oled_device.height))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.rectangle([ (0, 0), (oled_device.width, oled_device.height) ], outline=0, fill=0)
    draw.text((0, 0), f"{hour}    {date}", font=font, fill=255)
    draw.text((0, 13), f"Von :  {von} V", font=font, fill=255)
    draw.text((0, 26), f"Ampe :  {ampe:.1f} A", font=font, fill=255)
    draw.text((0, 39), f"Power :  {power} W", font=font, fill=255)
    if canh_bao is not None:
        draw.text((0, 52), f"PHAT HIEN BAT THUONG", font=font, fill=255)
    oled_device.display(image)

serial_port = serial.Serial(
    port='/dev/ttyUSB0',
    baudrate=9600,
    bytesize=8,
    parity='N',
    stopbits=1,
    xonxoff=0
)

def read_modbus(master):
    er = 10
    for thu_lai in range(er):
        try:
            data = master.execute(1, cst.READ_INPUT_REGISTERS, 0, 10)
            if data and len(data) >= 5:
                v = data[0] / 10
                i = (data[1] + (data[2] << 16)) / 1000
                w = (data[3] + (data[4] << 16)) / 10
                return v, i, w
        except Exception as e:
            print(f"Loi data {thu_lai+1}/{er}: {e}")
            time.sleep(1)
    return 0, 0, 0

def get_ai_limits(current_datetime):
    try:
        dt_hour = pd.to_datetime(current_datetime).replace(minute=0, second=0)
        nguong = pd.read_csv("nguong_du_bao.csv")
        nguong["ds"] = pd.to_datetime(nguong["ds"])
        mask = nguong["ds"] == dt_hour
        if mask.any():
            row = nguong[mask].iloc[0]
            return int(row["yhat_upper"]), int(row["yhat_lower"])
    except Exception as e:
        print("Khong lay duoc nguong du bao:", e)
    return None, None

def get_last_alert_state():
    if os.path.exists(ALERT_STATE_FILE):
        df_state = pd.read_csv(ALERT_STATE_FILE)
        if not df_state.empty:
            return df_state.iloc[-1].to_dict()
    return {"time": None, "status": "normal"}

def save_alert_state(time, status, power, limit):
    df_state = pd.DataFrame([{
        "time": time,
        "status": status,
        "power": power,
        "limit": limit 
        }])
    df_state.to_csv(ALERT_STATE_FILE, index=False, mode='w')

# Thread dieu khien relay cho may say va LED
blynk = BlynkLib.Blynk(BLYNK_AUTH)
def relay_control_thread():
    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(RELAY_PIN_DRYER, GPIO.OUT)
    GPIO.setup(BUTTON_PIN_DRYER, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(RELAY_PIN_LED, GPIO.OUT)
    GPIO.setup(BUTTON_PIN_LED, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    global relay_state_dryer, relay_state_led
    relay_state_dryer = False
    relay_state_led = False

    # Xu ly nut ao may say
    def blynk_dryer_handler(value):
        global relay_state_dryer
        relay_state_dryer = bool(int(value[0]))
        GPIO.output(RELAY_PIN_DRYER, GPIO.HIGH if relay_state_dryer else GPIO.LOW)
        print(f"[Blynk] may say {'ON' if relay_state_dryer else 'OFF'} (V{BLYNK_VPIN_DRYER})")

    # Xu ly nut ao LED
    def blynk_led_handler(value):
        global relay_state_led
        relay_state_led = bool(int(value[0]))
        GPIO.output(RELAY_PIN_LED, GPIO.HIGH if relay_state_led else GPIO.LOW)
        print(f"[Blynk] led {'ON' if relay_state_led else 'OFF'} (V{BLYNK_VPIN_LED})")

    blynk.on(f"V{BLYNK_VPIN_DRYER}", blynk_dryer_handler)
    blynk.on(f"V{BLYNK_VPIN_LED}", blynk_led_handler)

    last_button_state_dryer = GPIO.input(BUTTON_PIN_DRYER)
    last_button_state_led = GPIO.input(BUTTON_PIN_LED)
    while True:
        # nut vat ly may say
        current_button_state_dryer = GPIO.input(BUTTON_PIN_DRYER)
        if current_button_state_dryer == GPIO.LOW and last_button_state_dryer == GPIO.HIGH:
            relay_state_dryer = not relay_state_dryer
            GPIO.output(RELAY_PIN_DRYER, GPIO.HIGH if relay_state_dryer else GPIO.LOW)
            print(f"[Button] may say {'ON' if relay_state_dryer else 'OFF'}")
            blynk.virtual_write(BLYNK_VPIN_DRYER, 1 if relay_state_dryer else 0)
            time.sleep(0.3)
        last_button_state_dryer = current_button_state_dryer

        # nut vat ly led
        current_button_state_led = GPIO.input(BUTTON_PIN_LED)
        if current_button_state_led == GPIO.LOW and last_button_state_led == GPIO.HIGH:
            relay_state_led = not relay_state_led
            GPIO.output(RELAY_PIN_LED, GPIO.HIGH if relay_state_led else GPIO.LOW)
            print(f"[Button] led {'ON' if relay_state_led else 'OFF'}")
            blynk.virtual_write(BLYNK_VPIN_LED, 1 if relay_state_led else 0)
            time.sleep(0.3)
        last_button_state_led = current_button_state_led

        time.sleep(0.01)

if __name__ == '__main__':
    relay_thread = threading.Thread(target=relay_control_thread, daemon=True)
    relay_thread.start()

    master = None
    try:
        master = modbus_rtu.RtuMaster(serial_port)
        master.set_timeout(2.0)
        master.set_verbose(True)

        lan_do = 10
        next_cycle_time = time.time()

        last_alert = get_last_alert_state()
        alert_now = None

        while True:
            tmp_von = []
            tmp_ampe = []
            tmp_power = []

            for _ in range(lan_do):
                von, ampe, power = read_modbus(master)
                tmp_von.append(von)
                tmp_ampe.append(ampe)
                tmp_power.append(power)

            next_cycle_time += 1
            sleep_time = next_cycle_time - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)

            vn_time = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
            date = vn_time.strftime("%Y-%m-%d")
            hour_full = vn_time.strftime("%H:%M:%S")
            hour_gio = vn_time.strftime("%H:00:00")
            thoi_gian_full = f"{date} {hour_full}"
            thoi_gian_hour = f"{date} {hour_gio}"

            tb_von = int(sum(tmp_von) / len(tmp_von)) if tmp_von else 0
            tb_ampe = round(sum(tmp_ampe) / len(tmp_ampe), 1) if tmp_ampe else 0
            tb_power = int(sum(tmp_power) / len(tmp_power)) if tmp_power else 0

            print(f"Thoi gian : {date}  {hour_full}")
            print(f"Dien ap (V): {tb_von}")
            print(f"Dong dien (A): {tb_ampe}")
            print(f"Cong suat (W): {tb_power}")
            
            # hien thi bieu do tren blynk
            blynk.virtual_write(2, tb_power)

            cao, thap = get_ai_limits(thoi_gian_hour)
            print(f"nguong_tren = {cao} --- nguong_duoi = {thap}")

            new_status = "normal"
            limit_used = None
            if cao is not None and thap is not None:
                if tb_power > cao:
                    new_status = "cao hon"
                    limit_used = cao
                elif tb_power < thap:
                    new_status = "thap hon"
                    limit_used = thap

            canh_bao_text = new_status if new_status in ["cao hon", "thap hon"] else None
            oled(date, hour_full, tb_von, tb_ampe, tb_power, canh_bao=canh_bao_text)

            # dieu khien led ao de canh bao (luon tat, chi sang khi co canh bao, dung V3 cho LED ao)
            if canh_bao_text is not None:
                blynk.virtual_write(BLYNK_VPIN_ALERT_LED, 1)
            else:
                blynk.virtual_write(BLYNK_VPIN_ALERT_LED, 0)
            blynk.run()
            
            with open("do_dien.csv", 'a', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([date, hour_full, tb_von, tb_ampe, tb_power])

            if new_status != last_alert.get("status", "normal"):
                if new_status in ["cao hon", "thap hon"] and SEND_EMAIL:
                    # Dung thread rieng de gui email, khong block vong lap
                    send_email_alert_async(thoi_gian_full, tb_power, limit_used, new_status)
                save_alert_state(thoi_gian_full, new_status, tb_power, limit_used)
                last_alert = get_last_alert_state()
            print("\n")

    except KeyboardInterrupt:
        print('Dung lai')
    except Exception as e:
        print(f"Co loi : {e}")
    finally:
        if master is not None:
            try:
                master.close()
            except Exception:
                pass
        GPIO.cleanup()