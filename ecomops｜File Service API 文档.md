# ecomops｜File Service API 文档

1. 模块定位

File Service 是 ecomops 的统一文件基础服务，负责文件上传、下载、预览、元数据管理、OSS objectKey 生成、阿里云 OSS 适配、归档、逻辑删除和文件操作日志。它不负责商品素材业务规则、AIGC 任务状态机、采集任务状态机，也不直接写 `pc_product_asset`。

固定调用链：

```text
apps/web
  -> apps/api file-gateway
    -> services/file-service
      -> Aliyun OSS
      -> PostgreSQL file_service / fs_*

```

第一版采用 **后端代理上传**，不做前端直传，不暴露 `uploadUrl`，不让前端生成或传入 `objectKey`。

---

## 2. HTTP 规范

ecomops 统一采用：

```text
GET  = 查询类请求
POST = 新增 / 修改 / 删除 / 状态变更 / 业务动作

```

不对外使用：

```text
PUT
PATCH
DELETE

```

删除、归档、刷新元数据等动作全部使用 `POST`。接口返回必须包含 `success / code / message / data`。

---

## 3. Base URL

### 3.1 BFF 对前端

推荐前端调用：

```text
http://localhost:3000/api/files

```

如果当前 BFF 没有全局 `/api` 前缀，则使用：

```text
http://localhost:3000/files

```

### 3.2 File Service 内部服务

```text
http://localhost:3200/files

```

容器内访问：

```text
http://file-service:3200/files

```
---

## 4. 统一响应结构

### 4.1 成功响应

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "操作成功",
  "data": {}
}

```

### 4.2 失败响应

```json
{
  "success": false,
  "code": "FILE_OBJECT_NOT_FOUND",
  "message": "文件不存在",
  "data": null
}

```

### 4.3 分页响应

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "查询成功",
  "data": {
    "items": [],
    "page": 1,
    "pageSize": 20,
    "total": 0
  }
}

```
---

# 5. API 清单

## 5.1 健康检查

### GET `/health`

说明：检查 File Service 是否正常运行。

请求：

```bash
curl.exe http://localhost:3200/health

```

成功响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "ok",
  "data": {
    "status": "ok"
  }
}

```
---

## 5.2 上传文件

### POST `/files/upload`

说明：后端代理上传文件到阿里云 OSS，并写入 `fs_file_object` 和 `fs_file_operation_log`。

请求类型：

```text
multipart/form-data

```

请求字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | File | 是 | 上传文件 |
| `bucketType` | string | 是 | `data` / `asset` |
| `source` | string | 是 | 文件来源，例如 `manual` / `aigc` / `collector` / `product_center` |
| `bizType` | string | 是 | 业务用途，例如 `manual_upload` / `product_asset` / `aigc_result` |
| `refType` | string | 是 | 关联对象类型，例如 `none` / `product` / `sku` / `aigc_task` |
| `refId` | string | 否 | 关联对象 ID；`refType != none` 时必填 |
| `assetType` | string | 是 | 文件用途，例如 `temp` / `main` / `detail` / `input` / `result` |

PowerShell 示例：

```powershell
curl.exe -X POST "http://localhost:3200/files/upload" `
  -F "file=@tmp/file-service-test.txt;type=text/plain" `
  -F "bucketType=data" `
  -F "source=manual" `
  -F "bizType=manual_upload" `
  -F "refType=none" `
  -F "assetType=temp"

```

成功响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "上传成功",
  "data": {
    "fileId": 1,
    "fileCode": "FILE_20260428_000001",
    "bucketName": "ecomops-data-dev",
    "objectKey": "temp/manual/2026/04/28/upload_xxx/temp/xxx.txt",
    "previewUrl": "https://..."
  }
}

```

规则：

```text
1. objectKey 只能由 services/file-service 生成。
2. 前端不得传 objectKey。
3. 前端不得拿 uploadUrl。
4. apps/api 不调用 ali-oss SDK。
5. 真正上传 OSS 的代码只允许在 services/file-service。

```
---

## 5.3 查询文件列表

### GET `/files`

说明：分页查询文件元数据。

