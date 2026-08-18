import os
import sys
import json
import urllib.request
import urllib.error
import subprocess

def run_git_cmd(args):
    try:
        res = subprocess.run(args, capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except Exception as e:
        print(f"Error running git command: {e}")
        return None

def make_request(url, method="GET", headers=None, data=None):
    if headers is None:
        headers = {}
    
    req_data = None
    if data is not None:
        req_data = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    
    req = urllib.request.Request(url, method=method, headers=headers, data=req_data)
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8")), response.status
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8")
        try:
            err_json = json.loads(err_msg)
            return err_json, e.code
        except Exception:
            return {"error": err_msg}, e.code
    except Exception as e:
        return {"error": str(e)}, 500

def main():
    print("=== Render Deployment Script ===")
    
    # Get Git repository URL
    repo_url = run_git_cmd(["git", "config", "--get", "remote.origin.url"])
    if not repo_url:
        print("Error: Could not retrieve git remote URL. Make sure git is initialized.")
        sys.exit(1)
    
    # Normalize repo url (remove credentials if any, and ensure it ends with .git)
    if not repo_url.endswith(".git"):
        repo_url += ".git"
    print(f"Target Repository: {repo_url}")
    
    # Get API Key
    api_key = os.environ.get("RENDER_API_KEY")
    if not api_key:
        api_key = input("Please enter your Render API Key (from Dashboard -> Account Settings): ").strip()
        if not api_key:
            print("Error: API Key is required.")
            sys.exit(1)
            
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json"
    }
    
    # 1. Get Owner/Workspace ID
    print("\nFetching workspaces/owners...")
    owners, status = make_request("https://api.render.com/v1/owners?limit=20", headers=headers)
    if status != 200:
        print(f"Error fetching owners (status {status}): {owners}")
        sys.exit(1)
        
    if not owners:
        print("Error: No owners/workspaces found for this account.")
        sys.exit(1)
        
    # Usually the first one is the default workspace
    owner_id = owners[0]["owner"]["id"]
    owner_name = owners[0]["owner"]["name"]
    print(f"Selected Workspace: {owner_name} ({owner_id})")
    
    # 2. Get projects to find 'content_downloader'
    print("\nFetching projects...")
    projects, status = make_request("https://api.render.com/v1/projects?limit=50", headers=headers)
    if status != 200:
        print(f"Error fetching projects (status {status}): {projects}")
        sys.exit(1)
        
    target_project = None
    for p in projects:
        p_obj = p.get("project", {})
        if p_obj.get("name", "").lower() == "content_downloader":
            target_project = p_obj
            break
            
    if not target_project:
        print("Error: Project 'content_downloader' not found on Render.")
        print("Available projects:")
        for p in projects:
            print(f"- {p.get('project', {}).get('name')}")
        sys.exit(1)
        
    project_id = target_project["id"]
    project_name = target_project["name"]
    print(f"Found Project: {project_name} ({project_id})")
    
    # Find environments in project
    environments = target_project.get("environments", [])
    if not environments:
        print(f"Error: Project '{project_name}' has no environments.")
        sys.exit(1)
        
    # Use first environment (usually 'production' or similar)
    env_id = environments[0]["id"]
    env_name = environments[0]["name"]
    print(f"Selected Environment: {env_name} ({env_id})")
    
    # 3. Create Web Service
    service_payload = {
        "type": "web_service",
        "name": "reel-downloader",
        "ownerId": owner_id,
        "repo": repo_url,
        "branch": "main",
        "autoDeploy": "yes",
        "environmentId": env_id,
        "serviceDetails": {
            "runtime": "docker",
            "plan": "free",
            "healthCheckPath": "/api/health",
            "envSpecificDetails": {
                "dockerfilePath": "backend/Dockerfile",
                "dockerContext": "."
            },
            "envVars": [
                {
                    "key": "PORT",
                    "value": "8000"
                }
            ]
        }
    }
    
    print("\nCreating Web Service on Render...")
    service_res, status = make_request("https://api.render.com/v1/services", method="POST", headers=headers, data=service_payload)
    if status == 201:
        service_info = service_res.get("service", {})
        print("\n=== Success! Service Created ===")
        print(f"Service Name: {service_info.get('name')}")
        print(f"Service ID: {service_info.get('id')}")
        print(f"Dashboard URL: https://dashboard.render.com/web/{service_info.get('id')}")
        url = service_info.get("serviceDetails", {}).get("url")
        if url:
            print(f"Live URL: {url}")
    else:
        print(f"\nError creating service (status {status}): {service_res}")

if __name__ == "__main__":
    main()
