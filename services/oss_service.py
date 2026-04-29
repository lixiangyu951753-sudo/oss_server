import alibabacloud_oss_v2 as oss
from datetime import timedelta
from config import OSS_REGION, BUCKET_MAP, PREVIEW_URL_EXPIRES, DOWNLOAD_URL_EXPIRES

_client = None


def get_oss_client():
    global _client
    if _client is None:
        credentials_provider = oss.credentials.EnvironmentVariableCredentialsProvider()
        cfg = oss.config.load_default()
        cfg.credentials_provider = credentials_provider
        cfg.region = OSS_REGION
        _client = oss.Client(cfg)
    return _client


def upload_file(bucket_name: str, object_key: str, file_path: str) -> dict:
    client = get_oss_client()
    result = client.put_object_from_file(
        oss.PutObjectRequest(
            bucket=bucket_name,
            key=object_key,
        ),
        file_path,
    )
    return {
        'status_code': result.status_code,
        'etag': result.etag if hasattr(result, 'etag') else None,
        'request_id': result.request_id if hasattr(result, 'request_id') else None,
    }


def generate_presigned_get_url(bucket_name: str, object_key: str, expires: int = None) -> dict:
    client = get_oss_client()
    expire_seconds = expires or PREVIEW_URL_EXPIRES
    pre_result = client.presign(
        oss.GetObjectRequest(
            bucket=bucket_name,
            key=object_key,
        ),
        expires=timedelta(seconds=expire_seconds),
    )
    return {
        'url': pre_result.url,
        'expiration': pre_result.expiration,
    }


def head_object(bucket_name: str, object_key: str) -> dict:
    client = get_oss_client()
    result = client.head_object(
        oss.HeadObjectRequest(
            bucket=bucket_name,
            key=object_key,
        )
    )
    return {
        'status_code': result.status_code,
        'etag': result.etag if hasattr(result, 'etag') else None,
        'content_length': result.content_length if hasattr(result, 'content_length') else None,
        'content_type': result.content_type if hasattr(result, 'content_type') else None,
        'last_modified': result.last_modified if hasattr(result, 'last_modified') else None,
        'metadata': result.metadata if hasattr(result, 'metadata') else {},
    }


def get_bucket_name(bucket_type: str) -> str:
    return BUCKET_MAP.get(bucket_type, BUCKET_MAP['data'])
