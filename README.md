# 知错 · 公网 DeepSeek 版

用户仅需要浏览器。管理员在云平台设置 DEEPSEEK_API_KEY；不要把密钥写入代码、GitHub、HTML 或发给其他用户。

## Render 部署（不需要本机 Python）
1. 登录 https://github.com/new 创建私有仓库，上传本目录内的全部文件（不要上传 zip 本身），提交。
2. 打开 https://dashboard.render.com/ ，选择 New > Blueprint，连接上述 GitHub 仓库。根目录已有 render.yaml。
3. 在 Render 要求的环境变量中填入 DEEPSEEK_API_KEY（DeepSeek 官方平台 https://platform.deepseek.com/ 生成的密钥）。如 Blueprint 不可用，创建 Web Service：Python，Build Command `pip install -r requirements.txt`，Start Command `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 600`，Health Check `/health`，在 Environment 添加密钥和限额。
4. 部署完成后，Render 显示实际 HTTPS 地址，将此地址分享给用户。免费实例可能休眠、冷启动，且中国大陆的访问稳定性需要自行实测。
5. 先测试「体验示例」，然后上传一张不含个人信息的小图，确认真实识题、复核、Word 下载以及账户用量。

## 默认设置
- DeepSeek 官方 chat/completions，deepseek-flash，视觉输入、JSON 模式、思考模式；不接收用户指定密钥或任意模型/地址。
- 5 张图片，每张 4 MB，单张最多 1600 万像素，最多 16 道题（含变式）。
- 每次最多两次模型请求（生成与可选复核）。默认全站每天 20 次 AI 生成，每 IP 3 次，并发 2 次。失败的生成尝试也计入额度。UTC 日期切换时清空；进程重启会重置，且仅适合单 worker 实例。不是严格的金额上限，不防分布式攻击；公开大规模使用前应上持久化额度、验证码、认证、WAF 等。建议单独使用低余额/受限 API 账户并检查用量。
- 本站不主动把图片、题目、答案或密钥写入磁盘；图片会发送到 DeepSeek，须告知用户并遮盖身份信息。云平台及模型供应商的数据政策另行适用。
- AI 生成和复核可能有误；不是数学证明验证器。图形为程序绘制，需人工审核；A4 每题独立起页，超长题可能跨页。
- 真实 API 未使用有效密钥联调；部署、网络可达性和平台资源限制需实际验证。

## 本地开发（可选）
`pip install -r requirements.txt`，设置环境变量后 `python app.py`。
