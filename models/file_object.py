from datetime import datetime, timezone
from models.database import get_file_object_collection


def create_file_object(data: dict) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        'file_code': data['file_code'],
        'bucket_type': data['bucket_type'],
        'bucket_name': data['bucket_name'],
        'object_key': data['object_key'],
        'source': data['source'],
        'biz_type': data['biz_type'],
        'ref_type': data['ref_type'],
        'ref_id': data.get('ref_id'),
        'asset_type': data['asset_type'],
        'original_filename': data.get('original_filename'),
        'stored_filename': data.get('stored_filename'),
        'file_ext': data.get('file_ext'),
        'mime_type': data.get('mime_type'),
        'size_bytes': data.get('size_bytes', 0),
        'sha256': data.get('sha256'),
        'etag': data.get('etag'),
        'visibility': data.get('visibility', 'private'),
        'status': 'active',
        'metadata_json': data.get('metadata_json', {}),
        'created_by': data.get('created_by'),
        'updated_by': data.get('updated_by'),
        'created_at': now,
        'updated_at': now,
        'is_deleted': False,
    }
    col = get_file_object_collection()
    result = col.insert_one(doc)
    doc['_id'] = result.inserted_id
    return doc


def find_file_object_by_id(file_id) -> dict | None:
    from bson import ObjectId
    col = get_file_object_collection()
    return col.find_one({'_id': ObjectId(file_id), 'is_deleted': False})


def find_file_objects(filters: dict, page: int = 1, page_size: int = 10) -> dict:
    col = get_file_object_collection()
    query = {'is_deleted': False}
    for key in ['bucket_type', 'source', 'biz_type', 'ref_type', 'ref_id', 'asset_type', 'status']:
        if key in filters and filters[key] is not None:
            query[key] = filters[key]
    if 'keyword' in filters and filters['keyword']:
        query['$or'] = [
            {'original_filename': {'$regex': filters['keyword'], '$options': 'i'}},
            {'file_code': {'$regex': filters['keyword'], '$options': 'i'}},
        ]

    total = col.count_documents(query)
    skip = (page - 1) * page_size
    cursor = col.find(query).sort('created_at', -1).skip(skip).limit(page_size)
    items = []
    for doc in cursor:
        doc['id'] = str(doc.pop('_id'))
        items.append(doc)

    return {
        'items': items,
        'page': page,
        'pageSize': page_size,
        'total': total,
    }


def update_file_object(file_id, update_data: dict) -> dict | None:
    from bson import ObjectId
    col = get_file_object_collection()
    update_data['updated_at'] = datetime.now(timezone.utc)
    result = col.find_one_and_update(
        {'_id': ObjectId(file_id), 'is_deleted': False},
        {'$set': update_data},
        return_document=True,
    )
    if result:
        result['id'] = str(result.pop('_id'))
    return result


def count_file_objects() -> int:
    col = get_file_object_collection()
    return col.count_documents({})
