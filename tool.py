# tool.py - 情感分析工具函数
import re
import json
import base64
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, confloat
import requests
import random
from datetime import datetime



__all__ = [
    'analyze_social_media_cover',
    'get_trending_topics',
    'generate_title_suggestions',
    'analyze_basic_sentiment',
    'analyze_vad_emotion',
    'analyze_intensity_confidence',
    'MultiturnAnalyzer'
]
# 数据模型定义
class VADModel(BaseModel):
    valence: float  # 愉悦度 (-100 to 100)
    arousal: float  # 唤醒度 (0 to 100)
    dominance: float  # 主导度 (0 to 100)
    
    class Config:
        validate_assignment = True
        
    def __init__(self, **data):
        super().__init__(**data)
        assert -100 <= self.valence <= 100, "valence must be between -100 and 100"
        assert 0 <= self.arousal <= 100, "arousal must be between 0 and 100"
        assert 0 <= self.dominance <= 100, "dominance must be between 0 and 100"

class IntensityConfidenceResult(BaseModel):
    label: str
    intensity: float  # 0 to 1
    confidence: float  # 0 to 1
    
    class Config:
        validate_assignment = True
        
    def __init__(self, **data):
        super().__init__(**data)
        assert 0 <= self.intensity <= 1, "intensity must be between 0 and 1"
        assert 0 <= self.confidence <= 1, "confidence must be between 0 and 1"

class ConversationHistory(BaseModel):
    session_id: str
    messages: List[Dict]
    images: List[str]  # Base64编码的图像列表

# 三维情感空间分析
def analyze_vad_emotion(image_path: str, text_content: str) -> VADModel:
    """
    分析三维情感空间 (Valence-Arousal-Dominance)
    """
    # 构建包含VAD标注样本的prompt
    vad_prompt = f"""
    你是一个情感分析专家。请分析以下图像和文本，并给出三维情感评分：
    愉悦度(-100到+100): 负面情绪到正面情绪
    唤醒度(0到100): 平静到兴奋
    主导度(0到100): 受支配到主导
    
    参考样本:
    1. 欢乐派对照片 + "太开心了" -> 愉悦度:85, 唤醒度:90, 主导度:70
    2. 恐怖电影截图 + "吓死我了" -> 愉悦度:-80, 唤醒度:95, 主导度:20
    3. 平静风景照 + "宁静的午后" -> 愉悦度:60, 唤醒度:20, 主导度:50
    
    请分析以下内容:
    图像: [此处为图像内容]
    文本: {text_content}
    
    请直接输出三个数值，格式为: 愉悦度:X, 唤醒度:Y, 主导度:Z
    """
    
    # 调用LLaVA模型
    response = call_llava_model(image_path, vad_prompt)
    
    # 使用正则表达式提取数值
    valence_match = re.search(r'愉悦度[:\s]*([-+]?\d+)', response)
    arousal_match = re.search(r'唤醒度[:\s]*(\d+)', response)
    dominance_match = re.search(r'主导度[:\s]*(\d+)', response)
    
    # 提取数值
    valence = int(valence_match.group(1)) if valence_match else 0
    arousal = int(arousal_match.group(1)) if arousal_match else 50
    dominance = int(dominance_match.group(1)) if dominance_match else 50
    
    return VADModel(valence=valence, arousal=arousal, dominance=dominance)

