# 智感万象——多模态情感分析系统

## 项目简介

智感万象是一款基于 Flask 的轻量级多模态情感分析平台。系统结合图像与文本分析能力，提供情感识别、社交媒体封面优化、教育场景分析、客服质检、情侣合照建议、广告前测等功能。

系统采用模块化设计，前端通过 Jinja2 模板渲染，后端通过自定义工具函数库实现业务逻辑，便于扩展与二次开发。

## 主要功能

- 多模态情感分析：图像 + 文本联合分析情感倾向
- 社交媒体封面优化：为小红书/抖音封面提供内容与标题建议
- 教育教学分析：洞察课堂、作业或教学内容中的情绪特征
- 客服质检分析：评估客服对话质量与用户体验
- 情侣合照纪念册：生成情侣情感描述与分享文本
- 广告投放前测：分析广告素材的情感效果
- 多轮对话支持：连续会话场景下的情感理解与上下文管理

## 技术栈

- Python 3.8+
- Flask
- Jinja2 模板
- Pydantic
- Requests
- Waitress

## 安装说明

1. 克隆或复制项目到本地目录。
2. 创建并激活虚拟环境（推荐）：
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate
   ```
3. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

## 运行方法

1. 在项目根目录执行：
   ```bash
   python main.py
   ```
2. 打开浏览器，访问：
   ```text
   http://localhost:5000
   ```
3. 如需生产部署，可使用 Waitress：
   ```bash
   waitress-serve --host=0.0.0.0 --port=5000 main:app
   ```

## 目录结构

```plaintext
project/
├── main.py                 # Flask主应用文件
├── tool.py                 # 核心分析工具与业务逻辑
├── templates/              # 页面模板
│   ├── base.html
│   ├── index.html
│   ├── social_media.html
│   ├── couple_album.html
│   ├── customer_service.html
│   ├── ad_testing.html
│   └── education.html
├── static/                 # 静态资源
│   ├── css/style.css
│   └── js/main.js
├── uploads/                # 上传文件保存目录
├── requirements.txt        # Python依赖说明
└── README.md               # 项目说明文档
```

## 组件与开源依赖

- Flask：Web框架，BSD 许可证
- Pydantic：数据验证与模型定义，MIT 许可证
- Requests：HTTP 请求库，Apache 2.0 许可证
- Waitress：WSGI 服务器，ZPL 许可证

## 使用建议

- 推荐在虚拟环境中运行，避免依赖冲突。
- 运行前确保 `uploads/` 文件夹可写。
- 若需扩展功能，可修改 `tool.py` 中的分析函数，或在 `templates/` 中增加页面模板。

## 版权与声明

本项目为自定义实现的演示系统，结合开源组件构建。如需商用，请根据各依赖许可证进行审查与声明。
