"""FastAPI application for GitHub Issue Analyzer with LLM Code Fix Suggestions"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging

from app.config import settings
from app.github_client import GitHubClient
from app.llm_client import LLMClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="GitHub Issue Analyzer",
    description="Analyze GitHub issues and suggest code fixes using LLM",
    version="0.1.0"
)


# Request/Response Models
class AnalyzeIssueRequest(BaseModel):
    """Request model for analyzing a single issue"""
    repo_name: str
    issue_number: int
    code_context: Optional[str] = None


class BatchAnalyzeRequest(BaseModel):
    """Request model for analyzing multiple issues"""
    repo_name: str
    state: str = "open"
    limit: int = 5
    code_context: Optional[str] = None


class IssueAnalysisResponse(BaseModel):
    """Response model for issue analysis"""
    issue_id: int
    issue_title: str
    issue_body: str
    analysis: Dict[str, Any]
    fix_suggestion: str
    llm_provider: str


class RepositoryInfoRequest(BaseModel):
    """Request model for repository information"""
    repo_name: str


# Health Check Endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "llm_provider": settings.llm_provider
    }


@app.get("/api/debug/token", tags=["Debug"])
async def debug_token():
    """Debug endpoint returning masked token info (no secret disclosure)"""
    try:
        token_len = len(settings.github_token) if settings.github_token else 0
        return {"github_token_length": token_len, "llm_provider": settings.llm_provider}
    except Exception:
        return {"github_token_length": 0, "llm_provider": settings.llm_provider}


# GitHub Repository Endpoints
@app.post("/api/repositories/info", tags=["Repository"])
async def get_repository_info(request: RepositoryInfoRequest):
    """Get basic information about a repository"""
    try:
        github_client = GitHubClient()
        repo = github_client.get_repository(request.repo_name)
        
        return {
            "name": repo.name,
            "description": repo.description,
            "url": repo.html_url,
            "language": repo.language,
            "stars": repo.stargazers_count,
            "forks": repo.forks_count,
            "open_issues": repo.open_issues_count
        }
    except Exception as e:
        logger.error(f"Error fetching repository info: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/repositories/{repo_owner}/{repo_name}/issues", tags=["Issues"])
async def list_issues(
    repo_owner: str,
    repo_name: str,
    state: str = "open",
    limit: int = 10
):
    """List issues from a repository"""
    try:
        repo_full_name = f"{repo_owner}/{repo_name}"
        github_client = GitHubClient()
        issues = github_client.get_issues(repo_full_name, state=state, limit=limit)
        
        return {
            "total": len(issues),
            "issues": issues
        }
    except Exception as e:
        logger.error(f"Error fetching issues: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/repositories/{repo_owner}/{repo_name}/issues/{issue_number}", tags=["Issues"])
async def get_issue_details(repo_owner: str, repo_name: str, issue_number: int):
    """Get detailed information about a specific issue"""
    try:
        repo_full_name = f"{repo_owner}/{repo_name}"
        github_client = GitHubClient()
        issue_details = github_client.get_issue_details(repo_full_name, issue_number)
        
        return issue_details
    except Exception as e:
        logger.error(f"Error fetching issue details: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# Issue Analysis Endpoints
@app.post("/api/analyze/issue", tags=["Analysis"])
async def analyze_single_issue(request: AnalyzeIssueRequest):
    """Analyze a single GitHub issue and suggest fixes"""
    try:
        # Fetch issue details
        github_client = GitHubClient()
        issue_details = github_client.get_issue_details(request.repo_name, request.issue_number)
        
        # Prepare content for LLM
        issue_description = f"{issue_details['title']}\n\n{issue_details['body']}"
        
        # Generate analysis and fix suggestion
        llm_client = LLMClient()
        analysis = llm_client.generate_analysis(issue_description)
        fix_suggestion = llm_client.generate_fix_suggestion(
            issue_description,
            request.code_context
        )
        
        return IssueAnalysisResponse(
            issue_id=issue_details['id'],
            issue_title=issue_details['title'],
            issue_body=issue_details['body'],
            analysis=analysis,
            fix_suggestion=fix_suggestion,
            llm_provider=settings.llm_provider
        )
    except Exception as e:
        logger.error(f"Error analyzing issue: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/analyze/batch", tags=["Analysis"])
async def analyze_batch_issues(request: BatchAnalyzeRequest):
    """Analyze multiple issues from a repository"""
    try:
        # Fetch issues
        github_client = GitHubClient()
        issues_list = github_client.get_issues(
            request.repo_name,
            state=request.state,
            limit=request.limit
        )
        
        # Analyze each issue
        analyses = []
        llm_client = LLMClient()
        
        for issue in issues_list:
            try:
                # Get full issue details
                issue_details = github_client.get_issue_details(
                    request.repo_name,
                    issue['id']
                )
                
                # Generate analysis and fix suggestion
                issue_description = f"{issue_details['title']}\n\n{issue_details['body']}"
                analysis = llm_client.generate_analysis(issue_description)
                fix_suggestion = llm_client.generate_fix_suggestion(
                    issue_description,
                    request.code_context
                )
                
                analyses.append({
                    "issue_id": issue_details['id'],
                    "issue_title": issue_details['title'],
                    "analysis": analysis,
                    "fix_suggestion": fix_suggestion,
                    "url": issue_details['url']
                })
            except Exception as e:
                logger.warning(f"Failed to analyze issue {issue['id']}: {str(e)}")
                continue
        
        return {
            "repository": request.repo_name,
            "total_analyzed": len(analyses),
            "analyses": analyses,
            "llm_provider": settings.llm_provider
        }
    except Exception as e:
        logger.error(f"Error in batch analysis: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/analyze/custom", tags=["Analysis"])
async def analyze_custom_issue(issue_text: str, code_context: Optional[str] = None):
    """Analyze a custom issue text (not from GitHub)"""
    try:
        llm_client = LLMClient()
        analysis = llm_client.generate_analysis(issue_text)
        fix_suggestion = llm_client.generate_fix_suggestion(issue_text, code_context)
        
        return {
            "issue_text": issue_text,
            "analysis": analysis,
            "fix_suggestion": fix_suggestion,
            "llm_provider": settings.llm_provider
        }
    except Exception as e:
        logger.error(f"Error analyzing custom issue: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# Repository Code Endpoints
@app.get("/api/repositories/{repo_owner}/{repo_name}/files", tags=["Code"])
async def list_repository_files(repo_owner: str, repo_name: str, path: str = ""):
    """List files in a repository"""
    try:
        repo_full_name = f"{repo_owner}/{repo_name}"
        github_client = GitHubClient()
        files = github_client.get_repository_files(repo_full_name, path)
        
        return {
            "path": path or "/",
            "files": files
        }
    except Exception as e:
        logger.error(f"Error listing repository files: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/repositories/{repo_owner}/{repo_name}/file-content", tags=["Code"])
async def get_file_content(repo_owner: str, repo_name: str, file_path: str):
    """Get content of a specific file"""
    try:
        repo_full_name = f"{repo_owner}/{repo_name}"
        github_client = GitHubClient()
        content = github_client.get_file_content(repo_full_name, file_path)
        
        return {
            "file_path": file_path,
            "content": content
        }
    except Exception as e:
        logger.error(f"Error fetching file content: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "name": "GitHub Issue Analyzer",
        "version": "0.1.0",
        "description": "Analyze GitHub issues and suggest code fixes using LLM",
        "llm_provider": settings.llm_provider,
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "openapi": "/openapi.json"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port
    )
