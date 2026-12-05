
LEVEL_SCORE = {"low": 0.0, "medium": 0.5, "high": 1.0}

def normalize(request, condition):
   
    latency = max(0.0, min(float(condition["latency"]), 200.0))
    packet_loss = max(0.0, min(float(condition["Packetloss"]), 20.0))
    bandwidth = max(0.0, min(float(condition["bandwidth"]), 100.0))
    load = condition["network load"].strip().lower()

    if load not in LEVEL_SCORE:
        raise ValueError("Network load must be low, medium, or high.")

    reliability = request["Reliability"].strip().lower()
    latency_sensitivity = request["Latency sensitivity"].strip().lower()
    priority = request["Priority"].strip().lower()

    for name, value in [("Reliability", reliability),
                        ("Latency sensitivity", latency_sensitivity),
                        ("Priority", priority)]:
        if value not in LEVEL_SCORE:
            raise ValueError(f"{name} must be low, medium, or high.")

    return {
        "latency": 1 - latency / 200,
        "packet_loss": 1 - packet_loss / 20,
        "bandwidth": bandwidth / 100,
        "network_load": 1 - LEVEL_SCORE[load],
        "reliability": LEVEL_SCORE[reliability],
        "latency_sensitivity": LEVEL_SCORE[latency_sensitivity],
        "loss_tolerance": max(0.0, min(float(request["Loss Tolerance"]), 100.0)) / 100,
        "priority": LEVEL_SCORE[priority],
    }


def decide(request, condition):
    
    values = normalize(request, condition)
    latency = values["latency"]
    packet_loss = values["packet_loss"]
    bandwidth = values["bandwidth"]
    network_load = values["network_load"]
    reliability = values["reliability"]
    latency_sensitivity = values["latency_sensitivity"]
    loss_tolerance = values["loss_tolerance"]
    priority = values["priority"]

    tcp_score = (
        0.25 * reliability + 0.20 * packet_loss + 0.15 * latency
        + 0.10 * bandwidth + 0.10 * network_load
        + 0.10 * (1 - latency_sensitivity) + 0.10 * (1 - loss_tolerance)
    )
    udp_score = (
        0.20 * latency_sensitivity + 0.15 * latency + 0.10 * bandwidth
        + 0.10 * network_load + 0.15 * packet_loss
        + 0.15 * (1 - reliability) + 0.15 * loss_tolerance
    )

    tcp_score += 0.05 * priority
    udp_score += 0.05 * (1 - priority)
    tcp_score = min(tcp_score, 1.0)
    udp_score = min(udp_score, 1.0)

    selected = "TCP" if tcp_score >= udp_score else "UDP"
    if selected == "TCP":
        reason = "TCP scored higher under the chosen reliability and network weights."
    else:
        reason = "UDP scored higher under the chosen latency and loss-tolerance weights."

    return {
        "normalized": values,
        "tcp_score": round(tcp_score, 4),
        "udp_score": round(udp_score, 4),
        "tcp_percent": round(tcp_score * 100, 2),
        "udp_percent": round(udp_score * 100, 2),
        "selected_protocol": selected,
        "reason": reason,
    }
