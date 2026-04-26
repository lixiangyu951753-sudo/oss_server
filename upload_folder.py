# 上传文件夹到OSS

import alibabacloud_oss_v2 as oss
import os

BUCKET_NAME = 'nexus-crawl-data-dev'
REGION = 'cn-shenzhen'
OSS_FOLDER = 'temp/'

def get_oss_client():
    credentials_provider = oss.credentials.EnvironmentVariableCredentialsProvider()
    cfg = oss.config.load_default()
    cfg.credentials_provider = credentials_provider
    cfg.region = REGION
    return oss.Client(cfg)

def upload_folder_to_oss(local_folder, oss_prefix=''):
    success_files = []
    fail_files = []
    
    client = get_oss_client()
    
    files = []
    for root, dirs, filenames in os.walk(local_folder):
        for filename in filenames:
            local_path = os.path.join(root, filename)
            files.append(local_path)
    
    for local_path in files:
        rel_path = os.path.relpath(local_path, local_folder)
        oss_key = oss_prefix + rel_path.replace('\\', '/')
        
        try:
            result = client.put_object_from_file(
                oss.PutObjectRequest(
                    bucket=BUCKET_NAME,
                    key=oss_key
                ),
                local_path
            )
            
            if result.status_code == 200:
                success_files.append(rel_path)
            else:
                fail_files.append({'file': rel_path, 'error': f'status code: {result.status_code}'})
                
        except Exception as e:
            fail_files.append({'file': rel_path, 'error': str(e)})
    
    return success_files, fail_files

def upload_file_to_oss(file_path, oss_key):
    client = get_oss_client()
    
    try:
        result = client.put_object_from_file(
            oss.PutObjectRequest(
                bucket=BUCKET_NAME,
                key=oss_key
            ),
            file_path
        )
        
        if result.status_code == 200:
            return True, None
        else:
            return False, f'status code: {result.status_code}'
            
    except Exception as e:
        return False, str(e)

def main():
    local_folder = 'D:\\works\\crawl\\1688\\'
    
    if not os.path.exists(local_folder):
        print(f"错误: 文件夹不存在: {local_folder}")
        return
    
    if not os.path.isdir(local_folder):
        print(f"错误: 路径不是文件夹: {local_folder}")
        return
    
    oss_prefix = OSS_FOLDER
    
    print(f"\n开始上传...")
    print(f"本地文件夹: {local_folder}")
    print(f"OSS前缀: {oss_prefix}")
    print("-" * 50)
    
    upload_folder_to_oss(local_folder, oss_prefix)

if __name__ == "__main__":
    main()
