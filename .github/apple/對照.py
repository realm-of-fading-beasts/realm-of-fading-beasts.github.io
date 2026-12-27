"""這台 Safari 拍不拍得到最普通的網頁？跟我們的網頁無關的對照組"""
import sys, time, io
from pathlib import Path
from selenium import webdriver
from PIL import Image, ImageStat
OUT = Path(__file__).resolve().parent / "動手版/shots"; OUT.mkdir(exist_ok=True)
d = webdriver.Safari(); d.set_window_size(1000, 700)
for n, h in {"只有字和色塊": "<body style='background:#fff'><h1 style='font-size:90px'>HELLO 123</h1><div style='width:300px;height:200px;background:#e02020'></div>", "會動的層": "<body style='background:#fff'><div style='position:fixed;inset:0;background:#204060;will-change:transform'><h1 style='font-size:90px;color:#fff'>HELLO 123</h1></div>"}.items():
    d.get("data:text/html;charset=utf-8," + __import__("urllib.parse").parse.quote("<!doctype html>" + h)); time.sleep(2)
    m = Image.open(io.BytesIO(d.get_screenshot_as_png())).convert("RGB"); m.save(OUT / f"對照_{n}.jpg"); print("問 對照", n, "有幾種顏色", len(m.resize((200, 140)).getcolors(99999)), "深淺", round(ImageStat.Stat(m.convert("L")).stddev[0], 1), flush=True)
d.quit()
