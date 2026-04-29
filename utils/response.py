from flask import jsonify


def success_response(data=None, message='操作成功', code='SUCCESS'):
    return jsonify({
        'success': True,
        'code': code,
        'message': message,
        'data': data,
    })


def error_response(message='操作失败', code='ERROR', status_code=400, data=None):
    return jsonify({
        'success': False,
        'code': code,
        'message': message,
        'data': data,
    }), status_code
