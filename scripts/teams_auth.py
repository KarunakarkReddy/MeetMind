import json
import msal
from app.config import settings

SCOPES = ["User.Read", "Files.Read.All", "Sites.Read.All"]


def main():
    if not settings.ms_client_id:
        raise SystemExit("Set MS_CLIENT_ID in .env before running this script.")
    authority = f"https://login.microsoftonline.com/{settings.ms_tenant_id}"
    client = msal.PublicClientApplication(settings.ms_client_id, authority=authority)
    flow = client.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise SystemExit(f"Could not start device login: {flow}")
    print(flow["message"])
    result = client.acquire_token_by_device_flow(flow)
    if "access_token" not in result:
        raise SystemExit(f"Microsoft sign-in failed: {result.get('error_description', result)}")
    settings.ms_graph_token_file.parent.mkdir(parents=True, exist_ok=True)
    settings.ms_graph_token_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Microsoft Graph token saved to {settings.ms_graph_token_file}")


if __name__ == "__main__":
    main()
