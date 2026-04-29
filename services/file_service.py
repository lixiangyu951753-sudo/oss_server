import os
import tempfile
import shutil
import mimetypes
from datetime import datetime, timezone

from models.file_object import create_file_object, find_file_object_by_id, find_file_objects, update_file_object
from models.operation_log import create_operation_log
from services.oss_service import upload_file, generate_presigned_get_url, head_object, get_bucket_name
from utils.object_key import generate_file_code, generate_object_key
from config import PREVIEW_URL_EXPIRES, DOWNLOAD_URL_EXPIRES


def upload_single_file(file_storage, bucket_type: str, source: str, biz_type: str,
                       ref_type: str, ref_id: str, asset_type: str) -> dict:
    original_filename = file_storage.filename
    bucket_name = get_bucket_name(bucket_type)
    object_key, stored_filename = generate_object_key(bucket_type, source, asset_type, original_filename)
    file_code = generate_file_code()

    temp_dir = tempfile.mkdtemp()
    temp_file = os.path.join(temp_dir, original_filename)
    try:
        file_storage.save(temp_file)
        file_size = os.path.getsize(temp_file)
        mime_type = mimetypes.guess_type(original_filename)[0] or 'application/octet-stream'
        file_ext = os.path.splitext(original_filename)[1].lstrip('.')

        oss_result = upload_file(bucket_name, object_key, temp_file)
        if oss_result['status_code'] != 200:
            raise Exception(f"OSS上传失败: status_code={oss_result['status_code']}")

        file_doc = create_file_object({
            'file_code': file_code,
            'bucket_type': bucket_type,
            'bucket_name': bucket_name,
            'object_key': object_key,
            'source': source,
            'biz_type': biz_type,
            'ref_type': ref_type,
            'ref_id': ref_id if ref_type != 'none' else None,
            'asset_type': asset_type,
            'original_filename': original_filename,
            'stored_filename': stored_filename,
            'file_ext': file_ext,
            'mime_type': mime_type,
            'size_bytes': file_size,
            'etag': oss_result.get('etag'),
        })

        file_id = str(file_doc['_id'])
        create_operation_log({
            'file_id': file_id,
            'operation_code': 'UPLOAD_FILE',
            'bucket_name': bucket_name,
            'object_key': object_key,
            'action': 'upload',
            'detail_json': {'original_filename': original_filename, 'size_bytes': file_size},
        })

        return {
            'fileId': file_id,
            'fileCode': file_code,
            'bucketName': bucket_name,
            'objectKey': object_key,
        }
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def upload_folder_by_path(local_folder: str, bucket_type: str, source: str, biz_type: str,
                          ref_type: str, ref_id: str, asset_type: str, oss_prefix: str = '') -> dict:
    bucket_name = get_bucket_name(bucket_type)
    success_files = []
    fail_files = []

    for root, dirs, filenames in os.walk(local_folder):
        for filename in filenames:
            local_path = os.path.join(root, filename)
            rel_path = os.path.relpath(local_path, local_folder)
            object_key = oss_prefix + rel_path.replace('\\', '/') if oss_prefix else \
                generate_object_key(bucket_type, source, asset_type, filename)[0]

            try:
                oss_result = upload_file(bucket_name, object_key, local_path)
                if oss_result['status_code'] == 200:
                    file_code = generate_file_code()
                    file_size = os.path.getsize(local_path)
                    mime_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
                    file_ext = os.path.splitext(filename)[1].lstrip('.')

                    file_doc = create_file_object({
                        'file_code': file_code,
                        'bucket_type': bucket_type,
                        'bucket_name': bucket_name,
                        'object_key': object_key,
                        'source': source,
                        'biz_type': biz_type,
                        'ref_type': ref_type,
                        'ref_id': ref_id if ref_type != 'none' else None,
                        'asset_type': asset_type,
                        'original_filename': filename,
                        'stored_filename': os.path.basename(object_key),
                        'file_ext': file_ext,
                        'mime_type': mime_type,
                        'size_bytes': file_size,
                        'etag': oss_result.get('etag'),
                    })

                    file_id = str(file_doc['_id'])
                    create_operation_log({
                        'file_id': file_id,
                        'operation_code': 'UPLOAD_FILE',
                        'bucket_name': bucket_name,
                        'object_key': object_key,
                        'action': 'upload',
                        'detail_json': {'original_filename': filename, 'size_bytes': file_size},
                    })

                    success_files.append({'fileId': file_id, 'fileCode': file_code, 'objectKey': object_key})
                else:
                    fail_files.append({'file': rel_path, 'error': f'status code: {oss_result["status_code"]}'})
            except Exception as e:
                fail_files.append({'file': rel_path, 'error': str(e)})

    return {
        'successCount': len(success_files),
        'failCount': len(fail_files),
        'successFiles': success_files,
        'failFiles': fail_files,
    }


