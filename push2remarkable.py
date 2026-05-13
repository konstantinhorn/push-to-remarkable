#!/usr/bin/env python3
import base64
import json
import os
import sys
import uuid

import requests

CONFIG_FILE = os.path.expanduser("~/.push2remarkable/config.json")
AUTH_HOST = "https://webapp-prod.cloud.remarkable.engineering"
UPLOAD_HOST = "https://internal.cloud.remarkable.com"


def get_exe_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.realpath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def load_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        return {}
    with open(CONFIG_FILE) as f:
        return json.load(f)


def save_config(data: dict):
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)


def register_device(one_time_code: str) -> str:
    resp = requests.post(
        f"{AUTH_HOST}/token/json/2/device/new",
        json={
            "code": one_time_code,
            "deviceDesc": "browser-chrome",
            "deviceID": str(uuid.uuid4()),
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.text.strip()


def get_user_token(device_token: str) -> str:
    resp = requests.post(
        f"{AUTH_HOST}/token/json/2/user/new",
        headers={"Authorization": f"Bearer {device_token}"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.text.strip()


def ensure_authenticated() -> str:
    config = load_config()

    if "device_token" not in config:
        print("First-time setup required.")
        print("1. Open: https://my.remarkable.com/device/browser/connect")
        print("2. Log in and copy the one-time code shown on screen.")
        code = input("Enter the one-time code: ").strip()
        if not code:
            print("No code entered. Exiting.")
            sys.exit(1)
        try:
            device_token = register_device(code)
        except requests.HTTPError as e:
            print(f"Device registration failed: {e}")
            sys.exit(1)
        config["device_token"] = device_token
        save_config(config)
        print("Device registered and saved.\n")

    try:
        return get_user_token(config["device_token"])
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 401:
            print("Device token was rejected (may have been revoked).")
            print("Removing stored token. Please re-run to register again.")
            del config["device_token"]
            save_config(config)
        else:
            print(f"Failed to get user token: {e}")
        sys.exit(1)


def upload_pdf(user_token: str, pdf_path: str):
    visible_name = os.path.splitext(os.path.basename(pdf_path))[0]
    rm_meta = base64.b64encode(
        json.dumps({"file_name": visible_name}).encode()
    ).decode()

    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    resp = requests.post(
        f"{UPLOAD_HOST}/doc/v2/files",
        headers={
            "Authorization": f"Bearer {user_token}",
            "Content-Type": "application/pdf",
            "rm-meta": rm_meta,
            "rm-source": "RoR-Browser",
        },
        data=pdf_bytes,
        timeout=120,
    )
    resp.raise_for_status()
    result = resp.json()
    if not result.get("docID"):
        raise RuntimeError(f"Unexpected upload response: {result}")


def main():
    exe_dir = get_exe_dir()
    pdf_files = sorted(
        p for p in os.listdir(exe_dir) if p.lower().endswith(".pdf")
    )

    if not pdf_files:
        print("No PDF files found in this folder.")
        return

    print(f"Found {len(pdf_files)} PDF(s) to upload.")

    user_token = ensure_authenticated()

    uploaded = []
    failed = []

    for pdf_name in pdf_files:
        pdf_path = os.path.join(exe_dir, pdf_name)
        print(f"  Uploading: {pdf_name} ...", end=" ", flush=True)
        try:
            upload_pdf(user_token, pdf_path)
            print("OK")
            uploaded.append(pdf_path)
        except Exception as e:
            print(f"FAILED: {e}")
            failed.append((pdf_name, str(e)))

    if uploaded:
        print(f"\nDeleting {len(uploaded)} uploaded file(s)...")
        for pdf_path in uploaded:
            os.remove(pdf_path)
            print(f"  Deleted: {os.path.basename(pdf_path)}")

    if failed:
        print(f"\nWARNING: {len(failed)} file(s) failed and were not deleted:")
        for name, err in failed:
            print(f"  {name}: {err}")
        sys.exit(1)
    else:
        print("\nAll done.")


if __name__ == "__main__":
    main()