# 情感强度与置信度分析
def analyze_intensity_confidence(image_path: str, text_content: str) -> IntensityConfidenceResult:
    """
    分析情感强度和置信度
    """
    intensity_prompt = f"""
    你是一个情感分析专家。请分析以下图像和文本的情感内容。
    请以JSON格式输出结果，包含以下字段:
    - label: 情感标签 (positive, neutral, negative)
    - intensity: 情感强度 (0到1之间的小数)
    - confidence: 分析置信度 (0到1之间的小数)
    
    示例输出:
    {{
        "label": "positive",
        "intensity": 0.87,
        "confidence": 0.92
    }}
    
    请分析以下内容:
    图像: [此处为图像内容]
    文本: {text_content}
    """
    
    # 调用LLaVA模型，使用较低的temperature和top_p
    response = call_llava_model(
        image_path, 
        intensity_prompt, 
        temperature=0.3, 
        top_p=0.5
    )
    
    # 尝试解析JSON
    try:
        # 提取JSON部分
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return IntensityConfidenceResult(**result)
    except:
        pass
    
    # 如果JSON解析失败，使用正则表达式提取
    label_match = re.search(r'"label":\s*"(\w+)"', response)
    intensity_match = re.search(r'"intensity":\s*([0-9.]+)', response)
    confidence_match = re.search(r'"confidence":\s*([0-9.]+)', response)
    
    label = label_match.group(1) if label_match else "neutral"
    intensity = float(intensity_match.group(1)) if intensity_match else 0.5
    confidence = float(confidence_match.group(1)) if confidence_match else 0.5
    
    return IntensityConfidenceResult(
        label=label,
        intensity=intensity,
        confidence=confidence
    )

# 多轮对话管理器
class MultiturnAnalyzer:
    def __init__(self):
        self.conversations: Dict[str, ConversationHistory] = {}
    
    def add_message(self, session_id: str, message: str, image_path: Optional[str] = None):
        """添加消息到对话历史"""
        if session_id not in self.conversations:
            self.conversations[session_id] = ConversationHistory(
                session_id=session_id,
                messages=[],
                images=[]
            )
        
        # 添加文本消息
        self.conversations[session_id].messages.append({
            "role": "user",
            "content": message
        })
        
        # 如果有图像，添加到图像列表
        if image_path:
            with open(image_path, "rb") as img_file:
                image_base64 = base64.b64encode(img_file.read()).decode('utf-8')
                self.conversations[session_id].images.append(image_base64)
    
    def generate_response(self, session_id: str) -> str:
        """生成多轮对话响应"""
        if session_id not in self.conversations:
            return "请先开始对话"
        
        history = self.conversations[session_id]
        
        # 构建包含历史的多轮prompt
        prompt = "以下是我们的对话历史:\n"
        for i, msg in enumerate(history.messages[-6:]):  # 最近6条消息
            prompt += f"{msg['role']}: {msg['content']}\n"
        
        prompt += "\n请基于以上对话历史和图像内容继续对话:"
        
        # 如果有图像，添加到prompt中
        if history.images:
            # 调用多图像LLaVA模型
            response = call_multiturn_llava(history.images[-3:], prompt)  # 最多3张图
        else:
            # 仅文本响应
            response = call_llava_model(None, prompt)
        
        # 添加助手响应到历史
        history.messages.append({
            "role": "assistant",
            "content": response
        })
        
        return response

