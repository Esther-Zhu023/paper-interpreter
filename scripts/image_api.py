#!/usr/bin/env python3
"""
图片生成API包装器
支持即梦API和Gemini API
"""
import os
import requests
import time
from pathlib import Path


class ImageGenerator:
    """统一的图片生成接口"""
    
    def __init__(self, provider='jimeng', jimeng_model='jimeng-image-4.5'):
        """
        初始化图片生成器
        
        参数:
            provider: 'jimeng' 或 'gemini' 或 'auto'
            jimeng_model: 即梦模型版本 ('jimeng-image-4.5' 或 'jimeng-image-4.1')
        """
        self.provider = provider
        self.jimeng_model = jimeng_model
        
        # 从环境变量读取配置
        self.jimeng_session_id = os.environ.get('JIMENG_SESSION_ID')
        self.gemini_api_key = os.environ.get('GEMINI_API_KEY')
        
    def generate_newyorker_style(self, visual_strategy, caption='', aspect_ratio='16:9', max_retries=2):
        """
        生成纽约客风格的图片
        
        参数:
            visual_strategy: 视觉描述（英文）
            caption: 图片标题（中文）
            aspect_ratio: 宽高比 ('16:9', '1:1', '9:16')
            max_retries: 最大重试次数
            
        返回:
            (image_url, used_provider)
        """
        if self.provider == 'auto':
            # 自动选择：优先即梦，失败后尝试Gemini
            try:
                return self._generate_jimeng(visual_strategy, caption, aspect_ratio, max_retries)
            except Exception as e:
                print(f"⚠️  即梦API失败: {e}，尝试Gemini...")
                return self._generate_gemini(visual_strategy, caption, aspect_ratio, max_retries)
        elif self.provider == 'jimeng':
            return self._generate_jimeng(visual_strategy, caption, aspect_ratio, max_retries)
        elif self.provider == 'gemini':
            # 优先尝试 Yunwu API (Gemini 2.0 Flash)，如果失败则回退到 Vertex AI
            try:
                return self._generate_yunwu(visual_strategy, caption, aspect_ratio, max_retries)
            except Exception as e:
                print(f"⚠️  Yunwu API 失败: {e}，尝试 Vertex AI...")
                return self._generate_vertex_rest(visual_strategy, caption, aspect_ratio, max_retries)
        elif self.provider == 'yunwu':
            return self._generate_yunwu(visual_strategy, caption, aspect_ratio, max_retries)
        elif self.provider == 'vertex':
            return self._generate_vertex_ai(visual_strategy, caption, aspect_ratio, max_retries)
        elif self.provider == 'duomi':
            return self._generate_duomi(visual_strategy, caption, aspect_ratio, max_retries)
        else:
            raise ValueError(f"不支持的provider: {self.provider}")

    def _generate_duomi(self, visual_strategy, caption, aspect_ratio, max_retries):
        """
        使用 Duomi API (Kling AI) 生成图片
        """
        api_key = os.environ.get('DUOMI_API_KEY')
        if not api_key:
            raise ValueError("未设置 DUOMI_API_KEY 环境变量")

        url = "https://duomiapi.com/api/klingai/v1/images/generations"
        
        # 宽高比映射
        aspect_ratio_map = {
            '16:9': '16:9',
            '1:1': '1:1',
            '9:16': '9:16'
        }
        ar = aspect_ratio_map.get(aspect_ratio, '16:9')

        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}"

        print(f"🎨 Duomi (Kling) 生成中...")

        params = {
            "key": api_key,
            "prompt": full_prompt,
            "aspect_ratio": ar,
            "model": "kling-v1" # 假设模型名称
        }

        for attempt in range(max_retries + 1):
            try:
                # 用户提示使用 GET 请求
                response = requests.get(url, params=params, timeout=60)
                
                if response.status_code != 200:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
                
                result = response.json()
                
                # 解析响应 (假设标准格式)
                if 'code' in result and result['code'] != 200:
                     raise Exception(f"API Error: {result.get('msg', result)}")
                
                if 'data' in result and result['data']:
                    # 假设 data 是图片 URL 或包含 url 的对象
                    data = result['data']
                    if isinstance(data, dict) and 'url' in data:
                        return data['url'], "duomi-kling"
                    elif isinstance(data, str) and data.startswith('http'):
                        return data, "duomi-kling"
                    elif isinstance(data, list) and len(data) > 0 and 'url' in data[0]:
                        return data[0]['url'], "duomi-kling"
                
                # 如果没有直接返回 URL，可能是任务 ID
                # 这里先假设直接返回，因为是 GET 请求
                
                raise ValueError(f"无法解析响应数据: {result}")

            except Exception as e:
                if attempt < max_retries:
                    print(f"⚠️  Duomi API 失败: {e}")
                    time.sleep(2)
                    continue
                else:
                    raise Exception(f"Duomi API 最终失败: {e}")

    def _generate_vertex_rest(self, visual_strategy, caption, aspect_ratio, max_retries):
        """
        使用 Google Cloud Vertex AI (Imagen) 生成图片
        """
        try:
            from google.cloud import aiplatform
            from vertexai.preview.vision_models import ImageGenerationModel
        except ImportError:
            raise ImportError("请安装 google-cloud-aiplatform: pip install google-cloud-aiplatform")

        # 从环境变量获取项目配置
        project_id = os.environ.get('GOOGLE_CLOUD_PROJECT')
        location = os.environ.get('GOOGLE_CLOUD_LOCATION', 'us-central1')
        
        if not project_id:
            # 尝试从 gcloud 配置获取
            try:
                import subprocess
                project_id = subprocess.check_output(
                    ['gcloud', 'config', 'get-value', 'project'], 
                    text=True
                ).strip()
            except:
                raise ValueError("未设置 GOOGLE_CLOUD_PROJECT 环境变量，也无法从 gcloud 获取")

        # 初始化 Vertex AI
        aiplatform.init(project=project_id, location=location)

        # 加载模型 (Imagen 3)
        model = ImageGenerationModel.from_pretrained("imagen-3.0-generate-001")

        # 宽高比映射
        aspect_ratio_map = {
            '16:9': '16:9',
            '1:1': '1:1',
            '9:16': '9:16'
        }
        ar = aspect_ratio_map.get(aspect_ratio, '16:9')

        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}"

        print(f"🎨 Vertex AI 生成中... Project: {project_id}")

        for attempt in range(max_retries + 1):
            try:
                images = model.generate_images(
                    prompt=full_prompt,
                    number_of_images=1,
                    language="en",
                    aspect_ratio=ar,
                    safety_filter_level="block_some",
                    person_generation="allow_adult"
                )
                
                if images:
                    # Imagen 返回的是 ImageGenerationResponse 对象
                    # 我们需要将其保存到临时文件或直接返回 URL (如果支持)
                    # 这里我们将图片内容作为 bytes 返回，稍后 save_image 需要处理
                    # 为了保持接口一致性，我们这里返回一个特殊的标识符，save_image 会处理它
                    
                    # 临时保存到 /tmp
                    temp_filename = f"/tmp/vertex_ai_{int(time.time())}.png"
                    images[0].save(location=temp_filename, include_generation_parameters=False)
                    
                    # 返回本地文件路径作为 URL
                    return f"file://{temp_filename}", "vertex-imagen-3"
                    
            except Exception as e:
                if attempt < max_retries:
                    print(f"⚠️  Vertex AI 失败 (尝试 {attempt+1}/{max_retries}): {e}")
                    time.sleep(2)
                    continue
                else:
                    raise Exception(f"Vertex AI 失败: {e}")

    def _generate_jimeng(self, visual_strategy, caption, aspect_ratio, max_retries):
        """使用即梦API生成图片"""
        if not self.jimeng_session_id:
            raise ValueError("未设置JIMENG_SESSION_ID环境变量")
        
        # 宽高比映射
        size_map = {
            '16:9': (1792, 1024),
            '1:1': (1024, 1024),
            '9:16': (1024, 1792)
        }
        width, height = size_map.get(aspect_ratio, (1792, 1024))
        
        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}"
        
        url = "https://jimeng.jianying.com/jimeng/v1/api/ai_painting/complete"
        # 使用 Cookie 认证
        headers = {
            "Cookie": f"sessionid={self.jimeng_session_id}; sessionid_ss={self.jimeng_session_id}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://jimeng.jianying.com/ai-tool/image/generate",
            "Origin": "https://jimeng.jianying.com"
        }
        
        data = {
            "model": self.jimeng_model,
            "prompt": full_prompt,
            "width": width,
            "height": height,
            "sample_strength": 0.7
        }
        
        for attempt in range(max_retries + 1):
            try:
                response = requests.post(url, headers=headers, json=data, timeout=60)
                response.raise_for_status()
                
                result = response.json()
                if 'data' in result and 'images' in result['data'] and result['data']['images']:
                    image_url = result['data']['images'][0]['url']
                    return image_url, self.jimeng_model
                else:
                    raise ValueError(f"即梦API返回格式错误: {result}")
                    
            except Exception as e:
                if attempt < max_retries:
                    time.sleep(2)  # 重试前等待
                    continue
                else:
                    # 尝试打印响应内容以便调试
                    try:
                        error_text = response.text[:200]
                    except:
                        error_text = str(e)
                    raise Exception(f"即梦API失败: {e} | Response: {error_text}")
        
    def _generate_yunwu(self, visual_strategy, caption, aspect_ratio, max_retries):
        """
        使用 Yunwu API (Gemini 2.0 Flash Image Generation)
        """
        api_key = os.environ.get('YUNWU_API_KEY')
        if not api_key:
            raise ValueError("未设置 YUNWU_API_KEY 环境变量")
            
        base_url = os.environ.get('YUNWU_BASE_URL', 'https://yunwu.ai')
        # Yunwu 可能使用 v1 或 v1beta，通常兼容 OpenAI 或 Google 格式
        # 尝试使用 Google 格式的 endpoint
        model = "gemini-2.5-flash-image-preview"
        url = f"{base_url}/v1beta/models/{model}:generateContent"
        
        # 宽高比处理
        aspect_ratio_text = "Aspect ratio: 16:9"
        if aspect_ratio == '1:1':
            aspect_ratio_text = "Aspect ratio: 1:1"
        elif aspect_ratio == '9:16':
            aspect_ratio_text = "Aspect ratio: 9:16"

        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. {aspect_ratio_text}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}. {aspect_ratio_text}"

        print(f"🎨 Yunwu (Gemini Flash) 生成中...")
        
        params = {
            "key": api_key
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "contents": [{
                "parts": [{
                    "text": full_prompt
                }]
            }]
        }

        for attempt in range(max_retries + 1):
            try:
                response = requests.post(url, params=params, headers=headers, json=data, timeout=60)
                
                if response.status_code != 200:
                    raise Exception(f"Yunwu API Error {response.status_code}: {response.text[:200]}")
                
                result = response.json()
                
                # 解析响应
                if 'candidates' in result and result['candidates']:
                    candidate = result['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        for part in candidate['content']['parts']:
                            if 'inlineData' in part:
                                b64_image = part['inlineData']['data']
                                
                                # 解码并保存
                                import base64
                                image_data = base64.b64decode(b64_image)
                                temp_filename = f"/tmp/yunwu_flash_{int(time.time())}.jpeg"
                                with open(temp_filename, 'wb') as f:
                                    f.write(image_data)
                                    
                                return f"file://{temp_filename}", "yunwu-gemini-flash"
                                
                    raise ValueError(f"未在响应中找到图片数据: {result}")
                else:
                    raise ValueError(f"Yunwu API 返回格式错误: {result}")

            except Exception as e:
                if attempt < max_retries:
                    print(f"⚠️  Yunwu API 失败: {e}")
                    time.sleep(2)
                    continue
                else:
                    raise e

    def _generate_gemini(self, visual_strategy, caption, aspect_ratio, max_retries):
        """
        使用 Gemini 2.0 Flash Image Generation (REST API)
        支持官方 API 和第三方中转 (如 yunwu.ai)
        """
        if not self.gemini_api_key:
            raise ValueError("未设置GEMINI_API_KEY环境变量")
            
        # 获取 Base URL，默认为官方 API
        # 如果使用 yunwu.ai，可能是 https://api.yunwu.ai/v1beta
        base_url = os.environ.get('GEMINI_BASE_URL', 'https://generativelanguage.googleapis.com')
        model = "gemini-2.5-flash-image-preview"
        
        url = f"{base_url}/v1beta/models/{model}:generateContent"
        
        # 宽高比处理 (Gemini 生图通过提示词控制，或者有参数？)
        # 目前 Gemini 2.0 Flash Image Preview 文档显示的示例主要是 generateContent
        # 我们在提示词中显式加入宽高比要求
        aspect_ratio_text = "Aspect ratio: 16:9"
        if aspect_ratio == '1:1':
            aspect_ratio_text = "Aspect ratio: 1:1"
        elif aspect_ratio == '9:16':
            aspect_ratio_text = "Aspect ratio: 9:16"

        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. {aspect_ratio_text}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}. {aspect_ratio_text}"

        print(f"🎨 Gemini Flash 生成中... Model: {model}")
        
        params = {
            "key": self.gemini_api_key
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "contents": [{
                "parts": [{
                    "text": full_prompt
                }]
            }],
            "generationConfig": {
                "responseMimeType": "image/jpeg"
            }
        }

        for attempt in range(max_retries + 1):
            try:
                response = requests.post(url, params=params, headers=headers, json=data, timeout=60)
                
                if response.status_code != 200:
                    error_msg = f"Gemini API Error {response.status_code}: {response.text[:200]}"
                    raise Exception(error_msg)
                
                result = response.json()
                
                # 解析响应
                # 结构通常是 candidates[0].content.parts[0].inlineData.data (Base64)
                if 'candidates' in result and result['candidates']:
                    candidate = result['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        for part in candidate['content']['parts']:
                            if 'inlineData' in part:
                                b64_image = part['inlineData']['data']
                                
                                # 解码并保存
                                import base64
                                image_data = base64.b64decode(b64_image)
                                temp_filename = f"/tmp/gemini_flash_{int(time.time())}.jpeg"
                                with open(temp_filename, 'wb') as f:
                                    f.write(image_data)
                                    
                                return f"file://{temp_filename}", "gemini-2.0-flash"
                                
                    raise ValueError(f"未在响应中找到图片数据: {result}")
                else:
                    raise ValueError(f"Gemini API 返回格式错误: {result}")

            except Exception as e:
                if attempt < max_retries:
                    print(f"⚠️  Gemini Flash 失败: {e}")
                    time.sleep(2)
                    continue
                else:
                    # 如果官方 API 失败，尝试回退到 Vertex AI
                    print(f"⚠️  Gemini Flash 最终失败，尝试 Vertex AI...")
                    return self._generate_vertex_rest(visual_strategy, caption, aspect_ratio, max_retries)

    def _generate_vertex_rest(self, visual_strategy, caption, aspect_ratio, max_retries):
        """使用 Vertex AI REST API (通过 API Key 调用)"""
        project_id = os.environ.get('GOOGLE_CLOUD_PROJECT')
        if not project_id:
            raise ValueError("未设置 GOOGLE_CLOUD_PROJECT")
            
        location = os.environ.get('GOOGLE_CLOUD_LOCATION', 'us-central1')
        model_name = "imagen-3.0-generate-001"
        
        url = f"https://{location}-aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/publishers/google/models/{model_name}:predict"
        
        # 宽高比映射
        aspect_ratio_map = {
            '16:9': '16:9',
            '1:1': '1:1',
            '9:16': '9:16'
        }
        ar = aspect_ratio_map.get(aspect_ratio, '16:9')

        # 构建提示词
        style_prompt = "Black and white pen and ink sketch, loose confident strokes, intentional white space, New Yorker magazine illustration style, minimalist, elegant"
        if caption:
            full_prompt = f"{visual_strategy}. {style_prompt}. Chinese caption at bottom: {caption}"
        else:
            full_prompt = f"{visual_strategy}. {style_prompt}"

        print(f"🎨 Vertex REST API 生成中... Project: {project_id}")
        
        headers = {
            "Content-Type": "application/json"
        }
        
        # 如果有 API Key，加到 URL
        params = {}
        if self.gemini_api_key:
            params['key'] = self.gemini_api_key
        else:
            # 如果没有 API Key，可能需要 Access Token (但这里主要为了支持 API Key)
            pass

        data = {
            "instances": [
                {
                    "prompt": full_prompt
                }
            ],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": ar,
                "personGeneration": "allow_adult",
                "safetyFilterLevel": "block_some"
            }
        }

        for attempt in range(max_retries + 1):
            try:
                response = requests.post(url, params=params, headers=headers, json=data, timeout=60)
                
                # 检查是否需要认证 (401)
                if response.status_code == 401:
                    raise Exception("API Key 无效或缺少权限 (401 Unauthorized)")
                
                response.raise_for_status()
                result = response.json()
                
                # 解析 Vertex AI 响应
                # 格式通常是: { "predictions": [ "base64_string" ] }
                if 'predictions' in result and result['predictions']:
                    b64_image = result['predictions'][0]
                    
                    # 解码并保存到临时文件
                    import base64
                    image_data = base64.b64decode(b64_image)
                    temp_filename = f"/tmp/vertex_rest_{int(time.time())}.png"
                    with open(temp_filename, 'wb') as f:
                        f.write(image_data)
                        
                    return f"file://{temp_filename}", "vertex-rest-imagen"
                else:
                    raise ValueError(f"Vertex API 返回格式错误: {result}")

            except Exception as e:
                if attempt < max_retries:
                    print(f"⚠️  Vertex REST 失败: {e}")
                    time.sleep(2)
                    continue
                else:
                    raise e
    
    def save_image(self, image_url, output_path):
        """
        下载并保存图片
        
        参数:
            image_url: 图片URL (http/https 或 file://)
            output_path: 保存路径
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 处理本地文件协议
        if image_url.startswith('file://'):
            import shutil
            source_path = image_url[7:]  # 去掉 file://
            shutil.copy2(source_path, output_path)
            # 可选：删除临时文件
            # os.remove(source_path)
            return str(output_path)
            
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        return str(output_path)


if __name__ == "__main__":
    # 测试代码
    generator = ImageGenerator(provider='jimeng')
    try:
        image_url, provider = generator.generate_newyorker_style(
            visual_strategy="A cat sitting on a windowsill, looking outside",
            caption="窗台上的猫",
            aspect_ratio='16:9'
        )
        print(f"✅ 生成成功: {image_url}")
        print(f"   使用提供商: {provider}")
    except Exception as e:
        print(f"❌ 生成失败: {e}")
