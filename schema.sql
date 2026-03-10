-- Database Schema for Trading Engine

-- 1. users table (linked to Supabase Auth)
CREATE TABLE IF NOT EXISTS public.users (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

-- 2. risk_settings table
CREATE TABLE IF NOT EXISTS public.risk_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.users(id) ON DELETE CASCADE NOT NULL,
    max_drawdown_pct NUMERIC NOT NULL DEFAULT 5.0,
    max_position_size NUMERIC NOT NULL DEFAULT 1000.0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id)
);
ALTER TABLE public.risk_settings ENABLE ROW LEVEL SECURITY;

-- 3. api_keys table with encrypted secret_key via pgsodium
-- First, ensure pgsodium extension is enabled (Supabase Vault does this by default if enabled in settings, but we can call the function)
CREATE EXTENSION IF NOT EXISTS pgsodium;

CREATE TABLE IF NOT EXISTS public.api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.users(id) ON DELETE CASCADE NOT NULL,
    exchange TEXT NOT NULL,
    api_key TEXT NOT NULL,
    -- Encrypted secret key using pgsodium
    key_id UUID NOT NULL DEFAULT (pgsodium.create_key()).id,
    secret_key TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- We use pgsodium's transparent column encryption (TCE)
SECURITY LABEL FOR pgsodium ON COLUMN public.api_keys.secret_key IS 'ENCRYPT WITH KEY COLUMN key_id';

ALTER TABLE public.api_keys ENABLE ROW LEVEL SECURITY;

-- 4. trade_logs table
CREATE TABLE IF NOT EXISTS public.trade_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.users(id) ON DELETE CASCADE NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL, -- 'BUY' or 'SELL'
    amount NUMERIC NOT NULL,
    price NUMERIC NOT NULL,
    status TEXT NOT NULL, -- 'Success', 'Failed', 'Pending'
    created_at TIMESTAMPTZ DEFAULT NOW()
);
ALTER TABLE public.trade_logs ENABLE ROW LEVEL SECURITY;

-- Enable real-time for trade_logs
ALTER PUBLICATION supabase_realtime ADD TABLE public.trade_logs;

-- 5. global_market_state table
CREATE TABLE IF NOT EXISTS public.global_market_state (
    id INT PRIMARY KEY,
    state TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
-- We use a single row id=1, no RLS needed if it's purely for the engine to read/write, 
-- or we can enable it and allow anon read.
ALTER TABLE public.global_market_state ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Enable read access for all users" ON public.global_market_state FOR SELECT USING (true);