def get_file_list(filters: dict, page: int = 1, page_size: int = 10) -> dict:
    return find_file_objects(filters, page, page_size)


def get_file_detail(file_id: str) -> dict | None:
    doc = find_file_object_by_id(file_id)
    if doc:
        doc['id'] = str(doc.pop('_id'))
    return doc


def get_preview_url(file_id: str, request_info: dict = None) -> dict:
    doc = find_file_object_by_id(file_id)
    if not doc:
        return None

    if doc['status'] == 'deleted':
        raise ValueError('FILE_DELETED_CANNOT_DOWNLOAD')
    if doc['status'] == 'archived':
        raise ValueError('FILE_ARCHIVED_CANNOT_DOWNLOAD')

    try:
        result = generate_presigned_get_url(doc['bucket_name'], doc['object_key'], PREVIEW_URL_EXPIRES)
    except Exception:
        raise ValueError('FILE_OSS_PREVIEW_SIGN_FAILED')

    create_operation_log({
        'file_id': file_id,
        'operation_code': 'GET_PREVIEW_URL',
        'bucket_name': doc['bucket_name'],
        'object_key': doc['object_key'],
        'action': 'get_preview_url',
        'request_ip': request_info.get('request_ip') if request_info else None,
        'user_agent': request_info.get('user_agent') if request_info else None,
    })

    return {
        'url': result['url'],
        'expiresAt': result['expiration'].strftime('%Y-%m-%dT%H:%M:%S.000Z') if result['expiration'] else None,
    }


def get_download_url(file_id: str, request_info: dict = None) -> dict:
    doc = find_file_object_by_id(file_id)
    if not doc:
        return None

    if doc['status'] == 'deleted':
        raise ValueError('FILE_DELETED_CANNOT_DOWNLOAD')
    if doc['status'] == 'archived':
        raise ValueError('FILE_ARCHIVED_CANNOT_DOWNLOAD')

    try:
        result = generate_presigned_get_url(doc['bucket_name'], doc['object_key'], DOWNLOAD_URL_EXPIRES)
    except Exception:
        raise ValueError('FILE_OSS_DOWNLOAD_SIGN_FAILED')

    create_operation_log({
        'file_id': file_id,
        'operation_code': 'GET_DOWNLOAD_URL',
        'bucket_name': doc['bucket_name'],
        'object_key': doc['object_key'],
        'action': 'get_download_url',
        'request_ip': request_info.get('request_ip') if request_info else None,
        'user_agent': request_info.get('user_agent') if request_info else None,
    })

    return {
        'url': result['url'],
        'expiresAt': result['expiration'].strftime('%Y-%m-%dT%H:%M:%S.000Z') if result['expiration'] else None,
    }


def archive_file(file_id: str, reason: str = '') -> dict:
    doc = find_file_object_by_id(file_id)
    if not doc:
        return None

    if doc['status'] == 'deleted':
        raise ValueError('FILE_ARCHIVE_FORBIDDEN')

    updated = update_file_object(file_id, {'status': 'archived'})

    create_operation_log({
        'file_id': file_id,
        'operation_code': 'ARCHIVE_FILE',
        'bucket_name': doc['bucket_name'],
        'object_key': doc['object_key'],
        'action': 'archive',
        'detail_json': {'reason': reason},
    })

    return {'id': file_id, 'status': 'archived'}


def delete_file(file_id: str, reason: str = '') -> dict:
    doc = find_file_object_by_id(file_id)
    if not doc:
        return None

    updated = update_file_object(file_id, {'status': 'deleted', 'is_deleted': True})

    create_operation_log({
        'file_id': file_id,
        'operation_code': 'DELETE_FILE',
        'bucket_name': doc['bucket_name'],
        'object_key': doc['object_key'],
        'action': 'delete',
        'detail_json': {'reason': reason},
    })

    return {'id': file_id, 'status': 'deleted'}


def refresh_metadata(file_id: str) -> dict:
    doc = find_file_object_by_id(file_id)
    if not doc:
        return None

    try:
        head_result = head_object(doc['bucket_name'], doc['object_key'])
    except Exception:
        raise ValueError('FILE_METADATA_REFRESH_FAILED')

    update_data = {
        'etag': head_result.get('etag'),
        'size_bytes': head_result.get('content_length'),
        'mime_type': head_result.get('content_type'),
    }
    if head_result.get('metadata'):
        update_data['metadata_json'] = head_result['metadata']

    update_file_object(file_id, update_data)

    create_operation_log({
        'file_id': file_id,
        'operation_code': 'REFRESH_METADATA',
        'bucket_name': doc['bucket_name'],
        'object_key': doc['object_key'],
        'action': 'refresh_metadata',
    })

    return {
        'id': file_id,
        'etag': head_result.get('etag'),
        'sizeBytes': head_result.get('content_length'),
        'mimeType': head_result.get('content_type'),
    }
