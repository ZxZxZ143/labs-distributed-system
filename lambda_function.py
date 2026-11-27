"""Stateless HTTP API payload 2.0 handler with no external dependencies."""
import base64
import binascii
import json
from datetime import datetime


def response(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def lambda_handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method")
    path = event.get("rawPath")

    if method == "GET" and path == "/time":
        return response(200, {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

    if method == "POST" and path == "/echo":
        body = event.get("body")
        if not isinstance(body, str) or not body:
            return response(400, {"error": "request body is required"})
        if event.get("isBase64Encoded", False):
            try:
                body = base64.b64decode(body, validate=True).decode("utf-8")
            except (binascii.Error, ValueError, UnicodeDecodeError):
                return response(400, {"error": "invalid base64 UTF-8 body"})
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return response(400, {"error": "invalid JSON"})
        if not isinstance(data, dict):
            return response(400, {"error": "JSON body must be an object"})
        if "message" not in data:
            return response(400, {"error": "field 'message' is required"})
        return response(200, {"reply": data["message"]})

    return response(404, {"error": "not found"})
