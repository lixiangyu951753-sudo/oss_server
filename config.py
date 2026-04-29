import os

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
MONGO_DB = os.getenv('MONGO_DB', 'file_service')

OSS_REGION = os.getenv('OSS_REGION', 'cn-shenzhen')
BUCKET_MAP = {
    'data': os.getenv('OSS_BUCKET_DATA', 'nexus-crawl-data-dev'),
    'asset': os.getenv('OSS_BUCKET_ASSET', 'nexus-crawl-asset-dev'),
}

PREVIEW_URL_EXPIRES = int(os.getenv('PREVIEW_URL_EXPIRES', '900'))
DOWNLOAD_URL_EXPIRES = int(os.getenv('DOWNLOAD_URL_EXPIRES', '900'))

MAX_CONTENT_LENGTH = 4 * 1024 * 1024 * 1024
