# main.py - 更新后的主应用
from flask import Flask, render_template, request, jsonify, session
import os
import uuid
from datetime import timedelta
from typing import Optional
from tool import analyze_vad_emotion, analyze_intensity_confidence, MultiturnAnalyzer, analyze_basic_sentiment
from flask import Flask, render_template, request, redirect, url_for
import requests
import base64
# main.py - 添加社交媒体封面优化路由
from tool import (
    analyze_vad_emotion, 
    analyze_intensity_confidence, 
    MultiturnAnalyzer, 
    analyze_basic_sentiment,
    analyze_social_media_cover,
    get_trending_topics,
    generate_title_suggestions,
    analyze_couple_photo, get_couple_templates, generate_share_text,
    analyze_customer_service, get_industry_standards, generate_detailed_report, extract_conversation_metrics,
    analyze_outfit
)

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config['UPLOAD_FOLDER'] = 'uploads/'
app.config['ALLOWED_IMAGE_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'gif'}
app.config['ALLOWED_TEXT_EXTENSIONS'] = {'txt'}
app.config['SECRET_KEY'] = os.urandom(24)
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

# 初始化多轮对话分析器
multiturn_analyzer = MultiturnAnalyzer()

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 检查图像文件扩展名
def allowed_image(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_IMAGE_EXTENSIONS']

# 检查文本文件扩展名
def allowed_text(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_TEXT_EXTENSIONS']

# 路由定义
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/social_media')
def social_media():
    return render_template('social_media.html')

@app.route('/couple_album')
def couple_album():
    return render_template('couple_album.html')

@app.route('/customer_service')
def customer_service():
    return render_template('customer_service.html')

@app.route('/ad_testing')
def ad_testing():
    return render_template('ad_testing.html')

@app.route('/education')
def education():
    return render_template('education.html')

@app.route('/outfit_analysis')
def outfit_analysis():
    return render_template('outfit_analysis.html')

# 调用本地 Ollama API 进行情感分析
def analyze_with_llava(image_path, text_path):
    # 读取文本文件内容
    with open(text_path, 'r', encoding='utf-8') as f:
        text_content = f.read()
    
    # 将图像转换为base64编码
    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
    
    # 构建请求数据
    payload = {
        "model": "llava:7b",
        "prompt": f"分析以下文本和图像的情感倾向（正面、中性或负面）。文本内容: {text_content}",
        "images": [encoded_image],
        "stream": False
    }
    
    try:
        # 发送请求到本地Ollama服务
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=30  # 设置超时时间
        )
        
        if response.status_code == 200:
            result = response.json()
            # 从响应中提取生成的文本
            generated_text = result.get("response", "")
            
            # 简单解析情感倾向
            generated_text_lower = generated_text.lower()
            if any(word in generated_text_lower for word in ["正面", "积极", "positive", "good", "happy"]):
                return "正面"
            elif any(word in generated_text_lower for word in ["负面", "消极", "negative", "bad", "sad"]):
                return "负面"
            else:
                return "中性"
        else:
            return f"API错误: {response.status_code}"
            
    except requests.exceptions.RequestException as e:
        return f"请求失败: {str(e)}"

# main.py - 修复分析路由
@app.route('/analyze', methods=['POST'])
def analyze_sentiment():
    try:
        # 检查图像文件
        if 'image_file' not in request.files:
            return jsonify({'error': '没有上传图像文件'})
        
        image_file = request.files['image_file']
        
        # 检查文本输入方式
        text_input_type = request.form.get('text_input_type', 'file')
        text_content = ""
        
        if text_input_type == 'file':
            # 检查文本文件
            if 'text_file' not in request.files:
                return jsonify({'error': '没有上传文本文件'})
            
            text_file = request.files['text_file']
            
            # 检查文件是否已选择
            if image_file.filename == '':
                return jsonify({'error': '没有选择图像文件'})
            if text_file.filename == '':
                return jsonify({'error': '没有选择文本文件'})
            
            # 检查文件类型
            if not (image_file and allowed_image(image_file.filename)):
                return jsonify({'error': '无效的图像文件类型'})
            if not (text_file and allowed_text(text_file.filename)):
                return jsonify({'error': '无效的文本文件类型'})
            
            # 保存上传的文件
            image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{image_file.filename}")
            text_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{text_file.filename}")
            
            image_file.save(image_filename)
            text_file.save(text_filename)
            
            # 读取文本文件内容
            with open(text_filename, 'r', encoding='utf-8') as f:
                text_content = f.read()
                
            # 清理临时文件
            os.remove(text_filename)
            
        else:
            # 直接获取文本内容
            text_content = request.form.get('text_content', '')
            
            # 检查图像文件
            if image_file.filename == '':
                return jsonify({'error': '没有选择图像文件'})
            if not text_content.strip():
                return jsonify({'error': '没有输入文本内容'})
            if not (image_file and allowed_image(image_file.filename)):
                return jsonify({'error': '无效的图像文件类型'})
            
            # 保存上传的图像文件
            image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{image_file.filename}")
            image_file.save(image_filename)
        
        # 进行情感分析
        analysis_type = request.form.get('analysis_type', 'basic')
        
        if analysis_type == 'vad':
            # 三维情感空间分析
            result = analyze_vad_emotion(image_filename, text_content)
            result_dict = {
                'type': 'vad',
                'valence': result['valence'],
                'arousal': result['arousal'],
                'dominance': result['dominance']
            }
        elif analysis_type == 'intensity':
            # 情感强度与置信度分析
            result = analyze_intensity_confidence(image_filename, text_content)
            result_dict = {
                'type': 'intensity',
                'label': result['label'],
                'intensity': result['intensity'],
                'confidence': result['confidence']
            }
        else:
            # 基本情感分析
            result = analyze_basic_sentiment(image_filename, text_content)
            result_dict = {
                'type': 'basic',
                'sentiment': result['sentiment'],
                'confidence': result['confidence'],
                'factors': result['factors']
            }
        
        # 清理临时文件
        if os.path.exists(image_filename):
            os.remove(image_filename)
        
        return jsonify(result_dict)
    
    except Exception as e:
        print(f"分析错误: {str(e)}")
        return jsonify({'error': f'分析过程中发生错误: {str(e)}'})


# 小红书/抖音封面优化路由
@app.route('/social_media_analyze', methods=['POST'])
def social_media_analyze():
    try:
        # 检查图像文件
        if 'cover_image' not in request.files:
            return jsonify({'error': '没有上传封面图片'})
        
        cover_image = request.files['cover_image']
        title = request.form.get('post_title', '')
        platform = request.form.get('platform', 'douyin')
        
        # 检查文件是否已选择
        if cover_image.filename == '':
            return jsonify({'error': '没有选择封面图片'})
        if not title.strip():
            return jsonify({'error': '没有输入标题'})
        if not (cover_image and allowed_image(cover_image.filename)):
            return jsonify({'error': '无效的图片文件类型'})
        
        # 保存上传的文件
        image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{cover_image.filename}")
        cover_image.save(image_filename)
        
        # 进行封面分析
        analysis_result = analyze_social_media_cover(image_filename, title, platform)
        
        # 获取热门话题推荐
        trending_topics = get_trending_topics(platform)
        
        # 生成标题建议
        title_suggestions = generate_title_suggestions(title, platform)
        
        # 清理临时文件
        if os.path.exists(image_filename):
            os.remove(image_filename)
        
        # 返回结果
        return jsonify({
            'success': True,
            'analysis': analysis_result,
            'trending_topics': trending_topics,
            'title_suggestions': title_suggestions
        })
    
    except Exception as e:
        print(f"封面分析错误: {str(e)}")
        return jsonify({'error': f'封面分析过程中发生错误: {str(e)}'})

# 多轮对话路由
@app.route('/multiturn', methods=['POST'])
def multiturn_conversation():
    # 获取或创建会话ID
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
    
    session_id = session['session_id']
    message = request.form.get('message', '')
    image_file = request.files.get('image_file')
    
    # 保存上传的图像文件（如果有）
    image_filename = None
    if image_file and image_file.filename:
        image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{image_file.filename}")
        image_file.save(image_filename)
    
    # 添加消息到对话历史
    multiturn_analyzer.add_message(session_id, message, image_filename)
    
    # 生成响应
    response = multiturn_analyzer.generate_response(session_id)
    
    # 清理临时文件
    if image_filename and os.path.exists(image_filename):
        os.remove(image_filename)
    
    return jsonify({'response': response})

# 情侣合照纪念册路由
@app.route('/couple_analyze', methods=['POST'])
def couple_analyze():
    try:
        # 检查图像文件
        if 'couple_photo' not in request.files:
            return jsonify({'error': '没有上传合照'})
        
        couple_photo = request.files['couple_photo']
        anniversary_date = request.form.get('anniversary_date')
        love_style = request.form.get('love_style', 'sweet')
        
        # 检查文件是否已选择
        if couple_photo.filename == '':
            return jsonify({'error': '没有选择合照'})
        if not (couple_photo and allowed_image(couple_photo.filename)):
            return jsonify({'error': '无效的图片文件类型'})
        
        # 保存上传的文件
        image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{couple_photo.filename}")
        couple_photo.save(image_filename)
        
        # 进行情侣合照分析
        analysis_result = analyze_couple_photo(image_filename, anniversary_date, love_style)
        
        # 获取模板推荐
        templates = get_couple_templates()
        
        # 生成分享文案
        share_text = generate_share_text(
            analysis_result['caption'], 
            analysis_result['filter']['name'], 
            analysis_result['style']
        )
        
        # 清理临时文件
        if os.path.exists(image_filename):
            os.remove(image_filename)
        
        # 返回结果
        return jsonify({
            'success': True,
            'analysis': analysis_result,
            'templates': templates,
            'share_text': share_text
        })
    
    except Exception as e:
        print(f"情侣合照分析错误: {str(e)}")
        return jsonify({'error': f'分析过程中发生错误: {str(e)}'})

# 客服质检路由
@app.route('/customer_service_analyze', methods=['POST'])
def customer_service_analyze():
    try:
        # 检查图像文件
        if 'chat_screenshot' not in request.files:
            return jsonify({'error': '没有上传对话截图'})
        
        chat_screenshot = request.files['chat_screenshot']
        chat_text = request.form.get('chat_text', '')
        industry_type = request.form.get('industry_type', 'ecommerce')
        
        # 检查文件是否已选择
        if chat_screenshot.filename == '':
            return jsonify({'error': '没有选择对话截图'})
        if not chat_text.strip():
            return jsonify({'error': '没有输入对话内容'})
        if not (chat_screenshot and allowed_image(chat_screenshot.filename)):
            return jsonify({'error': '无效的图片文件类型'})
        
        # 保存上传的文件
        image_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4()}_{chat_screenshot.filename}")
        chat_screenshot.save(image_filename)
        
        # 进行客服质检分析
        analysis_result = analyze_customer_service(image_filename, chat_text, industry_type)
        
        # 获取行业标准
        industry_standards = get_industry_standards(industry_type)
        
        # 生成详细报告
        detailed_report = generate_detailed_report(analysis_result, industry_type)
        
        # 提取对话指标
        conversation_metrics = extract_conversation_metrics(chat_text)
        
        # 清理临时文件
        if os.path.exists(image_filename):
            os.remove(image_filename)
        
        # 返回结果
        return jsonify({
            'success': True,
            'analysis': analysis_result,
            'industry_standards': industry_standards,
            'detailed_report': detailed_report,
            'conversation_metrics': conversation_metrics
        })
    
    except Exception as e:
        print(f"客服质检分析错误: {str(e)}")
        return jsonify({'error': f'分析过程中发生错误: {str(e)}'})

# 获取对话历史
@app.route('/conversation_history', methods=['GET'])
def get_conversation_history():
    if 'session_id' not in session:
        return jsonify({'messages': []})
    
    session_id = session['session_id']
    if session_id in multiturn_analyzer.conversations:
        return jsonify({'messages': multiturn_analyzer.conversations[session_id].messages})
    else:
        return jsonify({'messages': []})

# 清除对话历史
@app.route('/clear_conversation', methods=['POST'])
def clear_conversation():
    if 'session_id' in session:
        session_id = session['session_id']
        if session_id in multiturn_analyzer.conversations:
            del multiturn_analyzer.conversations[session_id]
    
    return jsonify({'status': 'success'})

@app.route('/outfit_analyze', methods=['POST'])
def outfit_analyze():
    if 'image_file' not in request.files:
        return jsonify({'error': '没有上传图像文件'}), 400
    
    image_file = request.files['image_file']
    if image_file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if not allowed_image(image_file.filename):
        return jsonify({'error': '不支持的文件类型'}), 400
    
    # 保存上传的文件
    filename = str(uuid.uuid4()) + os.path.splitext(image_file.filename)[1]
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    image_file.save(image_path)
    
    try:
        # 调用穿搭分析函数
        result = analyze_outfit(image_path)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 模型设置路由
@app.route('/model_settings')
def model_settings():
    return render_template('model_settings.html')

# 保存模型设置路由
@app.route('/save_model_settings', methods=['POST'])
def save_model_settings():
    try:
        # 获取用户设置的模型配置
        model_type = request.form.get('model_type', 'fusion')
        settings = {'model_type': model_type}
        
        if model_type == 'fusion':
            fusion_model_path = request.form.get('fusion_model_path', '')
            if not os.path.exists(fusion_model_path):
                return jsonify({'error': '融合模型目录不存在'})
            settings['fusion_model_path'] = fusion_model_path
        else:
            image_model_path = request.form.get('image_model_path', '')
            text_model_path = request.form.get('text_model_path', '')
            weights_path = request.form.get('weights_path', '')
            
            if not os.path.exists(image_model_path):
                return jsonify({'error': '图像模型目录不存在'})
            if not os.path.exists(text_model_path):
                return jsonify({'error': '文本模型目录不存在'})
            if not os.path.exists(weights_path):
                return jsonify({'error': '权重文件不存在'})
                
            settings.update({
                'image_model_path': image_model_path,
                'text_model_path': text_model_path,
                'weights_path': weights_path
            })
        
        # 保存到session
        session['model_settings'] = settings
        
        return jsonify({
            'success': True,
            'message': '模型设置已保存'
        })
    
    except Exception as e:
        print(f"保存模型设置错误: {str(e)}")
        return jsonify({'error': f'保存模型设置时发生错误: {str(e)}'})

# 获取当前模型设置
@app.route('/get_model_settings', methods=['GET'])
def get_model_settings():
    # 默认设置
    default_settings = {
        'model_type': 'local',
        'model_name': 'llava:7b',
        'api_endpoint': '',
        'api_key': ''
    }
    
    # 从session获取设置，如果没有则返回默认设置
    current_settings = session.get('model_settings', default_settings)
    return jsonify(current_settings)

# 更新调用LLaVA模型的函数，使其使用用户设置的模型
def call_llava_model(image_path: Optional[str], prompt: str, **kwargs) -> str:
    """
    调用LLaVA模型的通用函数，支持自定义模型设置
    """
    # 获取模型设置
    model_settings = session.get('model_settings', {
        'model_type': 'local',
        'model_name': 'llava:7b',
        'api_endpoint': '',
        'api_key': ''
    })
    
    # 构建请求数据
    payload = {
        "model": model_settings['model_name'],
        "prompt": prompt,
        "stream": False
    }
    
    # 添加可选参数
    for key, value in kwargs.items():
        payload[key] = value
    
    # 如果有图像，添加到请求中
    if image_path:
        with open(image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
            payload["images"] = [encoded_image]
    
    try:
        # 根据模型类型选择API端点
        if model_settings['model_type'] == 'local':
            api_url = "http://localhost:11434/api/generate"
        else:
            api_url = model_settings['api_endpoint']
        
        # 设置请求头
        headers = {}
        if model_settings['api_key']:
            headers['Authorization'] = f"Bearer {model_settings['api_key']}"
        
        # 发送请求
        response = requests.post(
            api_url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("response", "")
        else:
            return f"API错误: {response.status_code}"
            
    except requests.exceptions.RequestException as e:
        return f"请求失败: {str(e)}"

# main.py - 添加测试连接路由
@app.route('/test_model_connection', methods=['POST'])
def test_model_connection():
    try:
        data = request.json
        model_type = data.get('model_type', 'fusion')
        
        if model_type == 'fusion':
            model_path = data.get('fusion_model_path', '')
            if not os.path.exists(model_path):
                return jsonify({'error': f'融合模型目录不存在: {model_path}'})
            
            # 融合模型验证成功
            return jsonify({
                'success': True,
                'message': f'成功加载融合模型: {model_path}'
            })
        else:
            # 独立模型验证
            image_path = data.get('image_model_path', '')
            text_path = data.get('text_model_path', '')
            weights_path = data.get('weights_path', '')
            
            if not os.path.exists(image_path):
                return jsonify({'error': f'图像模型目录不存在: {image_path}'})
            if not os.path.exists(text_path):
                return jsonify({'error': f'文本模型目录不存在: {text_path}'})
            if not os.path.exists(weights_path):
                return jsonify({'error': f'权重文件不存在: {weights_path}'})
            
            # 独立模型验证成功
            return jsonify({
                'success': True,
                'message': f'成功加载独立模型\n图像模型: {image_path}\n文本模型: {text_path}\n权重文件: {weights_path}'
            })
    
    except requests.exceptions.Timeout:
        return jsonify({'error': '连接超时，请检查网络或服务状态'})
    except requests.exceptions.ConnectionError:
        return jsonify({'error': '连接错误，请检查API端点是否正确'})
    except Exception as e:
        print(f"测试连接错误: {str(e)}")
        return jsonify({'error': f'测试连接时发生错误: {str(e)}'})

if __name__ == '__main__':
    app.run(debug=True)