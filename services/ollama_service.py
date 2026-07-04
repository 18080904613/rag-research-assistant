import requests
import json
import logging
import time
from typing import List, Optional, Dict, Any
from services.config import config

logger = logging.getLogger(__name__)

class OllamaService:
    def __init__(self):
        self.base_url = config.OLLAMA_BASE_URL
        self.llm_model = config.OLLAMA_LLM_MODEL
        self.embedding_model = config.OLLAMA_EMBEDDING_MODEL
        self.timeout = config.OLLAMA_TIMEOUT
        self.temperature = config.OLLAMA_TEMPERATURE
        self.max_tokens = config.OLLAMA_MAX_TOKENS
    
    def check_connection(self) -> Dict[str, Any]:
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                return {"connected": True}
            return {"connected": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"connected": False, "error": str(e)}
    
    def pull_model(self, model_name: str) -> bool:
        """拉取模型从Ollama，返回是否成功"""
        try:
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name, "stream": False},
                timeout=self.timeout * 10  # 模型下载可能需要较长时间
            )
            if response.status_code == 200:
                logger.info(f"模型拉取成功: {model_name}")
                return True
            else:
                logger.error(f"模型拉取失败: {response.status_code}, {response.text}")
                return False
        except Exception as e:
            logger.error(f"模型拉取错误: {e}")
            return False

    def get_installed_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
        except Exception as e:
            logger.error(f"获取已安装模型失败: {e}")
        return []

    def get_model_info(self, model_name: str) -> Dict[str, Any]:
        try:
            response = requests.post(
                f"{self.base_url}/api/show",
                json={"name": model_name},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                size_bytes = data.get("size", 0)
                modified_at = data.get("modified_at", "")
                return {
                    "name": model_name,
                    "size": size_bytes,
                    "size_gb": round(size_bytes / (1024**3), 2) if size_bytes else 0,
                    "modified_at": modified_at,
                    "details": data.get("details", {})
                }
        except Exception as e:
            logger.error(f"获取模型信息失败: {model_name}, {e}")
        return {"name": model_name, "size": 0, "size_gb": 0, "modified_at": "", "details": {}}
    
    def generate(self, prompt: str, model: Optional[str] = None, 
                 temperature: Optional[float] = None, max_tokens: Optional[int] = None) -> str:
        try:
            model = model or self.llm_model
            temp = temperature if temperature is not None else self.temperature
            mt = max_tokens if max_tokens is not None else self.max_tokens
            
            payload = {
                "model": model,
                "prompt": prompt,
                "temperature": temp,
                "stream": False
            }
            if mt:
                payload["max_tokens"] = mt
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                logger.error(f"Ollama生成失败: {response.status_code}")
                return ""
        except requests.exceptions.Timeout:
            logger.error("Ollama生成超时")
            return ""
        except Exception as e:
            logger.error(f"Ollama生成错误: {e}")
            return ""
    
    def generate_with_retry(self, prompt: str, model: Optional[str] = None, 
                            temperature: Optional[float] = None, 
                            max_tokens: Optional[int] = None,
                            max_retries: int = 2) -> str:
        for attempt in range(max_retries + 1):
            result = self.generate(prompt, model, temperature, max_tokens)
            if result:
                return self._clean_json_output(result)
            if attempt < max_retries:
                logger.info(f"第{attempt+1}次尝试失败，重试中...")
                time.sleep(2)
        
        logger.error("Ollama生成重试次数已达上限")
        return ""
    
    def generate_json(self, prompt: str, model: Optional[str] = None,
                      temperature: Optional[float] = 0.1,
                      max_tokens: Optional[int] = None) -> Dict[str, Any]:
        response = self.generate_with_retry(prompt, model, temperature, max_tokens)
        
        if not response:
            return {}
        
        return self._parse_json(response)
    
    def embed(self, text: str, model: Optional[str] = None) -> List[float]:
        try:
            model = model or self.embedding_model
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": model, "prompt": text},
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("embedding", [])
            else:
                logger.error(f"Ollama嵌入失败: {response.status_code}")
                return []
        except requests.exceptions.Timeout:
            logger.error("Ollama嵌入超时")
            return []
        except Exception as e:
            logger.error(f"Ollama嵌入错误: {e}")
            return []
    
    def embed_batch(self, texts: List[str], model: Optional[str] = None) -> List[List[float]]:
        embeddings = []
        for text in texts:
            embedding = self.embed(text, model)
            embeddings.append(embedding)
        return embeddings
    
    def _clean_json_output(self, output: str) -> str:
        output = output.strip()
        if output.startswith("```json"):
            output = output.replace("```json", "").replace("```", "")
        elif output.startswith("```"):
            output = output.replace("```", "")
        return output.strip()
    
    def _parse_json(self, text: str) -> Dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.error(f"JSON解析失败: {text[:200]}")
            return {}

ollama_service = OllamaService()