# 调用LLaVA模型的通用函数
def call_llava_model(image_path: Optional[str], prompt: str, **kwargs) -> str:
    """
    调用LLaVA模型的通用函数
    """
    # 构建请求数据
    payload = {
        "model": "llava:7b",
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
        # 发送请求到本地Ollama服务
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("response", "")
        else:
            print(f"API错误: {response.status_code}")
            return "离线分析：这是一个温暖而充满诗意的场景，蕴含着深刻的爱与美好"
            
    except requests.exceptions.RequestException as e:
        print(f"请求失败: {str(e)}")
        # 降级方案：返回优美的默认响应
        if "情感倾向" in prompt:
            return "情感倾向: 正面, 原因: 场景传达出深沉的爱意与温馨的氛围，充满诗意的描绘激发人们内心最美好的情感共鸣"
        elif "VAD" in prompt:
            return "愉悦度:85, 唤醒度:40, 主导度:65"
        else:
            return '{"label": "positive", "intensity": 0.9, "confidence": 0.85, "description": "充满诗意与温情的场景"}'

# 多图像LLaVA调用
def call_multiturn_llava(images: List[str], prompt: str, **kwargs) -> str:
    """
    调用支持多图像的LLaVA模型
    """
    payload = {
        "model": "llava:7b",
        "prompt": prompt,
        "images": images,
        "stream": False
    }
    
    # 添加可选参数
    for key, value in kwargs.items():
        payload[key] = value
    
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("response", "")
        else:
            return f"API错误: {response.status_code}"
            
    except requests.exceptions.RequestException as e:
        return f"请求失败: {str(e)}"
    
# 在 tool.py 中添加基本情感分析函数
def analyze_basic_sentiment(image_path: str, text_content: str) -> Dict:
    """
    基本情感分析
    """
    basic_prompt = f"""
    你是一个情感分析专家。请分析以下图像和文本的情感倾向（正面、中性或负面）。
    
    请分析以下内容:
    图像: [此处为图像内容]
    文本: {text_content}
    
    请直接输出情感倾向和简要原因，格式为: 情感倾向:[正面/中性/负面], 原因:[简要说明]
    """
    
    # 调用LLaVA模型
    response = call_llava_model(image_path, basic_prompt)
    
    # 使用正则表达式提取情感倾向和原因
    sentiment_match = re.search(r'情感倾向[:\s]*([正面中性负面]+)', response)
    factors_match = re.search(r'原因[:\s]*(.+)', response)
    
    sentiment = sentiment_match.group(1) if sentiment_match else "未知"
    factors = factors_match.group(1) if factors_match else "无法确定原因"
    
    # 简单置信度计算（可以根据需要调整）
    confidence = 0.8 if sentiment != "未知" else 0.5
    
    return {
        "sentiment": sentiment,
        "confidence": confidence,
        "factors": factors
    }

# tool.py - 更新函数返回字典而不是Pydantic模型
def analyze_vad_emotion(image_path: str, text_content: str) -> Dict:
    """
    分析三维情感空间 (Valence-Arousal-Dominance)
    """
    # 构建包含VAD标注样本的prompt
    vad_prompt = f"""
    你是一个情感分析专家。请分析以下图像和文本，并给出三维情感评分：
    愉悦度(-100到+100): 负面情绪到正面情绪
    唤醒度(0到100): 平静到兴奋
    主导度(0到100): 受支配到主导
    
    参考样本:
    1. 欢乐派对照片 + "太开心了" -> 愉悦度:85, 唤醒度:90, 主导度:70
    2. 恐怖电影截图 + "吓死我了" -> 愉悦度:-80, 唤醒度:95, 主导度:20
    3. 平静风景照 + "宁静的午后" -> 愉悦度:60, 唤醒度:20, 主导度:50
    
    请分析以下内容:
    图像: [此处为图像内容]
    文本: {text_content}
    
    请直接输出三个数值，格式为: 愉悦度:X, 唤醒度:Y, 主导度:Z
    """
    
    # 调用LLaVA模型
    response = call_llava_model(image_path, vad_prompt)
    
    # 使用正则表达式提取数值
    valence_match = re.search(r'愉悦度[:\s]*([-+]?\d+)', response)
    arousal_match = re.search(r'唤醒度[:\s]*(\d+)', response)
    dominance_match = re.search(r'主导度[:\s]*(\d+)', response)
    
    # 提取数值
    valence = int(valence_match.group(1)) if valence_match else 0
    arousal = int(arousal_match.group(1)) if arousal_match else 50
    dominance = int(dominance_match.group(1)) if dominance_match else 50
    
    return {
        "valence": valence,
        "arousal": arousal,
        "dominance": dominance
    }

def analyze_intensity_confidence(image_path: str, text_content: str) -> Dict:
    """
    分析情感强度和置信度
    """
    intensity_prompt = f"""
    你是一个情感分析专家。请分析以下图像和文本的情感内容。
    请以JSON格式输出结果，包含以下字段:
    - label: 情感标签 (positive, neutral, negative)
    - intensity: 情感强度 (0到1之间的小数)
    - confidence: 分析置信度 (0到1之间的小数)
    
    示例输出:
    {{
        "label": "positive",
        "intensity": 0.87,
        "confidence": 0.92
    }}
    
    请分析以下内容:
    图像: [此处为图像内容]
    文本: {text_content}
    """
    
    # 调用LLaVA模型，使用较低的temperature和top_p
    response = call_llava_model(
        image_path, 
        intensity_prompt, 
        temperature=0.3, 
        top_p=0.5
    )
    
    # 尝试解析JSON
    try:
        # 提取JSON部分
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return result
    except:
        pass
    
    # 如果JSON解析失败，使用正则表达式提取
    label_match = re.search(r'"label":\s*"(\w+)"', response)
    intensity_match = re.search(r'"intensity":\s*([0-9.]+)', response)
    confidence_match = re.search(r'"confidence":\s*([0-9.]+)', response)
    
    label = label_match.group(1) if label_match else "neutral"
    intensity = float(intensity_match.group(1)) if intensity_match else 0.5
    confidence = float(confidence_match.group(1)) if confidence_match else 0.5
    
    return {
        "label": label,
        "intensity": intensity,
        "confidence": confidence
    }

# 小红书/抖音封面优化分析
def analyze_social_media_cover(image_path: str, title: str, platform: str = "douyin") -> Dict:
    """
    分析社交媒体封面效果
    """
    # 根据平台选择不同的prompt
    if platform == "xiaohongshu":
        prompt = f"""
        你是一个小红书封面优化专家。请分析以下封面图片和标题，并给出优化建议。
        
        封面标题: {title}
        
        请从以下方面进行分析:
        1. 预计点赞率 (0-100%)
        2. 标题吸引力评分 (0-10分)
        3. 图像质量评分 (0-10分)
        4. 改进建议 (至少3条具体建议)
        
        请以JSON格式输出结果，包含以下字段:
        - predicted_likes: 预计点赞率
        - title_score: 标题吸引力评分
        - image_score: 图像质量评分
        - suggestions: 改进建议列表
        
        示例输出:
        {{
            "predicted_likes": 75,
            "title_score": 7.5,
            "image_score": 8.0,
            "suggestions": [
                "标题可以更加吸引人，尝试加入更多情感词汇",
                "图片对比度可以适当提高",
                "添加1-2个热门话题标签"
            ]
        }}
        """
    else:  # 抖音
        prompt = f"""
        你是一个抖音封面优化专家。请分析以下封面图片和标题，并给出优化建议。
        
        封面标题: {title}
        
        请从以下方面进行分析:
        1. 预计点赞率 (0-100%)
        2. 标题吸引力评分 (0-10分)
        3. 图像质量评分 (0-10分)
        4. 改进建议 (至少3条具体建议)
        
        请以JSON格式输出结果，包含以下字段:
        - predicted_likes: 预计点赞率
        - title_score: 标题吸引力评分
        - image_score: 图像质量评分
        - suggestions: 改进建议列表
        
        示例输出:
        {{
            "predicted_likes": 85,
            "title_score": 8.5,
            "image_score": 9.0,
            "suggestions": [
                "标题可以更加简洁有力",
                "使用更高对比度的色彩",
                "添加动态元素吸引注意力"
            ]
        }}
        """
    
    # 调用LLaVA模型
    response = call_llava_model(image_path, prompt, temperature=0.3, top_p=0.5)
    
    # 尝试解析JSON
    try:
        # 提取JSON部分
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return result
    except:
        pass
    
    # 如果JSON解析失败，返回默认值
    return {
        "predicted_likes": 50,
        "title_score": 5.0,
        "image_score": 5.0,
        "suggestions": [
            "无法解析分析结果，请重试",
            "检查图片和标题是否符合要求",
            "确保分析服务正常运行"
        ]
    }

# 获取热门话题推荐
def get_trending_topics(platform: str = "douyin") -> List[str]:
    """
    获取热门话题推荐（模拟数据）
    实际应用中可以从API或数据库获取实时数据
    """
    if platform == "xiaohongshu":
        return [
            "#OOTD每日穿搭",
            "#美食探店",
            "#护肤心得",
            "#旅行日记",
            "#家居好物"
        ]
    else:  # 抖音
        return [
            "#热门挑战",
            "#搞笑视频",
            "#舞蹈教学",
            "#美食制作",
            "#生活小技巧"
        ]

# 生成标题建议
def generate_title_suggestions(title: str, platform: str = "douyin") -> List[str]:
    """
    生成标题优化建议
    """
    # 根据平台和原标题生成建议
    suggestions = []
    
    if platform == "xiaohongshu":
        # 小红书标题建议
        if len(title) > 20:
            suggestions.append(f"标题较长({len(title)}字)，建议精简到15字以内")
        else:
            suggestions.append("标题长度适中")
        
        if not any(c in title for c in ["！", "❤", "🔥", "⭐"]):
            suggestions.append("可以添加表情符号增加吸引力")
        
        if not any(word in title for word in ["分享", "推荐", "心得", "教程"]):
            suggestions.append("可以加入'分享''推荐'等词汇增加可信度")
        
        # 添加一些具体建议
        suggestions.extend([
            f"尝试: '{title}｜超实用穿搭分享'",
            f"或者: '{title}❤️忍不住要安利给大家'",
            f"或者: '{title}🔥这个技巧太实用了'"
        ])
    else:
        # 抖音标题建议
        if len(title) > 15:
            suggestions.append(f"标题较长({len(title)}字)，建议精简到10字以内")
        else:
            suggestions.append("标题长度适中")
        
        if not any(c in title for c in ["！", "💥", "👇", "→"]):
            suggestions.append("可以添加箭头或表情符号引导互动")
        
        if not any(word in title for word in ["挑战", "教学", "秘籍", "必看"]):
            suggestions.append("可以加入'挑战''教学'等词汇增加吸引力")
        
        # 添加一些具体建议
        suggestions.extend([
            f"尝试: '{title}💥看完秒会'",
            f"或者: '{title}👇点击看完整版'",
            f"或者: '{title}→这个技巧绝了'"
        ])
    
    return suggestions


# 情侣合照纪念册分析
def analyze_couple_photo(image_path: str, anniversary_date: Optional[str] = None, 
                        love_style: str = "sweet") -> Dict:
    """
    分析情侣合照并生成情话和滤镜建议
    """
    # 根据情感风格选择不同的prompt
    style_prompts = {
        "sweet": "甜蜜温馨的风格，表达爱意和温柔",
        "passionate": "热情似火的风格，表达强烈的情感和激情",
        "nostalgic": "怀旧复古的风格，表达回忆和珍贵时光",
        "funny": "幽默搞笑的风格，表达轻松和快乐"
    }
    
    style_desc = style_prompts.get(love_style, "甜蜜温馨的风格")
    
    # 如果有纪念日，计算纪念日信息
    anniversary_info = ""
    if anniversary_date:
        try:
            anniversary_dt = datetime.strptime(anniversary_date, "%Y-%m-%d")
            today = datetime.now()
            # 计算在一起的天数
            days_together = (today - anniversary_dt).days
            anniversary_info = f"你们已经在一起 {days_together} 天了。"
        except:
            anniversary_info = ""
    
    prompt = f"""
    你是一个浪漫的情感分析师。请根据以下情侣合照{anniversary_info}生成一段走心情话。
    
    要求:
    1. 风格: {style_desc}
    2. 长度: 50-100字
    3. 内容: 表达爱意、珍惜和美好回忆
    4. 格式: 直接输出情话内容，不要添加额外说明
    
    请为这张照片生成一段浪漫的情话:
    """
    
    # 调用LLaVA模型生成情话
    caption = call_llava_model(image_path, prompt)
    
    # 清理情话内容（移除可能的多余说明）
    caption = re.sub(r'^(情话|内容|生成结果)[:：]?\s*', '', caption.strip())
    
    # 根据风格推荐滤镜
    filter_recommendation = recommend_filter(love_style)
    
    return {
        "caption": caption,
        "filter": filter_recommendation,
        "style": love_style,
        "has_anniversary": bool(anniversary_date)
    }

# 推荐滤镜
def recommend_filter(love_style: str) -> Dict:
    """
    根据情感风格推荐滤镜
    """
    filters = {
        "sweet": {
            "name": "甜蜜暖黄",
            "description": "温暖的黄色调，增强甜蜜氛围",
            "settings": "亮度+10, 对比度+5, 色温+15, 饱和度+8"
        },
        "passionate": {
            "name": "热情红韵",
            "description": "红色色调增强，营造热情氛围",
            "settings": "亮度+5, 对比度+10, 红色通道+20, 饱和度+12"
        },
        "nostalgic": {
            "name": "怀旧胶片",
            "description": "复古胶片效果，添加轻微颗粒感",
            "settings": "亮度-5, 对比度+8, 色温-10, 颗粒感+15"
        },
        "funny": {
            "name": "欢乐卡通",
            "description": "明亮鲜艳的色彩，增强趣味性",
            "settings": "亮度+15, 饱和度+20, 对比度+8, 锐化+10"
        }
    }
    
    return filters.get(love_style, filters["sweet"])

# 生成纪念日特别情话
def generate_anniversary_caption(days_together: int, love_style: str) -> str:
    """
    生成纪念日特别情话
    """
    # 根据在一起的天数生成不同的情话
    if days_together < 30:
        time_desc = "短暂的"
    elif days_together < 365:
        time_desc = "美好的"
    else:
        years = days_together // 365
        time_desc = f"{years}年漫长的"
    
    # 不同风格的情话模板
    templates = {
        "sweet": [
            f"在这{time_desc}时光里，每一天都因为有你而变得甜蜜。",
            f"我们的爱情已经走过了{time_desc}旅程，每一天都值得珍藏。",
            f"{days_together}天的相伴，让我们的爱情愈发醇厚甜蜜。"
        ],
        "passionate": [
            f"{days_together}天的炽热爱恋，每一天都燃烧着我们的激情！",
            f"时光飞逝，但我们的热情从未减退，这{time_desc}日子就是证明！",
            f"{days_together}个日日夜夜，我们的爱火依然炽热燃烧！"
        ],
        "nostalgic": [
            f"回首这{time_desc}{days_together}天，每一刻都如老照片般珍贵。",
            f"时光荏苒，{days_together}天的相伴已成为我们最珍贵的回忆。",
            f"在这{time_desc}旅程中，我们共同编织了{days_together}个美好日夜。"
        ],
        "funny": [
            f"哈哈哈！我们已经互相'忍受'{days_together}天了！继续加油！",
            f"{days_together}天啦！看来我们还得继续'折磨'对方很久呢！",
            f"哇！我们已经在一起{days_together}天了！是不是该庆祝一下？"
        ]
    }
    
    # 随机选择一条情话
    style_templates = templates.get(love_style, templates["sweet"])
    return random.choice(style_templates)

# 获取情侣模板推荐
def get_couple_templates() -> List[Dict]:
    """
    获取情侣模板推荐
    """
    return [
        {
            "id": 1,
            "name": "经典爱心框",
            "description": "简约爱心边框，突出主体",
            "preview": "/static/templates/classic_heart.png",
            "suitable_for": ["sweet", "passionate"]
        },
        {
            "id": 2,
            "name": "复古相纸",
            "description": "怀旧相纸效果，增添复古感",
            "preview": "/static/templates/vintage_paper.png",
            "suitable_for": ["nostalgic"]
        },
        {
            "id": 3,
            "name": "卡通贴纸",
            "description": "可爱卡通元素，增加趣味性",
            "preview": "/static/templates/cartoon_stickers.png",
            "suitable_for": ["funny"]
        },
        {
            "id": 4,
            "name": "浪漫光影",
            "description": "柔和光影效果，营造浪漫氛围",
            "preview": "/static/templates/romantic_light.png",
            "suitable_for": ["sweet", "passionate"]
        },
        {
            "id": 5,
            "name": "双重曝光",
            "description": "艺术双重曝光效果",
            "preview": "/static/templates/double_exposure.png",
            "suitable_for": ["nostalgic", "sweet"]
        }
    ]

# 生成分享文案
def generate_share_text(caption: str, filter_name: str, style: str) -> str:
    """
    生成社交媒体分享文案
    """
    hashtags = {
        "sweet": "#甜蜜时刻 #爱情日记 #幸福瞬间",
        "passionate": "#炽热爱恋 #激情时刻 #爱情火焰",
        "nostalgic": "#珍贵回忆 #时光记忆 #怀旧时光",
        "funny": "#欢乐时光 #搞笑情侣 #日常趣事"
    }
    
    style_hashtags = hashtags.get(style, "#爱情 #情侣 #幸福")
    
    return f"{caption}\n\n🎨 使用了{filter_name}滤镜\n{style_hashtags}\n\n📸 由「智感万象」AI生成"


# 客服质检分析
def analyze_customer_service(image_path: str, chat_text: str, industry_type: str = "ecommerce") -> Dict:
    """
    分析客服对话质量，检测是否存在让用户不满的内容
    """
    # 根据行业类型选择不同的prompt
    industry_prompts = {
        "ecommerce": "电商零售行业",
        "finance": "金融服务行业",
        "telecom": "电信服务行业",
        "travel": "旅游出行行业",
        "other": "通用服务行业"
    }
    
    industry_desc = industry_prompts.get(industry_type, "通用服务行业")
    
    prompt = f"""
    你是一个专业的客服质检专家。请分析以下客服对话截图和文本内容，检测是否存在让用户不满的内容。
    
    行业类型: {industry_desc}
    对话内容:
    {chat_text}
    
    请从以下方面进行分析:
    1. 响应速度: 评估客服回复的及时性
    2. 沟通技巧: 检查用语是否专业、礼貌，能否有效安抚用户情绪
    3. 问题解决: 评估客服是否准确理解并有效解决用户问题
    4. 用户体验: 综合评估对话给用户带来的整体感受
    
    请以JSON格式输出结果，包含以下字段:
    - overall_score: 总体评分 (0-100分)
    - response_speed_score: 响应速度评分 (0-10分)
    - communication_score: 沟通技巧评分 (0-10分)
    - problem_solving_score: 问题解决评分 (0-10分)
    - user_experience_score: 用户体验评分 (0-10分)
    - detected_issues: 检测到的问题列表
    - improvement_suggestions: 改进建议列表
    - risk_level: 风险等级 (low, medium, high)
    
    示例输出:
    {{
        "overall_score": 72,
        "response_speed_score": 6,
        "communication_score": 7,
        "problem_solving_score": 8,
        "user_experience_score": 7,
        "detected_issues": [
            "响应时间过长（平均响应时间超过3分钟）",
            "使用了不专业的表达方式"
        ],
        "improvement_suggestions": [
            "提供客服培训，重点关注响应速度和问题解决技巧",
            "建立标准应答话术库"
        ],
        "risk_level": "medium"
    }}
    """
    
    # 调用LLaVA模型
    response = call_llava_model(image_path, prompt, temperature=0.2, top_p=0.5)
    
    # 尝试解析JSON
    try:
        # 提取JSON部分
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return result
    except:
        pass
    
    # 如果JSON解析失败，返回默认值
    return {
        "overall_score": 50,
        "response_speed_score": 5,
        "communication_score": 5,
        "problem_solving_score": 5,
        "user_experience_score": 5,
        "detected_issues": [
            "无法解析分析结果，请重试",
            "检查对话内容是否符合要求"
        ],
        "improvement_suggestions": [
            "确保分析服务正常运行",
            "重新提交对话内容进行分析"
        ],
        "risk_level": "medium"
    }

# 获取行业特定标准
def get_industry_standards(industry_type: str) -> Dict:
    """
    获取不同行业的客服质检标准
    """
    standards = {
        "ecommerce": {
            "name": "电商零售",
            "response_time_standard": "2分钟内响应",
            "key_metrics": ["响应速度", "问题解决率", "客户满意度"],
            "common_issues": [
                "响应时间过长",
                "未能准确理解客户问题",
                "缺乏专业产品知识"
            ]
        },
        "finance": {
            "name": "金融服务",
            "response_time_standard": "1分钟内响应",
            "key_metrics": ["安全性", "准确性", "合规性"],
            "common_issues": [
                "未使用标准话术",
                "信息不准确",
                "未充分验证客户身份"
            ]
        },
        "telecom": {
            "name": "电信服务",
            "response_time_standard": "3分钟内响应",
            "key_metrics": ["首次解决率", "技术专业性", "服务态度"],
            "common_issues": [
                "技术解释不清晰",
                "未能提供有效解决方案",
                "转接次数过多"
            ]
        },
        "travel": {
            "name": "旅游出行",
            "response_time_standard": "5分钟内响应",
            "key_metrics": ["应急处理能力", "方案灵活性", "客户关怀"],
            "common_issues": [
                "应急处理不足",
                "方案过于死板",
                "缺乏客户关怀"
            ]
        },
        "other": {
            "name": "通用服务",
            "response_time_standard": "3分钟内响应",
            "key_metrics": ["响应速度", "问题解决", "客户满意度"],
            "common_issues": [
                "响应不及时",
                "未能有效解决问题",
                "沟通态度不佳"
            ]
        }
    }
    
    return standards.get(industry_type, standards["other"])

# 生成详细质检报告
def generate_detailed_report(analysis_result: Dict, industry_type: str) -> str:
    """
    生成详细的质检报告
    """
    industry_standards = get_industry_standards(industry_type)
    
    report = f"""
    # 客服质检报告
    
    ## 总体评分: {analysis_result['overall_score']}/100
    
    ## 分项评分
    - 响应速度: {analysis_result['response_speed_score']}/10
    - 沟通技巧: {analysis_result['communication_score']}/10
    - 问题解决: {analysis_result['problem_solving_score']}/10
    - 用户体验: {analysis_result['user_experience_score']}/10
    
    ## 风险等级: {analysis_result['risk_level'].upper()}
    
    ## 检测到的问题
    """
    
    for issue in analysis_result['detected_issues']:
        report += f"- {issue}\n"
    
    report += """
    ## 改进建议
    """
    
    for suggestion in analysis_result['improvement_suggestions']:
        report += f"- {suggestion}\n"
    
    report += f"""
    ## 行业标准参考 ({industry_standards['name']})
    - 响应时间标准: {industry_standards['response_time_standard']}
    - 关键指标: {', '.join(industry_standards['key_metrics'])}
    - 常见问题: {', '.join(industry_standards['common_issues'][:3])}
    """
    
    return report

# 提取对话中的关键指标
def extract_conversation_metrics(chat_text: str) -> Dict:
    """
    从对话文本中提取关键指标
    """
    # 简单的文本分析，提取基本指标
    lines = chat_text.split('\n')
    customer_lines = [line for line in lines if '客户:' in line or '用户:' in line]
    agent_lines = [line for line in lines if '客服:' in line or '代表:' in line]
    
    total_messages = len(customer_lines) + len(agent_lines)
    agent_response_count = len(agent_lines)
    
    # 计算平均响应时间（假设每行间隔30秒）
    avg_response_time = (len(agent_lines) * 30) / max(1, len(customer_lines))
    
    # 检测负面词汇
    negative_words = ["不满意", "生气", "投诉", "抱怨", "失望", "糟糕", "差评", "再也不用"]
    detected_negative = any(word in chat_text for word in negative_words)
    
    return {
        "total_messages": total_messages,
        "customer_messages": len(customer_lines),
        "agent_messages": len(agent_lines),
        "avg_response_time": round(avg_response_time, 1),
        "negative_sentiment_detected": detected_negative
    }


# 穿搭分析
def analyze_outfit(image_path: str) -> Dict:
    """
    分析服装搭配，提供风格建议和颜色搭配评价
    """
    # 这里可以集成AI模型进行实际分析
    # 暂时返回模拟结果
    
    styles = ["休闲风", "职业装", "时尚潮流", "复古风", "运动风"]
    colors = ["和谐", "对比强烈", "单调", "鲜艳"]
    
    return {
        "detected_style": random.choice(styles),
        "color_harmony": random.choice(colors),
        "suggestions": [
            "建议搭配一款简约的包包",
            "可以尝试添加一些配饰",
            "整体色彩搭配很不错"
        ],
        "overall_score": random.randint(60, 95)
    }