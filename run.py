import argparse
import pandas as pd
from model import PortDisruptionModel

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to fy24_25_port_daily_data.csv")
    parser.add_argument("--port", required=True, help="Port name (e.g., Zeebrugge)")
    parser.add_argument("--date", required=True, help="Disruption start date YYYY-MM-DD")
    parser.add_argument("--duration", type=int, default=7)
    parser.add_argument("--reduction", type=float, default=25.0)
    parser.add_argument("--use_historical", action="store_true", default=False)
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    df["date"] = pd.to_datetime(df["date"])

    model = PortDisruptionModel(df)

    results = model.simulate_disruption(
        port_name=args.port,
        disruption_date=args.date,
        duration_days=args.duration,
        capacity_reduction_pct=args.reduction,
        use_historical=args.use_historical
    )

    out_path = f"/tmp/sim_{args.port.replace(' ', '_').lower()}_{args.date}.csv"
    results.to_csv(out_path, index=False)
    print(f"\n✅ Saved simulation output to: {out_path}")

if __name__ == "__main__":
    main()

