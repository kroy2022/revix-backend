"""
Generate Clients to persist across service
"""
import boto3, os
from dotenv import load_dotenv
from supabase import create_client, Client
from qstash import QStash

load_dotenv()

def get_s3_client():
    return boto3.client(
        service_name="s3",
        endpoint_url=f"https://{str(os.getenv("CLOUDFLARE_ACCOUNT_ID"))}.r2.cloudflarestorage.com",
        aws_access_key_id=str(os.getenv("CLOUDFLARE_ACCESS_KEY_ID")),
        aws_secret_access_key=str(os.getenv("CLOUDFLARE_SECRET_ACCESS_KEY")),
        region_name="auto",
    )

def get_supabase_client():
    return create_client(
        supabase_url=str(os.getenv("SUPABASE_URL")),
        supabase_key=str(os.getenv("SUPABASE_SECRET_KEY")),
    )

def get_qstash_client():
    return QStash(
        url=str(os.getenv("QSTASH_URL")),
        token=str(os.getenv("QSTASH_TOKEN")),
    )