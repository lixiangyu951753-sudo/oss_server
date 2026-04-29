from datetime import datetime, timezone
from models.database import get_operation_log_collection


def create_operation_log(data: dict) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        'file_id': data['file_id'],
        'operation_code': data['operation_code'],
        'bucket_name': data.get('bucket_name'),
        'object_key': data.get('object_key'),
        'action': data.get('action'),
        'operator': data.get('operator'),
        'request_ip': data.get('request_ip'),
        'user_agent': data.get('user_agent'),
        'detail_json': data.get('detail_json', {}),
        'created_at': now,
    }
    col = get_operation_log_collection()
    result = col.insert_one(doc)
    doc['_id'] = result.inserted_id
    return doc
