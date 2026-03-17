import pandas as pd
import sys

df = pd.read_parquet('WS - BMD - Bundesliga 2024-25 - all games combined.parquet')

print(f"Total records: {len(df):,}")
print(f"Columns: {len(df.columns)}")
print("\nColumn names:")
for col in df.columns:
    print(f"  - {col}")

print(f"\nMemory usage: {df.memory_usage(deep=True).sum() / (1024*1024):.2f} MB")

# Check corners only
if 'CornerTaken' in df.columns:
    corners = df[df['CornerTaken'] == 1]
    print(f"\nCorner kicks only: {len(corners):,} records")
    print(f"Corner data size: {corners.memory_usage(deep=True).sum() / (1024*1024):.2f} MB")

