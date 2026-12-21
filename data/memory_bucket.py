"""An in-memory subset of the object API for offline tests."""

import hashlib
import io

from botocore.exceptions import ClientError


class Bucket:
    def __init__(self):
        self.data = {}
        self.rules = [{"Status": "Enabled", "Filter": {"Prefix": "1d/"}, "Expiration": {"Days": 1}}]
        self.fail = None
        self.ranges = []
        self.downloads = []

    def get_bucket_lifecycle_configuration(self, **kwargs):
        return {"Rules": self.rules}

    def get_paginator(self, operation):
        assert operation == "list_objects_v2"
        return self

    def paginate(self, Prefix="", **kwargs):
        for key, (data, _) in self.data.items():
            if key.startswith(Prefix):
                yield {
                    "Contents": [
                        {"Key": key, "Size": len(data), "ETag": hashlib.md5(data).hexdigest()}
                    ]
                }

    def put_object(self, Key, Body, Metadata, IfNoneMatch, **kwargs):
        assert Key.startswith("keep/") and IfNoneMatch == "*"
        if self.fail and Key.endswith(self.fail):
            raise OSError("test failure")
        if Key in self.data:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 412}}, "PutObject")
        self.data[Key] = (Body.read(), Metadata)

    def head_object(self, Key, **kwargs):
        if Key not in self.data:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")
        data, meta = self.data[Key]
        return {
            "ETag": '"' + hashlib.md5(data).hexdigest() + '"',
            "ContentLength": len(data),
            "Metadata": meta,
        }

    def get_object(self, Key, Range=None, IfMatch=None, **kwargs):
        info = self.head_object(Key)
        body = self.data[Key][0]
        if Range:
            assert IfMatch == info["ETag"]
            self.ranges.append(Range)
            lo, hi = map(int, Range.removeprefix("bytes=").split("-"))
            assert 0 <= lo <= hi < len(body)
            info["ContentRange"] = f"bytes {lo}-{hi}/{len(body)}"
            body = body[lo : hi + 1]
        return {**info, "Body": io.BytesIO(body)}

    def download_fileobj(self, bucket, key, out, *, Config):
        assert bucket == "test" and not Config.use_threads
        assert Config.max_bandwidth == 12 * 1024**2
        assert key.startswith("keep/")
        self.downloads.append(key)
        data = self.data[key][0]
        if self.fail and key.endswith(self.fail):
            out.write(data[:4])
            raise OSError("connection lost")
        out.write(data)
