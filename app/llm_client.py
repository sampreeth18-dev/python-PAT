"""LLM Client for generating code fix suggestions"""
import json
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod
from app.config import settings


class LLMProvider(ABC):
    """Base class for LLM providers"""
    
    @abstractmethod
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion for an issue"""
        pass
    
    @abstractmethod
    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze an issue and return structured analysis"""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT-based LLM provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize OpenAI provider"""
        try:
            import openai
            self.openai = openai
            self.api_key = api_key or settings.openai_api_key
            if not self.api_key:
                raise ValueError("OpenAI API key not provided")
            self.client = openai.OpenAI(api_key=self.api_key)
        except ImportError:
            raise ImportError("openai package not installed. Install with: pip install openai")
    
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using OpenAI"""
        prompt = self._build_prompt(issue_description, code_context)
        
        response = self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert software engineer. Analyze GitHub issues and provide clear, concise code fix suggestions."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=1500
        )
        
        return response.choices[0].message.content
    
    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze issue and return structured analysis"""
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:
1. summary: brief summary of the issue
2. root_cause: identified root cause
3. severity: severity level (low, medium, high, critical)
4. affected_areas: list of code areas that might be affected
5. suggested_approach: approach to fix the issue

Issue:
{issue_text}

Respond with valid JSON only."""
        
        response = self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert code analyzer. Return only valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.5,
            max_tokens=1000
        )
        
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError:
            return {"error": "Failed to parse analysis response", "raw": response.choices[0].message.content}
    
    @staticmethod
    def _build_prompt(issue_description: str, code_context: Optional[str] = None) -> str:
        """Build prompt for fix suggestion"""
        prompt = f"""You are helping to fix a GitHub issue. Please analyze the issue and provide:
1. Root cause analysis
2. Proposed code fix with implementation details
3. Testing recommendations
4. Any potential edge cases to consider

Issue Description:
{issue_description}"""
        
        if code_context:
            prompt += f"""

Relevant Code Context:
{code_context}"""
        
        prompt += "\n\nPlease provide a clear, actionable fix suggestion."
        return prompt


class AnthropicProvider(LLMProvider):
    """Anthropic Claude-based LLM provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Anthropic provider"""
        try:
            import anthropic
            self.anthropic = anthropic
            self.api_key = api_key or settings.anthropic_api_key
            if not self.api_key:
                raise ValueError("Anthropic API key not provided")
            self.client = anthropic.Anthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError("anthropic package not installed. Install with: pip install anthropic")
    
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using Claude"""
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        
        message = self.client.messages.create(
            model="claude-3-sonnet-20240229",
            max_tokens=1500,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        return message.content[0].text
    
    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze issue and return structured analysis"""
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:
1. summary: brief summary of the issue
2. root_cause: identified root cause
3. severity: severity level (low, medium, high, critical)
4. affected_areas: list of code areas that might be affected
5. suggested_approach: approach to fix the issue

Issue:
{issue_text}

Respond with valid JSON only."""
        
        message = self.client.messages.create(
            model="claude-3-sonnet-20240229",
            max_tokens=1000,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        try:
            return json.loads(message.content[0].text)
        except json.JSONDecodeError:
            return {"error": "Failed to parse analysis response", "raw": message.content[0].text}


class OllamaProvider(LLMProvider):
    """Local Ollama-based LLM provider"""
    
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        """Initialize Ollama provider"""
        import requests
        self.requests = requests
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_model
    
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using local Ollama"""
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        
        response = self.requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
        )
        
        if response.status_code == 200:
            return response.json().get("response", "No response generated")
        else:
            raise ValueError(f"Ollama API error: {response.status_code}")


