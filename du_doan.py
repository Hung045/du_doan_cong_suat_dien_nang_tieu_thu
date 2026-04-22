import pandas as pd
import matplotlib.pyplot as plt
from prophet import Prophet
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
import smtplib
from email.mime.text import MIMEText

# Hàm gửi email cảnh báo bất thường dự báo trong tương lai
def send_future_warning_email(future_warnings):
    EMAIL_FROM = "ndhungg204@gmail.com"
    EMAIL_PASS = "aoik tbtn xrtt onvd"
    EMAIL_TO = "hungngyuendinh65@gmail.com"

    subject = "Cảnh báo: Dự báo nguy cơ bất thường điện năng trong tương lai"
    content = "Dưới đây là các thời điểm dự báo có nguy cơ bất thường:\n\n"
    content += "Thời gian        | yhat (W) | yhat_lower (W) | yhat_upper (W)\n"
    content += "-"*60 + "\n"
    for _, row in future_warnings.iterrows():
        content += f"{row['ds']} | {row['yhat']:.2f} | {row['yhat_lower']:.2f} | {row['yhat_upper']:.2f}\n"

    msg = MIMEText(content)
    msg['Subject'] = subject
    msg['From'] = EMAIL_FROM
    msg['To'] = EMAIL_TO

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(EMAIL_FROM, EMAIL_PASS)
            server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())
        print("Đã gửi email cảnh báo dự báo bất thường tương lai!")
    except Exception as e:
        print("Lỗi gửi email cảnh báo:", e)

# doc do_dien.csv
df = pd.read_csv("do_dien.csv", names=["Date", "Time", "Voltage", "Current", "Power"])
df["Datetime"] = pd.to_datetime(df["Date"] + " " + df["Time"], errors="coerce")
df["Power"] = pd.to_numeric(df["Power"], errors="coerce")
df = df.dropna(subset=["Datetime", "Power"])
df = df[(df["Power"] >= 0) & (df["Power"] < 10000)].drop_duplicates(subset=["Datetime"])
df = df.sort_values("Datetime")

# cong suat trung binh theo phut de ve bieu do
df_minutely = df.set_index("Datetime").resample('1min').mean(numeric_only=True).reset_index()

# trung binh cong suat theo gio
df_hourly = df.set_index("Datetime").resample('1h').mean(numeric_only=True).reset_index()
if not df_hourly.empty:
    min_time = df_hourly["Datetime"].min()
    max_time = df_hourly["Datetime"].max()
    all_hours = pd.date_range(start=min_time, end=max_time, freq='1h')
    df_hourly = df_hourly.set_index("Datetime").reindex(all_hours)
    df_hourly = df_hourly.rename_axis("Datetime").reset_index()
    df_hourly["Power"] = df_hourly["Power"].fillna(0)
else:
    all_hours = pd.date_range(end=pd.Timestamp.now(), periods=24, freq='1h')
    df_hourly = pd.DataFrame({"Datetime": all_hours, "Power": [0]*24})

df_pro = df_hourly.rename(columns={"Datetime": "ds", "Power": "y"})

# tinh tien dien
ngay_bat_dau = df_hourly["Datetime"].min().strftime("%Y-%m-%d")
ngay_ket_thuc = df_hourly["Datetime"].max().strftime("%Y-%m-%d")
tong_kwh = df_hourly["Power"].sum() / 1000
gia_dien = 3000
tien_dien = tong_kwh * gia_dien
print(f"Luong dien tieu thu : {ngay_bat_dau} den {ngay_ket_thuc}")
print(f"Tong : {tong_kwh:.1f} kWh")
print(f"So tien dien : {int(tien_dien)} đồng")

# du bao trung binh theo gio
model = Prophet()
model.fit(df_pro)
future = model.make_future_dataframe(periods=24, freq='h')
forecast = model.predict(future)

forecast["yhat"] = forecast["yhat"].clip(lower=0)
forecast["yhat_lower"] = forecast["yhat_lower"].clip(lower=0)
forecast["yhat_upper"] = forecast["yhat_upper"].clip(lower=0)

# du bao som bat thuong trong tuong lai
NGUONG_NGUY_HIEM = 160
NGUONG_THAP_NGUY_HIEM = 0

forecast["future_anomaly"] = (forecast["yhat_upper"] > NGUONG_NGUY_HIEM) | (forecast["yhat_lower"] < NGUONG_THAP_NGUY_HIEM)
future_warnings = forecast[forecast["future_anomaly"]]
if not future_warnings.empty:
    print("Canh bao: Co nguy co bat thuong tai cac thoi diem sau:")
    print(future_warnings[["ds", "yhat", "yhat_lower", "yhat_upper"]])
    send_future_warning_email(future_warnings[["ds", "yhat", "yhat_lower", "yhat_upper"]])

# luu nguong du bao vao nguong_du_bao.csv
nguong = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]]
nguong.to_csv("nguong_du_bao.csv", index=False)

# phat hien bat thuong: ngoai vung tin cay
df_merge = df_pro.merge(
    forecast[["ds", "yhat_lower", "yhat_upper"]],
    on="ds", how="left"
)
df_merge["bat_thuong"] = (df_merge["y"] < df_merge["yhat_lower"]) | (df_merge["y"] > df_merge["yhat_upper"])

# luu diem bat thuong ra file
df_bat_thuong = df_merge[df_merge["bat_thuong"]]
df_bat_thuong.to_csv("bat_thuong.csv", index=False)

# ve bieu do
plt.figure(figsize=(15, 6))

plt.plot(df_pro["ds"], df_pro["y"], label="Cong suat TB theo gio (thuc te)", color="#0057b7", linewidth=2.2, zorder=3)
plt.plot(forecast["ds"], forecast["yhat"], label="Du bao trung binh gio (AI)", color="#ff9500", linewidth=2.2, zorder=4, linestyle="--")
plt.fill_between(
    forecast["ds"],
    forecast["yhat_lower"],
    forecast["yhat_upper"],
    color="#0eee19", alpha=0.3, label="Vung tin cay"
)
plt.scatter(df_merge[df_merge["bat_thuong"]]["ds"], df_merge[df_merge["bat_thuong"]]["y"],
            color="red", marker="x", s=40, label="Bat thuong", zorder=10)

plt.grid(True, which='major', linestyle='--', linewidth=1.5, alpha=1)
plt.grid(True, which='minor', linestyle=':', linewidth=1.0, alpha=0.8)
plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d-%m\n%H:%M'))
plt.gca().xaxis.set_minor_locator(mdates.HourLocator(byhour=range(0, 24, 3)))
plt.tick_params(axis='x', labelsize=11)
plt.tick_params(axis='y', labelsize=11)
plt.xticks(rotation=0)
plt.yticks(fontsize=11)

plt.xlabel("Thoi gian", fontsize=13)
plt.ylabel("Cong suat (W)", fontsize=13)
plt.title("Du bao AI trung binh theo gio va phat hien bat thuong", fontsize=15)
plt.legend(loc="upper right", fontsize=11)
plt.tight_layout()
plt.show()