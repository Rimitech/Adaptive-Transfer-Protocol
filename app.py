
from flask import Flask, render_template, request, jsonify
from decision_engine import decide
from transmitter import transmit
from inputcurrent import ping_once, measure_download_mbps
import statistics

app = Flask(__name__)


def get_network_conditions():
    samples = [ping_once() for _ in range(5)]
    valid = [x for x in samples if x is not None]

    latency = statistics.mean(valid) if valid else 50.0
    packet_loss = (5 - len(valid)) / 5 * 100

    bandwidth = measure_download_mbps()
    if bandwidth is None:
        bandwidth = 20.0

    if latency >= 150 or packet_loss >= 10:
        load = "high"
    elif latency >= 60 or packet_loss >= 3:
        load = "medium"
    else:
        load = "low"

    return {
        "latency": round(min(latency, 200), 2),
        "Packetloss": round(min(packet_loss, 20), 2),
        "bandwidth": round(min(bandwidth, 100), 2),
        "network load": load
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/network")
def network():
    try:
        return jsonify({
            "ok": True,
            "condition": get_network_conditions()
        })
    except Exception as exc:
        app.logger.exception("Network check failed")
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/transmit", methods=["POST"])
def api_transmit():
    try:
        data = request.get_json(silent=True) or {}
        message = data.get("message", "")

        if not isinstance(message, str) or not message.strip():
            return jsonify({
                "ok": False,
                "error": "Please enter a message."
            }), 400

        payload = message.encode("utf-8")

        if len(payload) > 100_000:
            return jsonify({
                "ok": False,
                "error": "Maximum message size is 100 KB."
            }), 400

        requirements = {
            "Data-size": max(1, (len(payload) + 1023) // 1024),
            "Priority": data.get("priority", "medium"),
            "Reliability": data.get("reliability", "high"),
            "Latency sensitivity": data.get(
                "latency_sensitivity", "medium"
            ),
            "Loss Tolerance": float(data.get("loss_tolerance", 1))
        }

        condition = get_network_conditions()
        decision = decide(requirements, condition)
        protocol = decision["selected_protocol"]
        metrics = transmit(protocol, message)

        return jsonify({
            "ok": True,
            "condition": condition,
            "decision": decision,
            "metrics": metrics
        })
    except Exception as exc:
        app.logger.exception("Transmission failed")
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