class GeminiProvider(LLMProvider):
    """Google Gemini API provider"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None):
        import requests
        self.requests = requests
        self.api_key = api_key or settings.gemini_api_key
        self.base_url = base_url or settings.gemini_base_url
        self.model = model or settings.gemini_model
        if not self.api_key:
            raise ValueError("Gemini API key not provided")

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-goog-api-key": self.api_key,
        }

    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using Google Gemini"""
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        }
        
        try:
            url = f"{self.base_url.rstrip('/')}/models/{self.model}:generateContent"
            resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=30)
            
            if resp.status_code == 200:
                try:
                    data = resp.json()
                except ValueError:
                    text = resp.text.strip()
                    return text or "No response generated"
                
                # Gemini response format: candidates[0].content.parts[0].text
                if isinstance(data, dict):
                    candidates = data.get("candidates", [])
                    if candidates and len(candidates) > 0:
                        content = candidates[0].get("content", {})
                        parts = content.get("parts", [])
                        if parts and len(parts) > 0:
                            text = parts[0].get("text")
                            if text:
                                return str(text)
                
                return f"Gemini returned unexpected format: {str(data)[:200]}"
            else:
                body = resp.text.strip()[:500]
                return f"Gemini API error {resp.status_code}: {body}"
                
        except Exception as e:
            return f"Gemini request failed: {str(e)}"

    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze issue and return structured analysis using Gemini"""
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:
1. summary: brief summary of the issue
2. root_cause: identified root cause
3. severity: severity level (low, medium, high, critical)
4. affected_areas: list of code areas that might be affected
5. suggested_approach: approach to fix the issue

Issue:
{issue_text}

Respond with valid JSON only."""
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        }
        
        try:
            url = f"{self.base_url.rstrip('/')}/models/{self.model}:generateContent"
            resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=30)
            
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates and len(candidates) > 0:
                    content = candidates[0].get("content", {})
                    parts = content.get("parts", [])
                    if parts and len(parts) > 0:
                        text = parts[0].get("text")
                        if text:
                            try:
                                return json.loads(text)
                            except json.JSONDecodeError:
                                return {"error": "Failed to parse JSON response", "raw": text}
                
                return {"error": "Unexpected response format", "raw": str(data)[:200]}
            else:
                return {"error": f"Gemini API error {resp.status_code}", "detail": resp.text[:300]}
                
        except Exception as e:
            return {"error": "Gemini request failed", "detail": str(e)}


class YepAPIProvider(LLMProvider):
    """YepAPI provider for advanced LLM models"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None):
        import requests
        self.requests = requests
        self.api_key = api_key or settings.yepapi_api_key
        self.base_url = base_url or settings.yepapi_base_url
        self.model = model or settings.yepapi_model
        if not self.api_key:
            raise ValueError("YepAPI API key not provided")

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using YepAPI"""
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert software engineer. Analyze GitHub issues and provide clear, concise code fix suggestions."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1500,
            "temperature": 0.7,
        }
        
        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=30)
            
            if resp.status_code == 200:
                try:
                    data = resp.json()
                except ValueError:
                    text = resp.text.strip()
                    return text or "No response generated"
                
                # YepAPI uses standard OpenAI-compatible format
                if isinstance(data, dict):
                    choices = data.get("choices", [])
                    if choices and len(choices) > 0:
                        message = choices[0].get("message", {})
                        text = message.get("content")
                        if text:
                            return str(text)
                
                return f"YepAPI returned unexpected format: {str(data)[:200]}"
            else:
                body = resp.text.strip()[:500]
                return f"YepAPI error {resp.status_code}: {body}"
                
        except Exception as e:
            return f"YepAPI request failed: {str(e)}"

    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze issue and return structured analysis using YepAPI"""
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:
1. summary: brief summary of the issue
2. root_cause: identified root cause
3. severity: severity level (low, medium, high, critical)
4. affected_areas: list of code areas that might be affected
5. suggested_approach: approach to fix the issue

Issue:
{issue_text}

Respond with valid JSON only."""
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert code analyzer. Return only valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.5,
        }
        
        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=30)
            
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices and len(choices) > 0:
                    message = choices[0].get("message", {})
                    text = message.get("content")
                    if text:
                        try:
                            return json.loads(text)
                        except json.JSONDecodeError:
                            return {"error": "Failed to parse JSON response", "raw": text}
                
                return {"error": "Unexpected response format", "raw": str(data)[:200]}
            else:
                return {"error": f"YepAPI error {resp.status_code}", "detail": resp.text[:300]}
                
        except Exception as e:
            return {"error": "YepAPI request failed", "detail": str(e)}


