import os
import uuid
from datetime import datetime, timezone
from models.file_object import count_file_objects


def generate_file_code() -> str:
    now = datetime.now(timezone.utc)
    date_str = now.strftime('%Y%m%d')
    seq = count_file_objects() + 1
    seq_str = str(seq).zfill(6)
    return f'FILE_{date_str}_{seq_str}'


def generate_object_key(bucket_type: str, source: str, asset_type: str, original_filename: str) -> str:
    now = datetime.now(timezone.utc)
    date_path = now.strftime('%Y/%m/%d')
    upload_id = uuid.uuid4().hex[:8]
    ext = os.path.splitext(original_filename)[1] if original_filename else ''
    stored_filename = f'{uuid.uuid4().hex}{ext}'
    object_key = f'{asset_type}/{source}/{date_path}/upload_{upload_id}/{asset_type}/{stored_filename}'
    return object_key, stored_filename
