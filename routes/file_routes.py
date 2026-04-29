import os
from flask import Blueprint, request

from services.file_service import (
    upload_single_file, upload_folder_by_path,
    get_file_list, get_file_detail,
    get_preview_url, get_download_url,
    archive_file, delete_file, refresh_metadata,
)
from utils.response import success_response, error_response
from utils.validators import validate_upload_params

file_bp = Blueprint('file', __name__)


@file_bp.route('/health', methods=['GET'])
def health():
    return success_response(data={'status': 'ok'}, message='ok')


@file_bp.route('/files/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return error_response('缺少文件', 'FILE_UPLOAD_EMPTY', 400)

    file = request.files['file']
    if file.filename == '':
        return error_response('未选择文件', 'FILE_UPLOAD_EMPTY', 400)

    params = {
        'bucketType': request.form.get('bucketType', ''),
        'source': request.form.get('source', ''),
        'bizType': request.form.get('bizType', ''),
        'refType': request.form.get('refType', ''),
        'refId': request.form.get('refId', ''),
        'assetType': request.form.get('assetType', ''),
    }

    errors = validate_upload_params(params)
    if errors:
        return error_response(errors[0][1], errors[0][0], 400)

    try:
        result = upload_single_file(
            file_storage=file,
            bucket_type=params['bucketType'],
            source=params['source'],
            biz_type=params['bizType'],
            ref_type=params['refType'],
            ref_id=params.get('refId'),
            asset_type=params['assetType'],
        )
        return success_response(data=result, message='上传成功')
    except Exception as e:
        return error_response(f'上传失败: {str(e)}', 'FILE_UPLOAD_FAILED', 500)


@file_bp.route('/files/upload-folder', methods=['POST'])
def upload_folder():
    data = request.get_json()
    if not data or 'folder_path' not in data:
        return error_response('缺少参数: folder_path', 'FILE_UPLOAD_EMPTY', 400)

    local_folder = data['folder_path']
    if not os.path.exists(local_folder):
        return error_response(f'文件夹不存在: {local_folder}', 'FILE_OBJECT_NOT_FOUND', 404)
    if not os.path.isdir(local_folder):
        return error_response(f'路径不是文件夹: {local_folder}', 'FILE_OBJECT_NOT_FOUND', 400)

    params = {
        'bucketType': data.get('bucketType', 'data'),
        'source': data.get('source', 'manual'),
        'bizType': data.get('bizType', 'manual_upload'),
        'refType': data.get('refType', 'none'),
        'refId': data.get('refId'),
        'assetType': data.get('assetType', 'temp'),
    }
    oss_prefix = data.get('oss_prefix', '')

    errors = validate_upload_params(params)
    if errors:
        return error_response(errors[0][1], errors[0][0], 400)

    try:
        result = upload_folder_by_path(
            local_folder=local_folder,
            bucket_type=params['bucketType'],
            source=params['source'],
            biz_type=params['bizType'],
            ref_type=params['refType'],
            ref_id=params.get('refId'),
            asset_type=params['assetType'],
            oss_prefix=oss_prefix,
        )
        return success_response(data=result, message='上传完成')
    except Exception as e:
        return error_response(f'上传失败: {str(e)}', 'FILE_UPLOAD_FAILED', 500)


@file_bp.route('/files', methods=['GET'])
def list_files():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('pageSize', 10, type=int)

    filters = {}
    for key in ['bucketType', 'source', 'bizType', 'refType', 'refId', 'assetType', 'status', 'keyword']:
        val = request.args.get(key)
        if val:
            filters[key] = val

    try:
        result = get_file_list(filters, page, page_size)
        return success_response(data=result, message='查询成功')
    except Exception as e:
        return error_response(f'查询失败: {str(e)}', 'ERROR', 500)


@file_bp.route('/files/detail', methods=['GET'])
def file_detail():
    file_id = request.args.get('id')
    if not file_id:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    result = get_file_detail(file_id)
    if not result:
        return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)

    return success_response(data=result, message='查询成功')


@file_bp.route('/files/preview-url', methods=['GET'])
def preview_url():
    file_id = request.args.get('id')
    if not file_id:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    request_info = {
        'request_ip': request.remote_addr,
        'user_agent': request.headers.get('User-Agent'),
    }

    try:
        result = get_preview_url(file_id, request_info)
        if result is None:
            return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)
        return success_response(data=result, message='获取预览链接成功')
    except ValueError as e:
        return error_response(str(e), str(e), 400)
    except Exception as e:
        return error_response(f'获取预览链接失败: {str(e)}', 'FILE_OSS_PREVIEW_SIGN_FAILED', 500)


@file_bp.route('/files/download-url', methods=['GET'])
def download_url():
    file_id = request.args.get('id')
    if not file_id:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    request_info = {
        'request_ip': request.remote_addr,
        'user_agent': request.headers.get('User-Agent'),
    }

    try:
        result = get_download_url(file_id, request_info)
        if result is None:
            return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)
        return success_response(data=result, message='获取下载链接成功')
    except ValueError as e:
        return error_response(str(e), str(e), 400)
    except Exception as e:
        return error_response(f'获取下载链接失败: {str(e)}', 'FILE_OSS_DOWNLOAD_SIGN_FAILED', 500)


@file_bp.route('/files/archive', methods=['POST'])
def archive():
    data = request.get_json()
    if not data or 'id' not in data:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    try:
        result = archive_file(data['id'], data.get('reason', ''))
        if result is None:
            return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)
        return success_response(data=result, message='归档成功')
    except ValueError as e:
        return error_response(str(e), str(e), 400)
    except Exception as e:
        return error_response(f'归档失败: {str(e)}', 'ERROR', 500)


@file_bp.route('/files/delete', methods=['POST'])
def delete():
    data = request.get_json()
    if not data or 'id' not in data:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    try:
        result = delete_file(data['id'], data.get('reason', ''))
        if result is None:
            return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)
        return success_response(data=result, message='删除成功')
    except ValueError as e:
        return error_response(str(e), str(e), 400)
    except Exception as e:
        return error_response(f'删除失败: {str(e)}', 'ERROR', 500)


@file_bp.route('/files/refresh-metadata', methods=['POST'])
def refresh_meta():
    data = request.get_json()
    if not data or 'id' not in data:
        return error_response('缺少参数: id', 'FILE_OBJECT_NOT_FOUND', 400)

    try:
        result = refresh_metadata(data['id'])
        if result is None:
            return error_response('文件不存在', 'FILE_OBJECT_NOT_FOUND', 404)
        return success_response(data=result, message='刷新元数据成功')
    except ValueError as e:
        return error_response(str(e), str(e), 400)
    except Exception as e:
        return error_response(f'刷新元数据失败: {str(e)}', 'FILE_METADATA_REFRESH_FAILED', 500)
