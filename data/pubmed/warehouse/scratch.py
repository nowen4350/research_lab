"""Write one bounded query result as private, expiring R2 Parquet."""

import io
import sys

import pyarrow.parquet as pq

MAX_BYTES = 64 * 1024**2


class ResultBuffer(io.BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_BYTES:
            raise ValueError("Scratch Parquet exceeds 64 MiB. Filter or aggregate the query.")
        return super().write(data)


def save(result, store, days, snapshot):
    rows = 0
    with ResultBuffer() as buffer, result.to_arrow_reader(8192) as reader:
        with pq.ParquetWriter(buffer, reader.schema, compression="zstd") as writer:
            for batch in reader:
                writer.write_batch(batch)
                rows += batch.num_rows
        if not rows:
            raise ValueError("Empty result. No scratch file written.")
        size = buffer.tell()
        uri, expiration = store.put_scratch(buffer, days, snapshot)
    detail = f" ({expiration})" if expiration else ""
    print(f"{rows} rows, {size} bytes, {days}-day R2 expiry{detail}", file=sys.stderr)
    print(uri)
