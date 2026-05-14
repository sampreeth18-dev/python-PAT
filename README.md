# GitHub Issue Analyzer with LLM Code Fix Suggestions

Automated GitHub issue analysis tool that suggests code fixes using AI/LLM models. Connect to any GitHub repository, fetch issues, and get intelligent fix suggestions powered by OpenAI, Anthropic Claude, or local Ollama models.

## Features

- 🔌 **GitHub Integration**: Connect to any public or private repository
- 🤖 **Multiple LLM Support**: OpenAI GPT, Anthropic Claude, or local Ollama
- 📊 **Issue Analysis**: Automatic issue categorization and severity assessment
- 💡 **Code Fix Suggestions**: Get detailed fix recommendations with implementation details
- 📡 **REST API**: FastAPI-powered API for easy integration
- 🔍 **Code Context Support**: Provide relevant code snippets for better suggestions
- 📈 **Batch Processing**: Analyze multiple issues at once
- 📝 **Issue Details**: Access full issue information, comments, and history

## Project Structure

```
.
├── app/
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # FastAPI application and routes
│   ├── config.py                # Configuration management
│   ├── github_client.py         # GitHub API integration
│   └── llm_client.py            # LLM provider implementations
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore rules
└── README.md                    # This file
```

## Requirements

- Python 3.9 or higher
- pip (Python package manager)

## Installation

### 1. Clone or Setup the Project

```bash
cd "d:\python project"
```

### 2. Create Virtual Environment (Recommended)

```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```env
# GitHub Configuration
GITHUB_TOKEN=your_github_token_here

# Choose one LLM provider:

# For OpenAI
OPENAI_API_KEY=your_openai_key_here

# For Anthropic Claude
ANTHROPIC_API_KEY=your_anthropic_key_here

# For local Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# LLM Provider (options: openai, anthropic, ollama)
LLM_PROVIDER=openai
```

## Getting API Keys

### GitHub Token
1. Go to https://github.com/settings/tokens
2. Click "Generate new token"
3. Select scopes: `repo` (full control of private repositories)
4. Copy the token and add to `.env`

### OpenAI API Key
1. Visit https://platform.openai.com/api-keys
2. Create a new API key
3. Add to `.env` as `OPENAI_API_KEY`

### Anthropic API Key
1. Visit https://console.anthropic.com/keys
2. Create a new API key
3. Add to `.env` as `ANTHROPIC_API_KEY`

### Local Ollama
1. Install Ollama from https://ollama.ai
2. Run: `ollama serve`
3. In another terminal: `ollama pull mistral` (or another model)
4. Update `OLLAMA_BASE_URL` if not running on localhost:11434

## Running the Application

### Start the API Server

```bash
python -m uvicorn app.main:app --reload
```

The server will start at `http://localhost:8000`

### Access the API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## API Endpoints

### Health Check
```
GET /health
```
Check API status and configured LLM provider.

### Repository Information
```
POST /api/repositories/info
Content-Type: application/json

{
  "repo_name": "owner/repository"
}
```

### List Issues
```
GET /api/repositories/{owner}/{repo}/issues?state=open&limit=10
```

Get all issues from a repository.

**Query Parameters:**
- `state`: `open`, `closed`, or `all` (default: `open`)
- `limit`: Maximum number of issues (default: 10)

### Get Issue Details
```
GET /api/repositories/{owner}/{repo}/issues/{issue_number}
```

Get detailed information about a specific issue including comments.

### Analyze Single Issue
```
POST /api/analyze/issue
Content-Type: application/json

{
  "repo_name": "owner/repository",
  "issue_number": 123,
  "code_context": "optional relevant code snippet"
}
```

Analyze a single GitHub issue and get fix suggestions.

### Analyze Multiple Issues
```
POST /api/analyze/batch
Content-Type: application/json

{
  "repo_name": "owner/repository",
  "state": "open",
  "limit": 5,
  "code_context": "optional code context"
}
```

Analyze multiple issues from a repository at once.

### Analyze Custom Issue
```
POST /api/analyze/custom?issue_text=...&code_context=...
```

Analyze a custom issue text (not from GitHub).

### List Repository Files
```
GET /api/repositories/{owner}/{repo}/files?path=src
```

List files in a repository directory.

