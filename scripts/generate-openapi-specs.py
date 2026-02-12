"""
Script to generate OpenAPI specs from all FastAPI services.
"""
import json
import httpx
import asyncio
from pathlib import Path
from typing import Dict

# Service configurations
SERVICES = {
    "auth-service": {
        "url": "http://localhost:8012",
        "output": "contracts/openapi/auth-service.yaml"
    },
    "workout-ingest-service": {
        "url": "http://localhost:8010",
        "output": "contracts/openapi/workout-ingest.yaml"
    },
    "achievement-engine": {
        "url": "http://localhost:8011",
        "output": "contracts/openapi/achievement-engine.yaml"
    },
    "analytics-leaderboard-service": {
        "url": "http://localhost:8020",
        "output": "contracts/openapi/analytics-leaderboard-service.yaml"
    },
    "notification-service": {
        "url": "http://localhost:8030",
        "output": "contracts/openapi/notification-service.yaml"
    }
}


async def fetch_openapi_spec(service_name: str, base_url: str) -> Dict:
    """Fetch OpenAPI spec from a FastAPI service."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{base_url}/openapi.json")
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ {service_name}: Failed to fetch OpenAPI spec - {response.status_code}")
                return None
    except Exception as e:
        print(f"❌ {service_name}: Error fetching OpenAPI spec - {e}")
        return None


def convert_json_to_yaml(json_spec: Dict) -> str:
    """
    Convert OpenAPI JSON to YAML format.
    This is a simple converter - for production, use pyyaml.
    """
    try:
        import yaml
        return yaml.dump(json_spec, default_flow_style=False, sort_keys=False)
    except ImportError:
        print("⚠️  PyYAML not installed. Install with: pip install pyyaml")
        print("   Falling back to JSON format...")
        return json.dumps(json_spec, indent=2)


async def generate_all_specs():
    """Generate OpenAPI specs for all services."""
    print("🚀 Generating OpenAPI specs for all services...\n")
    
    # Ensure output directory exists
    output_dir = Path("contracts/openapi")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for service_name, config in SERVICES.items():
        print(f"📝 Processing {service_name}...")
        
        # Fetch OpenAPI spec
        spec = await fetch_openapi_spec(service_name, config["url"])
        
        if spec:
            # Convert to YAML
            yaml_content = convert_json_to_yaml(spec)
            
            # Write to file
            output_path = Path(config["output"])
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(yaml_content, encoding="utf-8")
            
            print(f"✅ {service_name}: Spec saved to {config['output']}")
        else:
            print(f"⚠️  {service_name}: Skipped (service may not be running)")
        
        print()
    
    print("✨ OpenAPI spec generation complete!")
    print("\n💡 Tip: Make sure all services are running before generating specs:")
    print("   docker-compose up -d")


if __name__ == "__main__":
    asyncio.run(generate_all_specs())

