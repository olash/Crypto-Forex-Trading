import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

# We use the Service Role Key here to bypass RLS and allow the Python engine backend to securely read/write
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    raise ValueError("Missing Supabase credentials in environment variables. Please set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.")

# Create the supabase client using service role key
supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
