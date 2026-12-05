def show_performance(results):
    print("\n--- Transmission performance ---")
    print(f"Protocol:              {results['protocol']}")
    print(f"Bytes sent:            {results['bytes_sent']}")
    print(f"Bytes received:        {results['bytes_received']}")
    print(f"Successful delivery:   {results['delivery_percent']}%")
    print(f"Transmission time:     {results['transmission_time_seconds']} seconds")
    print(f"Throughput:            {results['throughput_mbps']} Mbps")
    print(f"Packet loss:           {results['packet_loss_percent']}")
