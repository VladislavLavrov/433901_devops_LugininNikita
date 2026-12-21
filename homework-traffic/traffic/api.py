import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import psycopg
from flask import Flask, jsonify, request
from psycopg.types.json import Jsonb
from scapy.error import Scapy_Exception

from analysis import make_demo, read_capture

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024


def connect():
    return psycopg.connect(host=os.environ["DB_HOST"], dbname="traffic",
                           user="traffic", password=os.environ["DB_PASSWORD"],
                           connect_timeout=4)


@app.get("/health")
def health():
    try:
        with connect() as db:
            db.execute("SELECT id FROM analyses LIMIT 1")
    except psycopg.Error:
        return {"database": "unavailable"}, 503
    return {"database": "ok"}


@app.post("/analyses")
def create():
    capture = request.files.get("capture")
    try:
        if capture is None:
            result = make_demo()
        else:
            with NamedTemporaryFile() as temp:
                capture.save(temp.name)
                result = read_capture(Path(temp.name))
    except (ValueError, EOFError, OSError, Scapy_Exception):
        return {"error": "Загрузите корректный PCAP или PCAPNG с IP-трафиком."}, 400

    label = "Синтетический PCAP" if capture is None else "Импорт PCAP"
    with connect() as db:
        row = db.execute(
            "INSERT INTO analyses (label, result) VALUES (%s, %s) RETURNING id",
            (label, Jsonb(result)),
        ).fetchone()
    return jsonify(id=row[0], label=label, **result), 201


@app.get("/analyses")
def history():
    with connect() as db:
        rows = db.execute(
            "SELECT id, label, created_at, result->>'packets' "
            "FROM analyses ORDER BY id DESC LIMIT 20"
        ).fetchall()
    return jsonify([dict(id=i, label=label, date=date.isoformat(), packets=int(count))
                    for i, label, date, count in rows])


@app.get("/analyses/<int:analysis_id>")
def detail(analysis_id):
    with connect() as db:
        row = db.execute("SELECT label, result FROM analyses WHERE id = %s",
                         (analysis_id,)).fetchone()
    if row is None:
        return {"error": "Запись не найдена"}, 404
    return jsonify(id=analysis_id, label=row[0], **row[1])

