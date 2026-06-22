import requests

API_KEY = "rnd_5qhmIShuVE7eZNccWk1kZpLeJhuw"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def main():
    print("Fetching services from Render...")
    resp = requests.get("https://api.render.com/v1/services", headers=HEADERS)
    
    if resp.status_code != 200:
        print(f"Failed to fetch services: {resp.text}")
        return
        
    services = resp.json()
    if not services:
        print("No services found on this Render account.")
        return
        
    for srv in services:
        service = srv['service']
        srv_id = service['id']
        name = service['name']
        print(f"\n--- Processing Service: {name} ({srv_id}) ---")
        
        # 1. Update Env Vars
        env_url = f"https://api.render.com/v1/services/{srv_id}/env-vars"
        env_resp = requests.get(env_url, headers=HEADERS)
        
        new_vars = [{"envVar": {"key": "PYTHON_VERSION", "value": "3.11.5"}}]
        
        if env_resp.status_code == 200:
            current_vars = env_resp.json()
            for v in current_vars:
                if v['envVar']['key'] != "PYTHON_VERSION":
                    new_vars.append(v)
        
        print("Updating PYTHON_VERSION environment variable...")
        put_resp = requests.put(env_url, json=new_vars, headers=HEADERS)
        if put_resp.status_code in [200, 201]:
            print("Successfully updated environment variables.")
        else:
            print(f"Warning: Failed to update env vars: {put_resp.text}")
            
        # 2. Trigger new deploy
        print("Triggering new deploy...")
        deploy_url = f"https://api.render.com/v1/services/{srv_id}/deploys"
        dep_resp = requests.post(deploy_url, json={"clearCache": "clear"}, headers=HEADERS)
        if dep_resp.status_code in [200, 201]:
            print(f"Successfully triggered new clean deploy for {name}!")
            print(f"App URL will be: {service.get('serviceDetails', {}).get('url', 'Unknown')}")
        else:
            print(f"Failed to trigger deploy: {dep_resp.text}")

if __name__ == "__main__":
    main()
