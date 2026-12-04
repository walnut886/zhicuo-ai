"""Public website. Secret stays on the server. Single worker limits."""
import os, time, threading, secrets, hmac, logging
from datetime import datetime, timezone
from flask import Flask, request, jsonify, Response
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix
import core
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=30*1024*1024
if os.getenv('RENDER')=='true': app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
TOKEN=secrets.token_urlsafe(24)
lock=threading.Lock(); active=threading.BoundedSemaphore(2)
limits={'day':'','total':0,'ip':{}}

def reserve(ip):
    day=datetime.now(timezone.utc).date().isoformat()
    with lock:
        if limits['day']!=day: limits.update(day=day,total=0,ip={})
        if limits['total']>=int(os.getenv('DAILY_JOBS','20')): return '网站今日生成额度已用完，请明日再试。'
        if limits['ip'].get(ip,0)>=int(os.getenv('DAILY_PER_IP','3')): return '当前网络今日生成次数已达上限。'
        limits['total']+=1; limits['ip'][ip]=limits['ip'].get(ip,0)+1
    return None

@app.after_request
def headers(resp):
    resp.headers['Cache-Control']='no-store'; resp.headers['X-Content-Type-Options']='nosniff'; resp.headers['Referrer-Policy']='no-referrer'; resp.headers['X-Frame-Options']='DENY'; resp.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'"
    return resp

@app.errorhandler(RequestEntityTooLarge)
def too_large(e): return jsonify(error='上传内容过大，请减少图片数量或压缩图片。'),413

@app.get('/')
def index(): return Response((core.ROOT/'index.html').read_text(encoding='utf-8').replace('__TOKEN__',TOKEN),mimetype='text/html')

@app.get('/health')
def health(): return jsonify(status='ok')

@app.post('/api/<action>')
def api(action):
    if not hmac.compare_digest(request.headers.get('X-Local-Token',''),TOKEN): return jsonify(error='请刷新页面后重试。'),403
    try:
        data=request.get_json(silent=True)
        if not isinstance(data,dict): return jsonify(error='请求格式错误。'),400
        if action=='generate':
            if data.get('mode')=='demo': return jsonify(core.demo())
            if not os.getenv('DEEPSEEK_API_KEY','').strip(): return jsonify(error='网站管理员尚未配置 AI 服务。'),503
            if not active.acquire(blocking=False): return jsonify(error='当前使用人数较多，请稍后重试。'),429
            try:
                # Do not permit client-supplied model, endpoint, or credential.
                allowed={k:data[k] for k in ('mode','images','numbers','grade','count','level','verify') if k in data}
                err=reserve(request.remote_addr or 'unknown')
                if err: return jsonify(error=err),429
                return jsonify(core.generate(allowed))
            finally: active.release()
        if action=='diagram': return Response(core.diagram(data),mimetype='image/png')
        if action in ('questions','answers'):
            name=action+'.docx'; return Response(core.make_doc(data,action=='answers'),mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename="{name}"'})
        return jsonify(error='接口不存在。'),404
    except ValueError as e: return jsonify(error=str(e)[:400]),400
    except Exception:
        # Do not return traceback, raw provider response, credentials, or images.
        app.logger.warning('Request processing failed')
        return jsonify(error='处理失败，请检查图片或题目格式后重试。'),400

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT','8765')),debug=False)
