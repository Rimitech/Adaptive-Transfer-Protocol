
document.addEventListener("DOMContentLoaded", () => {
    const messageBox = document.getElementById("message");
    const sendButton = document.getElementById("send");
    const errorBox = document.getElementById("error");

    // Update the payload size while typing.
    function updatePayload() {
        const message = messageBox ? messageBox.value : "";
        const bytes = new TextEncoder().encode(message).length;

        const bytesElement = document.getElementById("bytes");
        const charactersElement = document.getElementById("characters");

        if (bytesElement) {
            bytesElement.textContent = bytes;
        }

        if (charactersElement) {
            charactersElement.textContent = message.length;
        }
    }

    if (messageBox) {
        messageBox.addEventListener("input", updatePayload);
        updatePayload();
    }

    function showError(message) {
        if (errorBox) {
            errorBox.textContent = message;
            errorBox.style.display = "block";
        } else {
            alert(message);
        }
    }

    function clearError() {
        if (errorBox) {
            errorBox.textContent = "";
            errorBox.style.display = "none";
        }
    }

    function setText(id, value) {
        const element = document.getElementById(id);
        if (element && value !== undefined && value !== null) {
            element.textContent = value;
        }
    }

    function setScore(scoreId, barId, score) {
        if (score === undefined || score === null) return;

        const number = Number(score);
        if (!Number.isFinite(number)) return;

        // Support either a 0–1 score or a 0–100 score.
        const percent = Math.max(
            0,
            Math.min(100, number <= 1 ? number * 100 : number)
        );

        setText(scoreId, percent.toFixed(1) + "%");

        const bar = document.getElementById(barId);
        if (bar) {
            bar.style.width = percent + "%";
        }
    }

    // Load measured network conditions when the page opens.
    async function loadNetwork() {
        try {
            const response = await fetch("/api/network");
            const data = await response.json();

            if (!response.ok || !data.ok) {
                throw new Error(data.error || "Network check failed.");
            }

            const c = data.condition || {};

            setText("latency", (c.latency ?? "—") + " ms");
            setText("loss", (c.Packetloss ?? c.packet_loss ?? "—") + "%");
            setText("bandwidth", (c.bandwidth ?? "—") + " Mbps");
            setText("load", c["network load"] ?? c.network_load ?? "—");
        } catch (error) {
            console.error("Network check:", error);
            setText("latency", "Unavailable");
            setText("loss", "Unavailable");
            setText("bandwidth", "Unavailable");
            setText("load", "Unavailable");
        }
    }

    // Submit the actual message to the Flask backend.
    async function sendMessage() {
        clearError();

        if (!messageBox || !messageBox.value.trim()) {
            showError("Please type a message before sending.");
            return;
        }

        const originalButtonText = sendButton
            ? sendButton.textContent
            : "";

        if (sendButton) {
            sendButton.disabled = true;
            sendButton.textContent = "Analysing and sending...";
        }

        try {
            const payload = {
                message: messageBox.value,
                priority: document.getElementById("priority")?.value || "medium",
                reliability: document.getElementById("reliability")?.value || "high",
                latency_sensitivity:
                    document.getElementById("sensitivity")?.value || "medium",
                loss_tolerance:
                    Number(document.getElementById("tolerance")?.value ?? 1)
            };

            const response = await fetch("/api/transmit", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (!response.ok || !data.ok) {
                throw new Error(data.error || "Transmission failed.");
            }

            const decision = data.decision || {};
            const metrics = data.metrics || {};

            const protocol =
                decision.selected_protocol ??
                decision.protocol ??
                decision.selected ??
                metrics.protocol ??
                "Unknown";

            // Show the protocol decision.
            setText("selected", String(protocol).toUpperCase());
            setText(
                "reason",
                decision.reason ??
                decision.explanation ??
                "Protocol selected using the decision engine."
            );

            // Show scores if the backend provides them.
            setScore(
                "tcp-score",
                "tcp-bar",
                decision.tcp_score ??
                decision.tcp_percent ??
                decision.tcp_suitability
            );

            setScore(
                "udp-score",
                "udp-bar",
                decision.udp_score ??
                decision.udp_percent ??
                decision.udp_suitability
            );

            // Show actual transmission results.
            setText("sent", metrics.bytes_sent ?? "—");
            setText("received", metrics.bytes_received ?? "—");
            setText("delivery", (metrics.delivery_percent ?? "—") + "%");
            setText(
                "time",
                (metrics.transmission_time_seconds ?? "—") + " s"
            );
            setText("throughput", (metrics.throughput_mbps ?? "—") + " Mbps");
            setText(
                "measured-loss",
                typeof metrics.packet_loss_percent === "number"
                    ? metrics.packet_loss_percent + "%"
                    : metrics.packet_loss_percent ?? "—"
            );

            setText(
                "received-message",
                metrics.received_message ?? "(No message returned)"
            );

            setText(
                "integrity",
                metrics.message_matches === true
                    ? "Message received correctly"
                    : metrics.message_matches === false
                    ? "Received message differs from the original"
                    : "Integrity result unavailable"
            );

            setText("server-status", "Transmission completed");
            setText("bytes", payload.message.length
                ? new TextEncoder().encode(payload.message).length
                : 0);
        } catch (error) {
            console.error("Transmission error:", error);
            showError(error.message || "Something went wrong.");
            setText("server-status", "Transmission failed");
        } finally {
            if (sendButton) {
                sendButton.disabled = false;
                sendButton.textContent = originalButtonText || "Send";
            }
        }
    }

    if (sendButton) {
        sendButton.addEventListener("click", sendMessage);
    } else {
        console.error('Cannot find the Send button: expected id="send".');
    }

    loadNetwork();
});
