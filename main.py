from inputneed import get_inputs
from inputcurrent import get_current
from decision_engine import decide
from transmitter import transmit
from performance import show_performance

def main():
    
    print("ADAPTIVE TCP/UDP SELECTION AND DATA TRANSMISSION")
    
    request = get_inputs()
    condition = get_current()
    decision = decide(request, condition)

    print("\n--- Protocol suitability scores ---")
    print(f"TCP: {decision['tcp_percent']:.2f}%")
    print(f"UDP: {decision['udp_percent']:.2f}%")
    print(f"Selected protocol: {decision['selected_protocol']}")
    print(f"Reason: {decision['reason']}")

    print("\nSending generated test data through a local socket...")
    results = transmit(decision["selected_protocol"], request["Data-size"])
    show_performance(results)
if __name__ == "__main__":
    main()
