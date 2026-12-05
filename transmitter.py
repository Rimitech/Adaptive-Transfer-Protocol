
import socket
import threading
import time

HOST = "127.0.0.1"
TCP_CHUNK_SIZE = 48000
UDP_CHUNK_SIZE = 1200

def transmit(protocol, data_size_kb):
    protocol = protocol.upper()
    if protocol not in ("TCP", "UDP"):
        raise ValueError("Protocol must be TCP or UDP.")

    total_bytes = int(len(data_size_kb)) * 1024
    payload = b"C" * total_bytes
    result = {}
    errors = []
    receiver_ready = threading.Event()

    if protocol == "TCP":
        def receive_tcp():
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
                    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    server.bind((HOST, 0))
                    server.listen(1)
                    result["port"] = server.getsockname()[1]
                    receiver_ready.set()
                    connection, _ = server.accept()
                    with connection:
                        received = 0
                        while True:
                            chunk = connection.recv(65536)
                            if not chunk:
                                break
                            received += len(chunk)
                    result["received_bytes"] = received
            except OSError as error:
                errors.append(str(error))
                receiver_ready.set()

        thread = threading.Thread(target=receive_tcp, daemon=True)
        thread.start()
        if not receiver_ready.wait(3) or "port" not in result:
            raise RuntimeError("TCP receiver could not start: " + "; ".join(errors))

        start = time.perf_counter()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sender:
            sender.connect((HOST, result["port"]))
            for start_byte in range(0, total_bytes, TCP_CHUNK_SIZE):
                sender.sendall(payload[start_byte:start_byte + TCP_CHUNK_SIZE])
            sender.shutdown(socket.SHUT_WR)
        thread.join(5)
        elapsed = max(time.perf_counter() - start, 0.000001)
        return make_metrics(protocol, total_bytes, result.get("received_bytes", 0), elapsed, None)


    def receive_udp():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
                server.bind((HOST, 0))
                server.settimeout(2)
                result["port"] = server.getsockname()[1]
                receiver_ready.set()
                received_sequences = set()
                received_bytes = 0

                while True:
                    try:
                        packet, _ = server.recvfrom(65535)
                    except socket.timeout:
                        break

                    if packet.startswith(b"CNDC_END"):
                        result["expected_packets"] = int.from_bytes(packet[8:12], "big")
                        break

                    if len(packet) >= 4:
                        sequence = int.from_bytes(packet[:4], "big")
                        if sequence not in received_sequences:
                            received_sequences.add(sequence)
                            received_bytes += len(packet) - 4

                result["received_packets"] = len(received_sequences)
                result["received_bytes"] = received_bytes
        except OSError as error:
            errors.append(str(error))
            receiver_ready.set()

    thread = threading.Thread(target=receive_udp, daemon=True)
    thread.start()
    if not receiver_ready.wait(3) or "port" not in result:
        raise RuntimeError("UDP receiver could not start: " + "; ".join(errors))

    start = time.perf_counter()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        total_packets = (total_bytes + UDP_CHUNK_SIZE - 1) // UDP_CHUNK_SIZE
        for sequence, start_byte in enumerate(range(0, total_bytes, UDP_CHUNK_SIZE)):
            chunk = payload[start_byte:start_byte + UDP_CHUNK_SIZE]
            sender.sendto(sequence.to_bytes(4, "big") + chunk, (HOST, result["port"]))
        sender.sendto(b"CNDC_END" + total_packets.to_bytes(4, "big"), (HOST, result["port"]))

    thread.join(4)
    elapsed = max(time.perf_counter() - start, 0.000001)
    received = result.get("received_bytes", 0)
    received_packets = result.get("received_packets", 0)
    expected_packets = result.get("expected_packets", total_packets)
    packet_loss = max(0, expected_packets - received_packets) / expected_packets * 100
    return make_metrics(protocol, total_bytes, received, elapsed, packet_loss)


def make_metrics(protocol, sent, received, elapsed, packet_loss):
    return {
        "protocol": protocol,
        "bytes_sent": sent,
        "bytes_received": received,
        "delivery_percent": round(received / sent * 100, 2) if sent else 100.0,
        "transmission_time_seconds": round(elapsed, 6),
        "throughput_mbps": round(received * 8 / elapsed / 1_000_000, 4),
        "packet_loss_percent": round(packet_loss, 2) if packet_loss is not None else "Not directly measured for TCP",
    }