class OpencodeProvider(LLMProvider):
    """Opencode.ai provider for minimax and other models"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None):
        import requests

        self.requests = requests
        self.api_key = api_key or settings.opencode_api_key
        self.base_url = base_url or settings.opencode_base_url
        self.model = model or settings.opencode_model
        if not self.api_key:
            raise ValueError("Opencode API key not provided")

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion using Opencode/Minimax API"""
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        
        # Minimax /v1 API expects this format
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert software engineer. Analyze GitHub issues and provide clear, concise code fix suggestions."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1500,
            "temperature": 0.7,
        }
        
        # Try endpoints in order - /v1 endpoints are typically the modern API
        endpoints = ["/text/generation", "/chat/completions", "/completions", "/generate"]
        last_exc = None
        
        for ep in endpoints:
            try:
                url = f"{self.base_url.rstrip('/')}{ep}"
                resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=15)
                
                # Success response
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                    except ValueError:
                        text = resp.text.strip()
                        return text or "No response generated"
                    
                    # Check common response field names for Minimax/Opencode
                    text = None
                    if isinstance(data, dict):
                        # Try multiple field names - Minimax uses 'reply'
                        for key in ("reply", "choices", "text", "response", "output", "result", "generated_text", "content"):
                            val = data.get(key)
                            if not val:
                                continue
                            
                            if isinstance(val, list) and val:
                                # Handle list format (choices array or reply array)
                                item = val[0]
                                if isinstance(item, dict):
                                    text = item.get("text") or item.get("message", {}).get("content") or item.get("content")
                                elif isinstance(item, str):
                                    text = item
                            elif isinstance(val, str) and val.strip():
                                text = val
                            
                            if text:
                                break
                    
                    if text:
                        return str(text)
                    
                    # Return diagnostic info if no text found
                    keys = list(data.keys()) if isinstance(data, dict) else []
                    return f"Opencode returned 200 but no recognized text field. Keys: {keys}"
                
                # Non-200 status - only log, don't return yet
                if resp.status_code in (404, 405, 415):
                    continue  # Try next endpoint
                
                # Other error status
                body = resp.text.strip()[:300]
                return f"Opencode API error {resp.status_code}: {body}"
                
            except Exception as e:
                last_exc = e
                continue
        
        # All endpoints exhausted
        if last_exc:
            return f"Opencode request failed: {str(last_exc)}"
        return "Opencode API not responding - all endpoints tried failed"

    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Analyze issue and return structured analysis"""
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:
1. summary: brief summary of the issue
2. root_cause: identified root cause
3. severity: severity level (low, medium, high, critical)
4. affected_areas: list of code areas that might be affected
5. suggested_approach: approach to fix the issue

Issue:
{issue_text}

Respond with valid JSON only."""
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert code analyzer. Return only valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.5,
        }
        
        endpoints = ["/text/generation", "/chat/completions", "/completions", "/generate"]
        
        for ep in endpoints:
            try:
                url = f"{self.base_url.rstrip('/')}{ep}"
                resp = self.requests.post(url, json=payload, headers=self._headers(), timeout=15)
                
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                    except ValueError:
                        return {"error": "Opencode returned non-JSON response", "raw": resp.text}
                    
                    # Extract text from response
                    text = None
                    if isinstance(data, dict):
                        for key in ("reply", "choices", "text", "response", "output", "result", "generated_text", "content"):
                            val = data.get(key)
                            if not val:
                                continue
                            
                            if isinstance(val, list) and val:
                                item = val[0]
                                if isinstance(item, dict):
                                    text = item.get("text") or item.get("message", {}).get("content") or item.get("content")
                                elif isinstance(item, str):
                                    text = item
                            elif isinstance(val, str) and val.strip():
                                text = val
                            
                            if text:
                                break
                    
                    if not text:
                        return {"error": "Empty response from Opencode", "raw": data}
                    
                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        return {"error": "Failed to parse analysis response", "raw": text}
                    
                elif resp.status_code in (404, 405, 415):
                    continue  # Try next endpoint
                    
            except Exception as e:
                continue
        
        return {"error": "Failed to reach Opencode API - all endpoints tried"}


class LLMClient:
    """Main LLM client that routes to appropriate provider"""
    
    def __init__(self, provider: Optional[str] = None):
        """Initialize LLM client with specified provider"""
        self.provider_name = provider or settings.llm_provider
        self.provider = self._initialize_provider()
    
    def _initialize_provider(self) -> LLMProvider:
        """Initialize the appropriate LLM provider"""
        if self.provider_name == "openai":
            return OpenAIProvider()
        elif self.provider_name == "anthropic":
            return AnthropicProvider()
        elif self.provider_name == "ollama":
            return OllamaProvider()
        elif self.provider_name in ("opencode", "opencode.ai"):
            return OpencodeProvider()
        elif self.provider_name in ("yepapi", "yep"):
            return YepAPIProvider()
        elif self.provider_name in ("gemini", "google"):
            return GeminiProvider()
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider_name}")
    
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion with provider error handling"""
        try:
            return self.provider.generate_fix_suggestion(issue_description, code_context)
        except Exception as e:
            return f"LLM provider error: {str(e)}"
    
    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Generate structured issue analysis with provider error handling"""
        try:
            return self.provider.generate_analysis(issue_text)
        except Exception as e:
            return {"error": "LLM provider error", "detail": str(e)}
