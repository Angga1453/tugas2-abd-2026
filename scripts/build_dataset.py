"""Ringkas data per pasal (hasil Tugas 1) menjadi satu baris per peraturan."""
import argparse
import duckdb

SQL = """
COPY (
  SELECT regulation_type AS jenis, enacting_body AS lembaga,
         regulation_number AS nomor, TRY_CAST(year AS INTEGER) AS tahun,
         any_value(about) AS tentang, COUNT(*) AS jumlah_bagian,
         mode(kg_primary_domain) AS domain,
         bool_or(kg_has_obligations) AS ada_kewajiban,
         bool_or(kg_has_prohibitions) AS ada_larangan
  FROM read_parquet('{src}')
  WHERE TRY_CAST(year AS INTEGER) BETWEEN 1945 AND 2026
  GROUP BY ALL
) TO '{out}' (FORMAT parquet, COMPRESSION zstd)
"""

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, help="path/glob Parquet Tugas 1")
    p.add_argument("--output", default="peraturan.parquet")
    a = p.parse_args()
    duckdb.sql(SQL.format(src=a.input, out=a.output))
    n, b = duckdb.execute(f"SELECT COUNT(*), SUM(jumlah_bagian) FROM '{a.output}'").fetchone()
    print(f"{n:,} peraturan dari {b:,} bagian disimpan ke {a.output}")
