import time
import serial
import modbus_tk.defines as cst
from modbus_tk import modbus_rtu

serial_port = serial.Serial(
    port='/dev/ttyUSB0',
    baudrate=9600,
    bytesize=8,
    parity='N',
    stopbits=1,
    xonxoff=0
)

if __name__ == '__main__':
    try:
        master = modbus_rtu.RtuMaster(serial_port)
        master.set_timeout(2.0)
        master.set_verbose(True)

        while True:
            try:
                data = master.execute(1, cst.READ_INPUT_REGISTERS, 0, 10)
                dien_ap = data[0] / 10.0
                dong_dien = (data[1] + (data[2] << 16)) / 1000.0
                cong_suat = (data[3] + (data[4] << 16)) / 10.0

                print(f"Dien ap (V): {dien_ap}")
                print(f"Dong dien (A): {dong_dien}")
                print(f"Cong suat (W): {cong_suat}")
                print("---------------------")

                time.sleep(1)
            except Exception as e:
                print(f"Loi: {str(e)}")
                time.sleep(2)

    except KeyboardInterrupt:
        print('Dung chuong trinh')
    finally:
        master.close()