### Get File Content
```
GET /api/repositories/{owner}/{repo}/file-content?file_path=src/main.py
```

Get the content of a specific file.

## Usage Examples

### Example 1: Analyze an Issue from GitHub

```bash
curl -X POST "http://localhost:8000/api/analyze/issue" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "facebook/react",
    "issue_number": 1234
  }'
```

### Example 2: Batch Analyze Issues

```bash
curl -X POST "http://localhost:8000/api/analyze/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "python/cpython",
    "state": "open",
    "limit": 3,
    "code_context": "Python interpreter related code"
  }'
```

### Example 3: Analyze with Code Context

```bash
curl -X POST "http://localhost:8000/api/analyze/issue" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "owner/repo",
    "issue_number": 42,
    "code_context": "def buggy_function():\n    return 1 / 0  # Division by zero"
  }'
```

### Example 4: Using Python Requests

```python
import requests

url = "http://localhost:8000/api/analyze/issue"
payload = {
    "repo_name": "torvalds/linux",
    "issue_number": 5000,
    "code_context": "relevant kernel code"
}

response = requests.post(url, json=payload)
result = response.json()

print(f"Issue: {result['issue_title']}")
print(f"Analysis: {result['analysis']}")
print(f"Fix Suggestion: {result['fix_suggestion']}")
```

## Response Format

### Issue Analysis Response

```json
{
  "issue_id": 123,
  "issue_title": "Bug: IndexError on empty list",
  "issue_body": "When processing an empty list, the application crashes...",
  "analysis": {
    "summary": "IndexError when accessing list elements without bounds checking",
    "root_cause": "Missing null/empty check before list access",
    "severity": "high",
    "affected_areas": ["list processing", "data validation"],
    "suggested_approach": "Add bounds checking before accessing list elements"
  },
  "fix_suggestion": "Add a check 'if not my_list: return' before accessing list[0]...",
  "llm_provider": "openai"
}
```

## Supported LLM Models

### OpenAI
- GPT-3.5 Turbo (default)
- GPT-4 (if available)

### Anthropic
- Claude 3 Sonnet (default)
- Claude 3 Opus
- Claude 3 Haiku

### Ollama (Local)
- mistral
- llama2
- neural-chat
- Any other Ollama-supported model

## Configuring Different LLM Providers

### Switch to Anthropic Claude

```env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=your_key_here
```

### Switch to Local Ollama

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral
```

## Performance Tips

1. **Cache Repository Details**: Store repo info locally to reduce API calls
2. **Batch Processing**: Analyze multiple issues at once instead of individually
3. **Code Context**: Only include relevant code for better and faster suggestions
4. **Model Selection**: Use faster models (gpt-3.5-turbo) for quick suggestions

## Troubleshooting

### Error: "GitHub token not provided"
- Ensure `GITHUB_TOKEN` is set in `.env`
- Check GitHub settings for token expiration

### Error: "OpenAI API key not provided"
- Verify `OPENAI_API_KEY` is in `.env`
- Check API key validity at OpenAI dashboard

### Error: "Failed to connect to Ollama"
- Ensure Ollama is running: `ollama serve`
- Check `OLLAMA_BASE_URL` configuration
- Verify required model is pulled: `ollama pull mistral`

### API Returns Empty Results
- Check if the repository is public
- Verify GitHub token has appropriate permissions
- Check issue numbers are valid

## Development

### Running Tests (When Added)

```bash
pytest tests/
```

### Code Quality

Install development dependencies:

```bash
pip install black pylint flake8
```

Format code:

```bash
black app/
```

Lint code:

```bash
pylint app/
```

## Next Steps

- [ ] Add user authentication/authorization
- [ ] Create web UI dashboard
- [ ] Add caching layer (Redis)
- [ ] Implement rate limiting
- [ ] Add database for storing analysis history
- [ ] Create Docker containers
- [ ] Add comprehensive test suite
- [ ] Support for pull request analysis
- [ ] Webhook integration for real-time updates

## License

MIT License - Free to use and modify

## Contributing

Contributions are welcome! Please feel free to:
- Report bugs
- Suggest improvements
- Submit pull requests

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review API documentation at `/docs`
3. Check project issues on GitHub

## Disclaimer

This tool is designed to suggest code fixes. Always review and test suggestions before implementing in production code.
