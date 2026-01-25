from flask import Flask, request, jsonify
import redis
import requests
import yaml
import json

# Load config
with open("config-api.yaml") as f:
    config = yaml.safe_load(f)

app = Flask(__name__)

redis_client = redis.Redis(
    host=config["redis"]["host"],
    port=config["redis"]["port"],
    decode_responses=True
)

BACKEND_URL = config["backend"]["url"]
CACHE_TTL = config["redis"]["ttl"]

@app.route("/user")
def get_user():
    user_id = request.args.get("id")
    if not user_id:
        return jsonify({"error": "missing id"}), 400

    cache_key = f"user:{user_id}"
    cached_data = redis_client.get(cache_key)

    if cached_data:
        return jsonify({
            "cached": True,
            "user": json.loads(cached_data)
        })

    response = requests.get(BACKEND_URL, params={"id": user_id})
    if response.status_code != 200:
        return jsonify({"error": "user not found"}), 404

    user_data = response.json()
    redis_client.setex(cache_key, CACHE_TTL, json.dumps(user_data))

    return jsonify({
        "cached": False,
        "user": user_data
    })

if __name__ == "__main__":
    app.run(
        host=config["server"]["host"],
        port=config["server"]["port"]
    )
