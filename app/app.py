import os
import socket
import uuid
from datetime import datetime

from flask import Flask, jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern

app = Flask(__name__)

# One thread-safe client and connection pool are shared by all requests.
client = MongoClient(
    os.environ["MONGO_URI"],
    serverSelectionTimeoutMS=3000,
    connectTimeoutMS=1000,
    socketTimeoutMS=4000,
    timeoutMS=5000,
    retryWrites=False,
    retryReads=False,
)
records = client["lab5"].get_collection(
    "records", write_concern=WriteConcern(w="majority")
)


@app.get("/time")
def get_time():
    return jsonify({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "served_by": socket.gethostname(),
    }), 200


@app.post("/echo")
def echo():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "message" not in data:
        return jsonify({"error": "field 'message' is required"}), 400
    return jsonify({"message": data["message"]}), 200


@app.post("/records")
def create_record():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify({"error": "field 'text' must be a string"}), 400

    record = {"_id": str(uuid.uuid4()), "text": data["text"]}
    try:
        records.insert_one(record)
    except PyMongoError:
        return jsonify({"error": "storage unavailable"}), 503

    return jsonify({
        "id": record["_id"],
        "text": record["text"],
        "served_by": socket.gethostname(),
    }), 201


@app.get("/records/<record_id>")
def get_record(record_id):
    try:
        record = records.find_one({"_id": record_id})
    except PyMongoError:
        return jsonify({"error": "storage unavailable"}), 503
    if record is None:
        return jsonify({"error": "record not found"}), 404

    return jsonify({
        "id": record["_id"],
        "text": record["text"],
        "served_by": socket.gethostname(),
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
