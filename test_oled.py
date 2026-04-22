from luma.core.interface.serial import i2c
from luma.oled.device import sh1106
from PIL import Image, ImageDraw, ImageFont
import time

serial = i2c(port=1, address=0x3C)
device = sh1106(serial, width=128, height=64)

def display_on_oled(voltage, current, power):
    image = Image.new("1", (device.width, device.height))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.rectangle((0, 0, device.width, device.height), outline=0, fill=0)
    draw.text((0, 0), f"V: {voltage:.1f} V", font=font, fill=255)
    draw.text((0, 16), f"I: {current:.3f} A", font=font, fill=255)
    draw.text((0, 32), f"P: {power:.1f} W", font=font, fill=255)
    device.display(image)

display_on_oled(220.0, 1.23, 270.5)
time.sleep(5)