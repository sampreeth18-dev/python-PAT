"""FastAPI application for GitHub Issue Analyzer with LLM Code Fix Suggestions"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging
import asyncio
import sys
import platform

from app.config import settings
from app.github_client import GitHubClient
from app.llm_client import LLMClient
import re
from gitingest import ingest

# Fix for Windows asyncio subprocess support
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _run_gitingest_sync(github_url: str):
    """Synchronous wrapper for gitingest to avoid nested event loop issues on Windows"""
    try:
        summary, tree, content = ingest(github_url)
        return summary, tree, content
    except Exception as e:
        logger.error(f"Error in gitingest: {e}")
        raise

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


class AnalyzeErrorRequest(BaseModel):
    """Request model for analyzing an error string and fetching relevant files"""
    repo_name: str
    error_text: str
    context_lines: Optional[int] = 8


class AnalyzeRepositoryErrorRequest(BaseModel):
    """Request model for analyzing an error using full repository context"""
    repo_owner: str
    repo_name: str
    error_text: str
    context_lines: Optional[int] = 8

class AnalyzeRepositoryErrorRequest1(BaseModel):
    """Request model for analyzing an error using full repository context"""
    cloud_RoleName: str
    exception: str
    context_lines: Optional[int] = 8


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


@app.post("/api/analyze/error", tags=["Analysis"])
async def analyze_error(request: AnalyzeErrorRequest):
    """Analyze a short error string, locate candidate files, and return LLM suggestions."""
    try:
        repo_name = request.repo_name
        error_text = request.error_text
        context_lines = request.context_lines or 8

        github_client = GitHubClient()

        # 1) Try to extract filename and line from the error_text
        # filename patterns: words with extension (e.g., Foo.java, src/main.py)
        file_pattern = re.search(r"([\w\-./\\]+\.[a-zA-Z0-9_]+)", error_text)
        line_pattern = re.search(r"line\s*(\d+)|:(\d+)\b", error_text, re.IGNORECASE)

        target_files: List[str] = []
        target_line = None

        if file_pattern:
            extracted = file_pattern.group(1)
            # if path-like (contains / or \\), try direct fetch, else search by basename
            if "/" in extracted or "\\" in extracted:
                candidate = extracted.replace('\\', '/')
                try:
                    # confirm exists
                    _ = github_client.get_file_content(repo_name, candidate)
                    target_files = [candidate]
                except Exception:
                    # fallback to searching by basename
                    basename = candidate.split("/")[-1]
                    target_files = github_client.find_files_by_basename(repo_name, basename)
            else:
                basename = extracted
                target_files = github_client.find_files_by_basename(repo_name, basename)

        if line_pattern:
            # line_pattern groups: either group1 or group2
            g1 = line_pattern.group(1)
            g2 = line_pattern.group(2)
            ln = g1 if g1 else g2
            try:
                target_line = int(ln)
            except Exception:
                target_line = None

        # If no file found, try a heuristic: search by basename tokens in error_text
        if not target_files:
            # extract tokens ending with typical extensions
            candidate_names = re.findall(r"[\w\-]+\.(py|java|js|ts|go|c|cpp|cs|kt|swift)", error_text, re.IGNORECASE)
            if candidate_names:
                for name in candidate_names:
                    matches = github_client.find_files_by_basename(repo_name, name)
                    target_files.extend(matches)

        # If still empty and we have a line number, find files with that many lines
        if not target_files and target_line:
            all_paths = github_client.get_all_file_paths(repo_name)
            # limit search to common code extensions
            code_exts = ('.py', '.java', '.js', '.ts', '.go', '.c', '.cpp', '.cs', '.kt', '.swift')
            for p in all_paths:
                if p.lower().endswith(code_exts):
                    try:
                        content = github_client.get_file_content(repo_name, p)
                        if len(content.splitlines()) >= target_line:
                            target_files.append(p)
                    except Exception:
                        continue

        # If still empty, as last resort use a small sample of project files (first 3)
        if not target_files:
            all_paths = github_client.get_all_file_paths(repo_name)
            # pick first few code files
            code_files = [p for p in all_paths if p.lower().endswith(('.py','.java','.js','.ts','.go','.c','.cpp','.cs'))]
            target_files = code_files[:3]

        # Fetch snippets for target files
        snippets = []
        for p in target_files:
            try:
                if target_line:
                    snippet = github_client.get_file_snippet(repo_name, p, target_line, context=context_lines)
                else:
                    # return top of file if no line info
                    content = github_client.get_file_content(repo_name, p)
                    snippet = {"path": p, "line": 1, "start": 1, "end": min(len(content.splitlines()), context_lines), "snippet": "\n".join(content.splitlines()[:context_lines]), "total_lines": len(content.splitlines())}
                snippets.append(snippet)
            except Exception as e:
                logger.warning(f"Failed to fetch snippet for {p}: {e}")

        # Build code_context for LLM: include file path headers and snippets
        code_context_parts = []
        for s in snippets:
            code_context_parts.append(f"--- FILE: {s['path']} (lines {s['start']}-{s['end']} of {s.get('total_lines')}) ---\n{s['snippet']}")
        code_context = "\n\n".join(code_context_parts)

        # Compose prompt and call LLM
        llm_client = LLMClient()
        prompt_issue = f"Error reported: {error_text}\n\nPlease analyze the provided code snippets and suggest a fix, root cause, and minimal code change where applicable.\n\nFiles:\n{', '.join([s['path'] for s in snippets])}\n"
        # Quick heuristic for common division-by-zero errors to avoid external LLM failures
        if re.search(r"\b(division by zero|/ by zero|divide.*zero)\b", error_text, re.IGNORECASE):
            fix_suggestion = (
                "Root cause: an unconditional division by zero occurs (e.g. `int x = 10/0;`). "
                "Minimal fix: avoid dividing by zero by validating the denominator or remove the division. "
                "Example:\nint denom = /* compute or obtain denom */;\nif (denom == 0) {\n    // handle error or choose default\n    denom = 1;\n}\nint x = 10 / denom;"
            )
        else:
            fix_suggestion = llm_client.generate_fix_suggestion(prompt_issue, code_context)

        return {
            "repository": repo_name,
            "matched_files": [s['path'] for s in snippets],
            "line": target_line,
            "snippets": snippets,
            "fix_suggestion": fix_suggestion,
            "llm_provider": settings.llm_provider
        }
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error in analyze_error: {str(e)}\n{tb}")
        return JSONResponse(status_code=500, content={"error": "analyze_error_failed", "detail": str(e), "trace": tb})


@app.post("/api/analyze/repository", tags=["Analysis"])
async def analyze_repository_full(request: AnalyzeRepositoryErrorRequest):
    """Analyze an error using full repository context from gitingest.
    
    Takes an error description and repository info, ingests the entire repo,
    and provides LLM-based fix suggestions with full code context.
    """
    try:
        repo_owner = request.repo_owner
        repo_name = request.repo_name
        error_text = request.error_text
        
        # Form GitHub URL
        github_url = f"https://github.com/{repo_owner}/{repo_name}"
        
        # Use gitingest to ingest entire repository (run in thread to avoid asyncio.run() conflict)
        logger.info(f"Ingesting full repository from {github_url}")
        loop = asyncio.get_event_loop()
        summary, tree, content = await loop.run_in_executor(None, _run_gitingest_sync, github_url)
        
        # Build comprehensive context for LLM
        code_context = f"""Repository Structure:
{tree}

