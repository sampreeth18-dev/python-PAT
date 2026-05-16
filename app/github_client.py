"""GitHub API client for fetching issues and repository information"""
from typing import List, Optional, Dict, Any
from github import Github, GithubException
from github.Issue import Issue
from app.config import settings
import base64
import re


class GitHubClient:
    """Client for interacting with GitHub API"""
    
    def __init__(self, token: Optional[str] = None):
        """Initialize GitHub client with authentication token"""
        self.token = token or settings.github_token
        if not self.token:
            raise ValueError("GitHub token not provided in settings or argument")
        self.client = Github(self.token)
    
    def get_repository(self, repo_name: str) -> Any:
        """
        Get a repository by name (format: owner/repo)
        
        Args:
            repo_name: Repository name in format 'owner/repo'
            
        Returns:
            Repository object
        """
        try:
            repo = self.client.get_repo(repo_name)
            return repo
        except GithubException as e:
            raise ValueError(f"Failed to fetch repository: {e}")
    
    def get_issues(self, repo_name: str, state: str = "open", limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get issues from a repository
        
        Args:
            repo_name: Repository name (format: owner/repo)
            state: Issue state ('open', 'closed', 'all')
            limit: Maximum number of issues to return
            
        Returns:
            List of issue dictionaries with details
        """
        try:
            repo = self.get_repository(repo_name)
            issues = repo.get_issues(state=state)
            
            issues_list = []
            for i, issue in enumerate(issues):
                if i >= limit:
                    break
                
                issues_list.append({
                    "id": issue.number,
                    "title": issue.title,
                    "body": issue.body or "",
                    "state": issue.state,
                    "created_at": str(issue.created_at),
                    "updated_at": str(issue.updated_at),
                    "labels": [label.name for label in issue.labels],
                    "url": issue.html_url
                })
            
            return issues_list
        except GithubException as e:
            raise ValueError(f"Failed to fetch issues: {e}")
    
    def get_issue_details(self, repo_name: str, issue_number: int) -> Dict[str, Any]:
        """
        Get detailed information about a specific issue
        
        Args:
            repo_name: Repository name (format: owner/repo)
            issue_number: Issue number
            
        Returns:
            Issue details dictionary
        """
        try:
            repo = self.get_repository(repo_name)
            issue = repo.get_issue(issue_number)
            
            # Get comments if any
            comments = []
            for comment in issue.get_comments():
                comments.append({
                    "author": comment.user.login,
                    "body": comment.body,
                    "created_at": str(comment.created_at)
                })
            
            return {
                "id": issue.number,
                "title": issue.title,
                "body": issue.body or "",
                "state": issue.state,
                "created_at": str(issue.created_at),
                "updated_at": str(issue.updated_at),
                "labels": [label.name for label in issue.labels],
                "assignee": issue.assignee.login if issue.assignee else None,
                "comments": comments,
                "url": issue.html_url
            }
        except GithubException as e:
            raise ValueError(f"Failed to fetch issue details: {e}")
    
    def get_repository_files(self, repo_name: str, path: str = "") -> List[Dict[str, str]]:
        """
        Get list of files in repository at given path
        
        Args:
            repo_name: Repository name (format: owner/repo)
            path: Path within repository (empty for root)
            
        Returns:
            List of file/directory information
        """
        try:
            repo = self.get_repository(repo_name)
            contents = repo.get_contents(path)
            
            files = []
            if isinstance(contents, list):
                for content in contents:
                    files.append({
                        "name": content.name,
                        "type": content.type,
                        "path": content.path,
                        "url": content.html_url
                    })
            else:
                files.append({
                    "name": contents.name,
                    "type": contents.type,
                    "path": contents.path,
                    "url": contents.html_url
                })
            
            return files
        except GithubException as e:
            raise ValueError(f"Failed to fetch repository files: {e}")
    
    def get_file_content(self, repo_name: str, file_path: str) -> str:
        """
        Get content of a specific file
        
        Args:
            repo_name: Repository name (format: owner/repo)
            file_path: Path to file in repository
            
        Returns:
            File content as string
        """
        try:
            repo = self.get_repository(repo_name)
            content = repo.get_contents(file_path)
            return content.decoded_content.decode('utf-8')
        except GithubException as e:
            raise ValueError(f"Failed to fetch file content: {e}")

    def get_all_file_paths(self, repo_name: str) -> List[str]:
        """Return a list of all file paths in the repository (recursive).

        Uses the Git trees API to enumerate all blobs on the default branch.
        """
        try:
            repo = self.get_repository(repo_name)
            branch = repo.default_branch or "main"
            tree = repo.get_git_tree(branch, recursive=True).tree
            paths = [item.path for item in tree if item.type == "blob"]
            return paths
        except GithubException as e:
            raise ValueError(f"Failed to fetch repository tree: {e}")

    def get_file_snippet(self, repo_name: str, file_path: str, line: int, context: int = 8) -> Dict[str, Any]:
        """Return a snippet of the file around `line` (1-based) with context lines.

        Returns dict: { 'path': file_path, 'line': line, 'start': s, 'end': e, 'snippet': str }
        """
        try:
            content = self.get_file_content(repo_name, file_path)
            lines = content.splitlines()
            total = len(lines)
            if line < 1:
                line = 1
            start = max(1, line - context)
            end = min(total, line + context)
            # extract (1-based indexing)
            snippet = "\n".join(lines[start - 1 : end])
            return {"path": file_path, "line": line, "start": start, "end": end, "snippet": snippet, "total_lines": total}
        except Exception as e:
            raise ValueError(f"Failed to fetch snippet: {e}")

    def find_files_by_basename(self, repo_name: str, basename: str) -> List[str]:
        """Return list of file paths whose basename matches the provided basename (case-insensitive)."""
        try:
            paths = self.get_all_file_paths(repo_name)
            matches = [p for p in paths if p.split("/")[-1].lower() == basename.lower()]
            return matches
        except Exception as e:
            raise ValueError(f"Failed to search files: {e}")