查询参数：

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `page` | number | 否 | 页码，默认 1 |
| `pageSize` | number | 否 | 每页数量，默认 10 / 20，按实际实现 |
| `bucketType` | string | 否 | `data` / `asset` |
| `source` | string | 否 | 文件来源 |
| `bizType` | string | 否 | 业务用途 |
| `refType` | string | 否 | 关联对象类型 |
| `refId` | string | 否 | 关联对象 ID |
| `assetType` | string | 否 | 文件用途 |
| `status` | string | 否 | `active` / `archived` / `deleted` |
| `keyword` | string | 否 | 文件名或编码关键词 |

请求示例：

```bash
curl.exe "http://localhost:3200/files?page=1&pageSize=10"

```

响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "查询成功",
  "data": {
    "items": [
      {
        "id": 1,
        "fileCode": "FILE_20260428_000001",
        "bucketType": "data",
        "bucketName": "ecomops-data-dev",
        "objectKey": "temp/manual/2026/04/28/upload_xxx/temp/xxx.txt",
        "source": "manual",
        "bizType": "manual_upload",
        "refType": "none",
        "assetType": "temp",
        "mimeType": "text/plain",
        "sizeBytes": 18,
        "status": "active",
        "createdAt": "2026-04-28T00:00:00.000Z"
      }
    ],
    "page": 1,
    "pageSize": 10,
    "total": 1
  }
}

```
---

## 5.4 查询文件详情

### GET `/files/detail?id=`

说明：按文件 ID 查询文件详情。

请求示例：

```bash
curl.exe "http://localhost:3200/files/detail?id=1"

```

响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "查询成功",
  "data": {
    "id": 1,
    "fileCode": "FILE_20260428_000001",
    "bucketType": "data",
    "bucketName": "ecomops-data-dev",
    "objectKey": "temp/manual/2026/04/28/upload_xxx/temp/xxx.txt",
    "source": "manual",
    "bizType": "manual_upload",
    "refType": "none",
    "refId": null,
    "assetType": "temp",
    "originalFilename": "file-service-test.txt",
    "storedFilename": "xxx.txt",
    "fileExt": "txt",
    "mimeType": "text/plain",
    "sizeBytes": 18,
    "sha256": null,
    "etag": "xxx",
    "visibility": "private",
    "status": "active",
    "metadataJson": {},
    "createdAt": "2026-04-28T00:00:00.000Z",
    "updatedAt": "2026-04-28T00:00:00.000Z"
  }
}

```
---

## 5.5 获取预览 URL

### GET `/files/preview-url?id=`

说明：生成短期预览 URL，并写入 `GET_PREVIEW_URL` 操作日志。

请求示例：

```bash
curl.exe "http://localhost:3200/files/preview-url?id=1"

```

响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "获取预览链接成功",
  "data": {
    "url": "https://...",
    "expiresAt": "2026-04-28T00:15:00.000Z"
  }
}

```

规则：

```text
1. deleted 文件不能预览。
2. archived 文件默认不允许普通预览，按后端规则处理。
3. 签名失败返回 FILE_OSS_PREVIEW_SIGN_FAILED。

```
---

## 5.6 获取下载 URL

### GET `/files/download-url?id=`

说明：生成短期下载 URL，并写入 `GET_DOWNLOAD_URL` 操作日志。

请求示例：

```bash
curl.exe "http://localhost:3200/files/download-url?id=1"

```

响应示例：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "获取下载链接成功",
  "data": {
    "url": "https://...",
    "expiresAt": "2026-04-28T00:15:00.000Z"
  }
}

```

规则：

```text
1. deleted 文件不能下载。
2. archived 文件第一版默认不能下载。
3. 签名失败返回 FILE_OSS_DOWNLOAD_SIGN_FAILED。

```
---

## 5.7 归档文件

### POST `/files/archive`

说明：将文件状态改为 `archived`，只做状态变更，不移动 OSS 文件，不物理删除。

请求体：

```json
{
  "id": 1,
  "reason": "测试归档"
}

```

请求示例：

```powershell
curl.exe -X POST "http://localhost:3200/files/archive" `
  -H "Content-Type: application/json" `
  -d "{\"id\":1,\"reason\":\"测试归档\"}"

```

成功响应：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "归档成功",
  "data": {
    "id": 1,
    "status": "archived"
  }
}

```

规则：

```text
1. 文件必须存在。
2. deleted 文件不能归档。
3. 重复归档建议幂等处理。
4. 必须写 fs_file_operation_log。

