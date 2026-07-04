import pytest
from unittest.mock import patch, MagicMock
from services.ollama_service import OllamaService, ollama_service

def test_ollama_service_check_connection():
    service = OllamaService()
    
    with patch('requests.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"models": []}
        mock_get.return_value = mock_response
        
        result = service.check_connection()
        assert result.get("connected") == True
        
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        result = service.check_connection()
        assert result.get("connected") == False

def test_ollama_service_list_models():
    service = OllamaService()
    
    with patch('requests.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "models": [
                {"name": "qwen2.5:7b"},
                {"name": "nomic-embed-text"}
            ]
        }
        mock_get.return_value = mock_response
        
        models = service.get_installed_models()
        assert isinstance(models, list)
        assert "qwen2.5:7b" in models

def test_ollama_service_generate():
    service = OllamaService()
    
    with patch('requests.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"model": "qwen2.5:7b", "created_at": "...", "response": "测试响应", "done": True}
        mock_post.return_value = mock_response
        
        response = service.generate("测试问题")
        assert response is not None
        assert isinstance(response, str)
        assert response == "测试响应"

def test_ollama_service_embed():
    service = OllamaService()
    
    with patch('requests.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_embedding = [0.1] * 768
        mock_response.json.return_value = {"embedding": mock_embedding}
        mock_post.return_value = mock_response
        
        embedding = service.embed("测试文本")
        assert isinstance(embedding, list)
        assert len(embedding) == 768

def test_ollama_service_generate_json():
    service = OllamaService()
    
    with patch('requests.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"model": "qwen2.5:7b", "response": '{"key": "value"}', "done": True}
        mock_post.return_value = mock_response
        
        response = service.generate_json("生成JSON")
        assert isinstance(response, dict)
        assert response["key"] == "value"

def test_ollama_service_singleton():
    assert ollama_service is not None
    assert isinstance(ollama_service, OllamaService)