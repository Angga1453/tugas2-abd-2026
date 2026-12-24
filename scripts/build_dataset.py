import argparse
from pathlib import Path
import duckdb


def build_dataset(destination: str, row_count: int = 1_200_000) -> Path:
    if row_count < 1_000_001:
        raise ValueError("row_count harus lebih dari 1.000.000 sesuai rubrik")
    output = Path(destination)
    output.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    try:
        con.execute("""
            COPY (
                SELECT range::BIGINT AS id,
                    DATE '2024-01-01' + (range % 1095)::INTEGER AS tanggal,
                    'Wilayah ' || ((range % 8) + 1)::VARCHAR AS wilayah,
                    CASE WHEN range % 7 = 0 THEN 'Kategori A'
                         WHEN range % 7 IN (1, 2) THEN 'Kategori B'
                         ELSE 'Kategori C' END AS kategori,
                    ROUND(20.0 + (range % 15) * 1.1 + (range % 3)
                          + CASE WHEN range % 997 = 0 THEN 35.0 ELSE 0.0 END, 2) AS nilai_metrik,
                    (range % 997 = 0)::BOOLEAN AS is_anomaly
                FROM range(?)
            ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)
        """, [row_count, str(output)])
        actual = con.execute("SELECT COUNT(*) FROM read_parquet(?)", [str(output)]).fetchone()[0]
        if actual != row_count:
            raise RuntimeError(f"Jumlah baris tidak sesuai: {actual} != {row_count}")
    finally:
        con.close()
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/processed/metrik_operasional.parquet")
    parser.add_argument("--rows", type=int, default=1_200_000)
    args = parser.parse_args()
    print(f"Dataset tersimpan: {build_dataset(args.output, args.rows)}")