```
---

## 5.8 逻辑删除文件

### POST `/files/delete`

说明：逻辑删除文件，设置 `status = deleted` 和 `is_deleted = true`。第一版不调用 OSS 物理删除。

请求体：

```json
{
  "id": 1,
  "reason": "测试删除"
}

```

请求示例：

```powershell
curl.exe -X POST "http://localhost:3200/files/delete" `
  -H "Content-Type: application/json" `
  -d "{\"id\":1,\"reason\":\"测试删除\"}"

```

成功响应：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "删除成功",
  "data": {
    "id": 1,
    "status": "deleted"
  }
}

```

规则：

```text
1. 第一版只做逻辑删除。
2. 不调用 OSS deleteObject。
3. deleted 文件不能预览和下载。
4. 必须写 fs_file_operation_log。

```
---

## 5.9 刷新文件元数据

### POST `/files/refresh-metadata`

说明：调用 OSS `headObject` 刷新文件大小、ETag、MIME、metadata 等信息。

请求体：

```json
{
  "id": 1
}

```

请求示例：

```powershell
curl.exe -X POST "http://localhost:3200/files/refresh-metadata" `
  -H "Content-Type: application/json" `
  -d "{\"id\":1}"

```

成功响应：

```json
{
  "success": true,
  "code": "SUCCESS",
  "message": "刷新元数据成功",
  "data": {
    "id": 1,
    "etag": "xxx",
    "sizeBytes": 18,
    "mimeType": "text/plain"
  }
}

```
---

# 6. 枚举定义

## 6.1 FileBucketType

```text
data
asset

```

## 6.2 FileStatus

```text
active
archived
deleted

```

## 6.3 FileVisibility

```text
private
public

```

## 6.4 FileSource

```text
1688
taobao
tmall
pdd
jd
amazon
shopify
manual
supplier
aigc
product_center
collector

```

## 6.5 FileBizType

```text
product_asset
collector_raw
collector_asset
collector_log
collector_failed
aigc_input
aigc_result
aigc_selected
aigc_log
aigc_context
manual_upload
export
temp

```

## 6.6 FileRefType

```text
product
spu
sku
collector_job
collector_item
aigc_task
aigc_result
manual
none

```

## 6.7 FileAssetType

```text
main
gallery
detail
white_bg
scene
size
sku
video
raw
input
result
selected
request
response
prompt
context
log
failed
export
temp

```

## 6.8 FileOperationCode

```text
UPLOAD_FILE
GET_PREVIEW_URL
GET_DOWNLOAD_URL
ARCHIVE_FILE
DELETE_FILE
REFRESH_METADATA

```
---

# 7. 数据表说明

第一版只使用两张表：

```text
fs_file_object
fs_file_operation_log

```

不创建：

```text
fs_upload_session

```

因为第一版不做签名直传和上传会话。

## 7.1 fs\_file\_object

字段：

```text
id
file_code
bucket_type
bucket_name
object_key
source
biz_type
ref_type
ref_id
asset_type
original_filename
stored_filename
file_ext
mime_type
size_bytes
sha256
etag
visibility
status
metadata_json
created_by
updated_by
created_at
updated_at
is_deleted

```

## 7.2 fs\_file\_operation\_log

字段：

```text
id
file_id
operation_code
bucket_name
object_key
action
operator
request_ip
user_agent
detail_json
created_at

```
---

# 8. 错误码

