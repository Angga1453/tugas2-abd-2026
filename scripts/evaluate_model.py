import argparse
import json

import polars as pl

from src.model import evaluate_anomaly_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluasi model anomali pada Parquet sintetis.")
    parser.add_argument("--input", default="data/processed/metrik_operasional.parquet")
    parser.add_argument("--sample-size", type=int, default=100_000)
    args = parser.parse_args()
    frame = pl.read_parquet(args.input)
    metrics = evaluate_anomaly_model(frame, sample_size=args.sample_size)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
