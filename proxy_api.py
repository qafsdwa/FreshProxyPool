#!/usr/bin/env python3
"""HTTP API for reading and deleting stored proxies."""
from flask import Flask, jsonify, request

from config import API_HOST, API_PORT
from db_method import DB
from storage import get_collection

db = DB(get_collection())
app = Flask(__name__)

api_list = {
    "count": "get the count of proxy",
    "get_one": "get a random proxy",
    "get_all": "get all proxy from proxy pool",
    "delete?ip=127.0.0.1:8080&target_url=https://www.baidu.com": "delete the proxy which is unavailable",
}


@app.route("/")
def index():
    return jsonify(api_list)


@app.route("/count/")
def count():
    return "the total number is [%d]" % db.total()


@app.route("/get_one/")
def get_one():
    proxy = db.get_one()
    if not proxy:
        return "no proxy available", 404
    return proxy


@app.route("/get_all/")
def get_all():
    proxies = db.get_all()
    return jsonify([p.decode("utf-8") if isinstance(p, bytes) else p for p in proxies])


@app.route("/delete/", methods=["GET"])
def delete():
    proxy = request.args.get("ip")
    target_url = request.args.get("target_url")
    if not proxy or not target_url:
        return "ip and target_url are required", 400
    db.delete_one(proxy + "_" + target_url)
    return "Delete Successfully"


def run():
    app.run(host=API_HOST, port=API_PORT, debug=False)


if __name__ == "__main__":
    run()
