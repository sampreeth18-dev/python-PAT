from app.github_client import GitHubClient
import json

try:
    gh = GitHubClient()
    print('token_len=', len(gh.token))
    issues = gh.get_issues('sampreeth18-dev/Repository_withissue', state='open', limit=5)
    print('fetched=', len(issues))
    print(json.dumps(issues, indent=2)[:2000])
except Exception as e:
    print('ERROR:', e)
