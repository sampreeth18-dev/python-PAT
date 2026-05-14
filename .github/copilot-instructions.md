# GitHub Issue Analyzer with LLM Code Fix Suggestions

This project helps analyze GitHub issues and suggests code fixes using AI/LLM models.

## Project Overview
- **Purpose**: Automated GitHub issue analysis and code fix suggestions
- **Language**: Python 3.9+
- **Framework**: FastAPI
- **LLM Support**: OpenAI API, Anthropic Claude, or local Ollama
- **GitHub Integration**: PyGithub library

## Key Features
- Connect to any GitHub repository
- Fetch and analyze issues
- Generate code fix suggestions using LLM
- REST API for easy integration

## Setup Steps
1. Install dependencies: `pip install -r requirements.txt`
2. Configure environment variables in `.env`
3. Run: `python -m uvicorn app.main:app --reload`
4. Access API at `http://localhost:8000`

## Status
- [x] Verify copilot-instructions.md exists
- [x] Get project setup information
- [x] Scaffold the project structure
- [x] Customize project files
- [x] Install extensions if needed
- [x] Test project compilation
- [x] Create and run tasks
- [x] Update documentation
- [x] Project complete & ready

## Project Setup Complete
- FastAPI application is configured and running
- All dependencies installed and tested
- GitHub integration module implemented
- LLM client with support for OpenAI, Anthropic, and Ollama
- REST API with full documentation at `/docs`
- Ready for development and deployment