| 错误码 | 说明 |
| --- | --- |
| `FILE_OBJECT_NOT_FOUND` | 文件对象不存在 |
| `FILE_OBJECT_KEY_INVALID` | objectKey 非法 |
| `FILE_BUCKET_TYPE_INVALID` | bucketType 非法 |
| `FILE_SOURCE_INVALID` | source 非法 |
| `FILE_BIZ_TYPE_INVALID` | bizType 非法 |
| `FILE_REF_TYPE_INVALID` | refType 非法 |
| `FILE_REF_ID_REQUIRED` | refType 不为 none 时 refId 为空 |
| `FILE_ASSET_TYPE_INVALID` | assetType 非法 |
| `FILE_MIME_TYPE_NOT_ALLOWED` | MIME 类型不允许 |
| `FILE_SIZE_EXCEEDED` | 文件超过大小限制 |
| `FILE_UPLOAD_EMPTY` | 空文件 |
| `FILE_UPLOAD_FAILED` | 文件上传失败 |
| `FILE_OSS_UPLOAD_FAILED` | OSS 上传失败 |
| `FILE_OSS_OBJECT_NOT_FOUND` | OSS 对象不存在 |
| `FILE_OSS_DOWNLOAD_SIGN_FAILED` | 下载签名失败 |
| `FILE_OSS_PREVIEW_SIGN_FAILED` | 预览签名失败 |
| `FILE_ARCHIVED_CANNOT_DOWNLOAD` | 归档文件不可下载 |
| `FILE_DELETED_CANNOT_DOWNLOAD` | 已删除文件不可下载 |
| `FILE_DELETE_FORBIDDEN` | 文件不允许删除 |
| `FILE_ARCHIVE_FORBIDDEN` | 文件不允许归档 |
| `FILE_METADATA_REFRESH_FAILED` | 元数据刷新失败 |
| `FILE_OPERATION_LOG_FAILED` | 操作日志写入失败 |

---

# 9. BFF 转发约束

`apps/api file-gateway` 只允许做：

```text
1. 接收前端 /files 请求
2. 接收 multipart/form-data
3. 转发文件流到 services/file-service
4. 调用 FileServiceClient
5. 统一响应
6. 错误码透传
7. Swagger 文档

```

禁止：

```text
1. 不调用 ali-oss SDK
2. 不生成 objectKey
3. 不写 fs_* 表
4. 不实现文件业务规则
5. 不保存上传文件到本地作为业务结果
6. 不把 OSS 密钥放入 apps/api 或前端配置

```
---

# 10. 前端约束

前端只调用 `apps/api`，不直接调用 OSS，也不直接调用 `services/file-service`。

前端禁止：

```text
1. 获取 uploadUrl
2. 直连 Aliyun OSS
3. 持有 OSS AccessKey / Secret
4. 生成 objectKey
5. 传完整 objectKey
6. 输入 objectKey
7. 暴露 OSS endpoint / bucket / secret

```

前端测试页：

```text
apps/web/src/views/file-center/FileUploadTest.vue

```

建议测试入口：

```text
http://localhost:5173/file-center/test

```
---

# 11. 测试顺序

## 11.1 直测 File Service

```powershell
curl.exe -X POST "http://localhost:3200/files/upload" `
  -F "file=@tmp/file-service-test.txt;type=text/plain" `
  -F "bucketType=data" `
  -F "source=manual" `
  -F "bizType=manual_upload" `
  -F "refType=none" `
  -F "assetType=temp"

```

## 11.2 测 BFF

```powershell
curl.exe -X POST "http://localhost:3000/api/files/upload" `
  -F "file=@tmp/file-service-test.txt;type=text/plain" `
  -F "bucketType=data" `
  -F "source=manual" `
  -F "bizType=manual_upload" `
  -F "refType=none" `
  -F "assetType=temp"

```

## 11.3 查数据库

```powershell
docker exec -it ecomops-postgres-file-service psql -U file_service -d file_service -c "select id, file_code, bucket_type, bucket_name, object_key, source, biz_type, ref_type, asset_type, status, is_deleted from fs_file_object order by id desc limit 5;"

```
```powershell
docker exec -it ecomops-postgres-file-service psql -U file_service -d file_service -c "select id, file_id, operation_code, action, bucket_name, object_key, created_at from fs_file_operation_log order by id desc limit 10;"

```
---

# 12. 当前验收标准

File Service API 第一版通过标准：

```text
1. POST /files/upload 成功
2. 阿里云 OSS 能看到对象
3. fs_file_object 有记录
4. fs_file_operation_log 有 UPLOAD_FILE
5. GET /files 正常
6. GET /files/detail?id= 正常
7. GET /files/preview-url?id= 正常
8. GET /files/download-url?id= 正常
9. POST /files/archive 正常
10. POST /files/delete 正常
11. POST /files/refresh-metadata 正常
12. BFF /api/files/upload 能转发成功
13. 前端 /file-center/test 能完整走通
14. Web 不直连 OSS、不拿 uploadUrl、不生成 objectKey

```

这份就是当前 File Service API 文档的可用版本。