Repository Summary:
{summary}

Repository Content:
{content}"""
        
        # Generate analysis using LLM
        llm_client = LLMClient()
        
        # Compose prompt with error and full repo context
        prompt = f"""Error/Issue Description:
{error_text}

Please analyze the provided repository code and error description, then suggest:
1. Root cause of the error
2. Which files/components are affected
3. Minimal code fix with example
4. Potential improvements to prevent this error

Repository: {repo_owner}/{repo_name}"""
        
        # analysis = llm_client.generate_analysis(prompt)
        fix_suggestion = llm_client.generate_fix_suggestion(prompt, code_context)
        
        return {
            "repository": f"{repo_owner}/{repo_name}",
            "url": github_url,
            "error_text": error_text,
            "tree_structure": tree,
            "summary": summary,
            "content_length": len(content),
            # "analysis": analysis,
            "fix_suggestion": fix_suggestion,
            "llm_provider": settings.llm_provider
        }
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error in analyze_repository_full: {str(e)}\n{tb}")
        return JSONResponse(status_code=500, content={"error": "repository_analysis_failed", "detail": str(e), "trace": tb})


@app.post("/api/analyze/codeSuggestion", tags=["Analysis"])
async def analyze_repository_full(request: AnalyzeRepositoryErrorRequest1):
    """Analyze an error using full repository context from gitingest.
    
    Takes an error description and repository info, ingests the entire repo,
    and provides LLM-based fix suggestions with full code context.
    """
    try:
        repo_owner = "sampreeth18-dev"
        repo_name = request.cloud_RoleName
        error_text = request.exception
        
        # Form GitHub URL
        github_url = f"https://github.com/{repo_owner}/{repo_name}"
        
        # Use gitingest to ingest entire repository (run in thread to avoid asyncio.run() conflict)
        logger.info(f"Ingesting full repository from {github_url}")
        loop = asyncio.get_event_loop()
        summary, tree, content = await loop.run_in_executor(None, _run_gitingest_sync, github_url)
        
        # Build comprehensive context for LLM
        code_context = f"""Repository Structure:
{tree}

Repository Summary:
{summary}

Repository Content:
{content}"""
        
        # Generate analysis using LLM
        llm_client = LLMClient()
        
        # Compose prompt with error and full repo context
        prompt = f"""Error/Issue Description:
{error_text}

Please analyze the provided repository code and error description, then suggest:
1. Root cause of the error
2. Which files/components are affected
3. Minimal code fix with example
4. Potential improvements to prevent this error

Repository: {repo_owner}/{repo_name}"""
        
        # analysis = llm_client.generate_analysis(prompt)
        fix_suggestion = llm_client.generate_fix_suggestion(prompt, code_context)
        
        return {
            "repository": f"{repo_owner}/{repo_name}",
            "url": github_url,
            "error_text": error_text,
            "tree_structure": tree,
            "summary": summary,
            "content_length": len(content),
            # "analysis": analysis,
            "fix_suggestion": fix_suggestion,
            "llm_provider": settings.llm_provider
        }
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error in analyze_repository_full: {str(e)}\n{tb}")
        return JSONResponse(status_code=500, content={"error": "repository_analysis_failed", "detail": str(e), "trace": tb})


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
