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
            return {"error": "Failed to parse analysis response"}
    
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
            return {"error": "Failed to parse analysis response"}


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
        prompt = OpenAIProvider._build_prompt(issue_description, code_context)
        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": 1500,
            "temperature": 0.7,
        }

        resp = self.requests.post(f"{self.base_url}/v1/generate", json=payload, headers=self._headers())
        if resp.status_code == 200:
            data = resp.json()
            # Try common response fields
            return data.get("text") or data.get("response") or data.get("output", "No response generated")
        else:
            raise ValueError(f"Opencode API error: {resp.status_code} {resp.text}")

    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        prompt = f"""Analyze the following GitHub issue and provide a JSON response with:\n1. summary: brief summary of the issue\n2. root_cause: identified root cause\n3. severity: severity level (low, medium, high, critical)\n4. affected_areas: list of code areas that might be affected\n5. suggested_approach: approach to fix the issue\n\nIssue:\n{issue_text}\n\nRespond with valid JSON only."""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": 1000,
            "temperature": 0.5,
        }

        resp = self.requests.post(f"{self.base_url}/v1/generate", json=payload, headers=self._headers())
        if resp.status_code == 200:
            try:
                data = resp.json()
                text = data.get("text") or data.get("response") or data.get("output", "{}")
                return json.loads(text)
            except json.JSONDecodeError:
                return {"error": "Failed to parse analysis response"}
        else:
            raise ValueError(f"Opencode API error: {resp.status_code} {resp.text}")
    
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
        
        response = self.requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
        )
        
        if response.status_code == 200:
            try:
                return json.loads(response.json().get("response", "{}"))
            except json.JSONDecodeError:
                return {"error": "Failed to parse analysis response"}
        else:
            raise ValueError(f"Ollama API error: {response.status_code}")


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
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider_name}")
    
    def generate_fix_suggestion(self, issue_description: str, code_context: Optional[str] = None) -> str:
        """Generate code fix suggestion"""
        return self.provider.generate_fix_suggestion(issue_description, code_context)
    
    def generate_analysis(self, issue_text: str) -> Dict[str, Any]:
        """Generate structured issue analysis"""
        return self.provider.generate_analysis(issue_text)
