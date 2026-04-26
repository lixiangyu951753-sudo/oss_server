from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
import os
import tempfile
import shutil
from upload_folder import upload_folder_to_oss, upload_file_to_oss, OSS_FOLDER

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024 * 1024

ALLOWED_EXTENSIONS = {'*'}

def allowed_file(filename):
    return True

@app.route('/api/upload/folder', methods=['POST'])
def upload_folder_by_path():
    data = request.get_json()
    
    if not data or 'folder_path' not in data:
        return jsonify({
            'code': 400,
            'message': '缺少参数: folder_path',
            'data': None
        }), 400
    
    local_folder = data['folder_path']
    oss_prefix = data.get('oss_prefix', OSS_FOLDER)
    
    if not oss_prefix.endswith('/'):
        oss_prefix += '/'
    
    if not os.path.exists(local_folder):
        return jsonify({
            'code': 404,
            'message': f'文件夹不存在: {local_folder}',
            'data': None
        }), 404
    
    if not os.path.isdir(local_folder):
        return jsonify({
            'code': 400,
            'message': f'路径不是文件夹: {local_folder}',
            'data': None
        }), 400
    
    success_files, fail_files = upload_folder_to_oss(local_folder, oss_prefix)
    
    return jsonify({
        'code': 200,
        'message': '上传完成',
        'data': {
            'success_count': len(success_files),
            'fail_count': len(fail_files),
            'success_files': success_files,
            'fail_files': fail_files
        }
    })

@app.route('/api/upload/files', methods=['POST'])
def upload_files():
    if 'files' not in request.files:
        return jsonify({
            'code': 400,
            'message': '缺少文件',
            'data': None
        }), 400
    
    files = request.files.getlist('files')
    oss_prefix = request.form.get('oss_prefix', OSS_FOLDER)
    
    if not oss_prefix.endswith('/'):
        oss_prefix += '/'
    
    if not files or files[0].filename == '':
        return jsonify({
            'code': 400,
            'message': '未选择文件',
            'data': None
        }), 400
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        for file in files:
            if file.filename:
                filename = secure_filename(file.filename)
                file_path = os.path.join(temp_dir, filename)
                file.save(file_path)
        
        success_files, fail_files = upload_folder_to_oss(temp_dir, oss_prefix)
        
        return jsonify({
            'code': 200,
            'message': '上传完成',
            'data': {
                'success_count': len(success_files),
                'fail_count': len(fail_files),
                'success_files': success_files,
                'fail_files': fail_files
            }
        })
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.route('/api/upload/single', methods=['POST'])
def upload_single_file():
    if 'file' not in request.files:
        return jsonify({
            'code': 400,
            'message': '缺少文件',
            'data': None
        }), 400
    
    file = request.files['file']
    oss_key = request.form.get('oss_key')
    
    if file.filename == '':
        return jsonify({
            'code': 400,
            'message': '未选择文件',
            'data': None
        }), 400
    
    if not oss_key:
        oss_key = OSS_FOLDER + secure_filename(file.filename)
    
    temp_dir = tempfile.mkdtemp()
    temp_file = os.path.join(temp_dir, file.filename)
    
    try:
        file.save(temp_file)
        
        success, error = upload_file_to_oss(temp_file, oss_key)
        
        if success:
            return jsonify({
                'code': 200,
                'message': '上传成功',
                'data': {
                    'oss_key': oss_key
                }
            })
        else:
            return jsonify({
                'code': 500,
                'message': f'上传失败: {error}',
                'data': None
            }), 500
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'code': 200,
        'message': '服务运行正常',
        'data': None
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
