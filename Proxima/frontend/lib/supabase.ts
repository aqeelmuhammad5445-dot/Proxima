import { createClient, type SupabaseClient } from "@supabase/supabase-js";

let client: SupabaseClient | null = null;

function isPlaceholder(value: string | undefined): boolean {
  return !value || /PASTE_|your-project-id/i.test(value);
}

export function getSupabaseClient(): SupabaseClient | null {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !anonKey || isPlaceholder(url) || isPlaceholder(anonKey)) return null;
  if (!client) client = createClient(url, anonKey);
  return client;
}
