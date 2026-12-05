def get_inputs():
    print("\n--- Transmission requirements ---")

    while True:
        try:
            data_size = int(input("Data size in KB (1-100000): "))
            if 1 <= data_size <= 100000:
                break
            print("Enter a value between 1 and 100000.")
        except ValueError:
            print("Enter a whole number.")

    choices = ["low", "medium", "high"]
    answers = {}
    for field, prompt in [
        ("Priority", "Data priority"),
        ("Reliability", "Required reliability"),
        ("Latency sensitivity", "Latency sensitivity"),
    ]:
        while True:
            answer = input(f"{prompt} (low/medium/high): ").strip().lower()
            if answer in choices:
                answers[field] = answer
                break
            print("Choose low, medium, or high.")

    while True:
        try:
            loss_tolerance = float(input("Acceptable packet loss (%) (0-100): "))
            if 0 <= loss_tolerance <= 100:
                break
            print("Enter a value between 0 and 100.")
        except ValueError:
            print("Enter a number, for example 2 or 2.5.")

    return {
        "Data-size": data_size,
        "Priority": answers["Priority"],
        "Reliability": answers["Reliability"],
        "Latency sensitivity": answers["Latency sensitivity"],
        "Loss Tolerance": loss_tolerance,
    }
