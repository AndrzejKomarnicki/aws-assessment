#!/usr/bin/env python3
import boto3
import requests
import json
import time
import concurrent.futures
from datetime import datetime

# Configuration
USER_EMAIL = "andrzej.kom@yahoo.com"
USER_PASSWORD = "TempPass123!"  # Change after first login
REGION_PRIMARY = "us-east-1"


def get_cognito_token(user_pool_id, client_id, username, password):
    """Authenticate with Cognito and retrieve JWT token"""
    client = boto3.client("cognito-idp", region_name=REGION_PRIMARY)

    try:
        response = client.initiate_auth(
            ClientId=client_id,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": username, "PASSWORD": password},
        )
        return response["AuthenticationResult"]["IdToken"]
    except client.exceptions.NotAuthorizedException:
        print("Authentication failed. You may need to set a permanent password.")
        print(
            "Run: aws cognito-idp admin-set-user-password --user-pool-id <pool-id> --username <email> --password <new-password> --permanent"
        )
        raise
    except Exception as e:
        print(f"Error during authentication: {e}")
        raise


def call_endpoint(endpoint_url, route, token, region_name):
    """Call an API endpoint and measure latency"""
    url = f"{endpoint_url}{route}"
    headers = {"Authorization": token}

    start_time = time.time()
    try:
        response = requests.get(url, headers=headers, timeout=30)
        latency = (time.time() - start_time) * 1000  # Convert to ms

        return {
            "region": region_name,
            "route": route,
            "status_code": response.status_code,
            "latency_ms": round(latency, 2),
            "response": (
                response.json() if response.status_code == 200 else response.text
            ),
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return {
            "region": region_name,
            "route": route,
            "status_code": "ERROR",
            "latency_ms": round(latency, 2),
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }


def test_concurrent_calls(endpoints, token):
    """Make concurrent calls to multiple endpoints"""
    results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = []

        for region, endpoint in endpoints.items():
            # Test /greet endpoint
            futures.append(
                executor.submit(call_endpoint, endpoint, "/greet", token, region)
            )
            # Test /dispatch endpoint
            futures.append(
                executor.submit(call_endpoint, endpoint, "/dispatch", token, region)
            )

        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    return results


def validate_results(results):
    """Validate that the returned region matches the requested region"""
    print("\n" + "=" * 80)
    print("VALIDATION RESULTS")
    print("=" * 80)

    for result in results:
        print(f"\nRegion: {result['region']}")
        print(f"Route: {result['route']}")
        print(f"Status: {result['status_code']}")
        print(f"Latency: {result['latency_ms']} ms")

        if result["status_code"] == 200:
            response_data = result["response"]
            returned_region = response_data.get("region", "N/A")

            if returned_region == result["region"]:
                print(
                    f"✓ Region Match: PASS (Expected: {result['region']}, Got: {returned_region})"
                )
            else:
                print(
                    f"✗ Region Match: FAIL (Expected: {result['region']}, Got: {returned_region})"
                )

            print(f"Response: {json.dumps(response_data, indent=2)}")
        else:
            print(f"✗ Request Failed: {result.get('error', result.get('response'))}")

        print("-" * 80)


def main():
    print("=" * 80)
    print("UNLEASH LIVE - MULTI-REGION DEPLOYMENT TEST")
    print("=" * 80)

    # Get Terraform outputs
    print("\nFetching Terraform outputs...")
    import subprocess

    try:
        tf_output = subprocess.check_output(
            ["terraform", "output", "-json"], cwd="terraform"
        )
        outputs = json.loads(tf_output)

        user_pool_id = outputs["cognito_user_pool_id"]["value"]
        client_id = outputs["cognito_client_id"]["value"]
        us_east_1_endpoint = outputs["us_east_1_api_endpoint"]["value"]
        eu_west_1_endpoint = outputs["eu_west_1_api_endpoint"]["value"]

        print(f"User Pool ID: {user_pool_id}")
        print(f"Client ID: {client_id}")
        print(f"US-EAST-1 Endpoint: {us_east_1_endpoint}")
        print(f"EU-WEST-1 Endpoint: {eu_west_1_endpoint}")

    except Exception as e:
        print(f"Error fetching Terraform outputs: {e}")
        print("Please ensure Terraform has been applied successfully.")
        return

    # Authenticate with Cognito
    print("\n" + "=" * 80)
    print("STEP 1: Authenticating with Cognito")
    print("=" * 80)

    try:
        token = get_cognito_token(user_pool_id, client_id, USER_EMAIL, USER_PASSWORD)
        print("✓ Authentication successful!")
    except Exception as e:
        print(f"✗ Authentication failed: {e}")
        return

    # Test endpoints
    print("\n" + "=" * 80)
    print("STEP 2: Testing Regional Endpoints Concurrently")
    print("=" * 80)

    endpoints = {"us-east-1": us_east_1_endpoint, "eu-west-1": eu_west_1_endpoint}

    print("\nMaking concurrent requests to:")
    for region, endpoint in endpoints.items():
        print(f"  - {region}: {endpoint}")

    results = test_concurrent_calls(endpoints, token)

    # Validate and display results
    validate_results(results)

    # Summary
    print("\n" + "=" * 80)
    print("LATENCY COMPARISON")
    print("=" * 80)

    for region in ["us-east-1", "eu-west-1"]:
        region_results = [r for r in results if r["region"] == region]
        if region_results:
            avg_latency = sum(r["latency_ms"] for r in region_results) / len(
                region_results
            )
            print(f"{region}: Average Latency = {avg_latency:.2f} ms")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
