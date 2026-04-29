VALID_BUCKET_TYPES = {'data', 'asset'}
VALID_SOURCES = {
    '1688', 'taobao', 'tmall', 'pdd', 'jd', 'amazon',
    'shopify', 'manual', 'supplier', 'aigc', 'product_center', 'collector',
}
VALID_BIZ_TYPES = {
    'product_asset', 'collector_raw', 'collector_asset', 'collector_log',
    'collector_failed', 'aigc_input', 'aigc_result', 'aigc_selected',
    'aigc_log', 'aigc_context', 'manual_upload', 'export', 'temp',
}
VALID_REF_TYPES = {
    'product', 'spu', 'sku', 'collector_job', 'collector_item',
    'aigc_task', 'aigc_result', 'manual', 'none',
}
VALID_ASSET_TYPES = {
    'main', 'gallery', 'detail', 'white_bg', 'scene', 'size', 'sku',
    'video', 'raw', 'input', 'result', 'selected', 'request', 'response',
    'prompt', 'context', 'log', 'failed', 'export', 'temp',
}
VALID_STATUSES = {'active', 'archived', 'deleted'}


def validate_upload_params(data: dict) -> tuple:
    errors = []

    bucket_type = data.get('bucketType', '')
    if bucket_type not in VALID_BUCKET_TYPES:
        errors.append(('FILE_BUCKET_TYPE_INVALID', f'bucketType非法，可选值: {VALID_BUCKET_TYPES}'))

    source = data.get('source', '')
    if source not in VALID_SOURCES:
        errors.append(('FILE_SOURCE_INVALID', f'source非法，可选值: {VALID_SOURCES}'))

    biz_type = data.get('bizType', '')
    if biz_type not in VALID_BIZ_TYPES:
        errors.append(('FILE_BIZ_TYPE_INVALID', f'bizType非法，可选值: {VALID_BIZ_TYPES}'))

    ref_type = data.get('refType', '')
    if ref_type not in VALID_REF_TYPES:
        errors.append(('FILE_REF_TYPE_INVALID', f'refType非法，可选值: {VALID_REF_TYPES}'))

    if ref_type != 'none' and not data.get('refId'):
        errors.append(('FILE_REF_ID_REQUIRED', 'refType不为none时refId为空'))

    asset_type = data.get('assetType', '')
    if asset_type not in VALID_ASSET_TYPES:
        errors.append(('FILE_ASSET_TYPE_INVALID', f'assetType非法，可选值: {VALID_ASSET_TYPES}'))

    return errors
