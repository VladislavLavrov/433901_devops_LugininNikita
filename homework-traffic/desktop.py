"""Desktop client. Uses only Python's standard library and Tk."""
import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.request import Request, urlopen
from uuid import uuid4

API = os.environ.get("TRAFFIC_API", "http://127.0.0.1:18067")


def call(path, method="GET", body=None, headers=None):
    with urlopen(Request(API + path, data=body, method=method, headers=headers or {}),
                 timeout=8) as response:
        return json.load(response)


def show(report):
    status.set(f"Отчёт №{report['id']}  •  {report['label']}    |    "
               f"{report['packets']} пакетов  /  {report['bytes']} байт")
    table.delete(*table.get_children())
    for item in report["flows"]:
        table.insert("", "end", values=(
            f"{item['source']}:{item['sport']}", f"{item['target']}:{item['dport']}",
            item["protocol"], item["packets"], item["bytes"]))
    graph.delete("all")
    series = report["graph"]
    top = max(21, max(sample["packets"] for sample in series))
    y = 206 - 157 * 20/top
    graph.create_text(16, 20, anchor="w", text="Интенсивность трафика  •  пакетов за секунду",
                      fill="#18374e", font=("Segoe UI", 13, "bold"))
    graph.create_line(20, y, 925, y, fill="#7f6075", dash=(6, 4))
    graph.create_text(924, y-10, anchor="e", text="Порог источника: 20 пак/с", fill="#6c425c")
    stride = 900 / min(30, len(series))
    for i, sample in enumerate(series[:30]):
        x = 26 + stride*i
        packets = sample["packets"]
        graph.create_rectangle(x, 206-157*packets/top, x+stride*.61, 206,
                               fill="#147c85", outline="")
        graph.create_text(x+stride*.305, 193-157*packets/top, text=str(packets), fill="#123548")
        graph.create_text(x+stride*.305, 224, text=f"{sample['second']} с", fill="#123548")
    alerts = report["alerts"]
    findings.set("\n".join(f"+{a['second']} с   {a['address']}   {a['packets']} пак/с"
                           for a in alerts[:4]) or "Превышений порога нет")


def action(operation):
    try:
        operation()
    except (OSError, ValueError, KeyError) as error:
        messagebox.showerror("Анализатор трафика", str(error))


def demo():
    show(call("/analyses", "POST"))


def load_report():
    name = filedialog.askopenfilename(filetypes=[("Результат анализа", "*.json")])
    if name:
        show(json.loads(Path(name).read_text(encoding="utf-8")))


def import_pcap():
    filename = filedialog.askopenfilename(filetypes=[("Захваты пакетов", "*.pcap *.pcapng")])
    if not filename:
        return
    path = Path(filename)
    if path.stat().st_size > 7_500_000:
        raise ValueError("Размер файла должен быть меньше 7,5 МБ.")
    boundary = uuid4().hex
    start = f'--{boundary}\r\nContent-Disposition: form-data; name="capture"; filename="capture.pcap"\r\n\r\n'
    body = start.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    show(call("/analyses", "POST", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))


def latest():
    records = call("/analyses")
    if records:
        show(call(f"/analyses/{records[0]['id']}"))
    else:
        status.set("В PostgreSQL пока нет отчётов.")


root = tk.Tk()
root.title("Анализатор сетевого трафика")
root.geometry("1000x675")
root.configure(bg="#eff5f8")
root.resizable(False, False)
style = ttk.Style(root)
style.theme_use("clam")
style.configure("Treeview", rowheight=31, font=("Segoe UI", 11))
style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"))
tk.Label(root, text="Анализатор сетевого трафика", font=("Segoe UI", 24, "bold"),
         bg="#eff5f8", fg="#18374e").pack(anchor="w", padx=25, pady=(17, 7))
toolbar = ttk.Frame(root)
toolbar.pack(anchor="w", padx=25)
for label, callback in [("Демо", demo), ("Открыть PCAP", import_pcap),
                        ("Последний из БД", latest), ("Открыть JSON", load_report)]:
    ttk.Button(toolbar, text=label, command=lambda f=callback: action(f)).pack(side="left", padx=(0, 7))
status = tk.StringVar(value="Выберите источник данных")
tk.Label(root, textvariable=status, font=("Segoe UI", 12), bg="#eff5f8", fg="#18374e").pack(anchor="w", padx=25, pady=10)
table = ttk.Treeview(root, columns=("src","dst","proto","pkt","bytes"), show="headings", height=3)
for key, label, width in [("src","Узел A",270),("dst","Узел B",270),("proto","Протокол",125),
                           ("pkt","Пакеты",135),("bytes","Байты",143)]:
    table.heading(key, text=label)
    table.column(key, width=width, anchor="center")
table.pack(padx=25, anchor="w")
graph = tk.Canvas(root, width=946, height=243, bg="white", highlightthickness=0)
graph.pack(pady=(15, 7))
tk.Label(root, text="Аномалии интенсивности", bg="#eff5f8", fg="#18374e",
         font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=25)
findings = tk.StringVar()
tk.Label(root, textvariable=findings, justify="left", bg="#eff5f8", fg="#8a3d32",
         font=("Segoe UI", 12)).pack(anchor="w", padx=25)
if os.environ.get("TRAFFIC_RESULT"):
    show(json.loads(Path(os.environ["TRAFFIC_RESULT"]).read_text(encoding="utf-8")))
root.mainloop()

