# Connect Degree OS to Supabase

1. Create a Supabase project and open its **SQL Editor**.
2. Run [`supabase/schema.sql`](supabase/schema.sql) to create the storage table.
3. Copy `.env.example` to `.env` and fill in your project URL and server-side service role key:

   ```dotenv
   SUPABASE_URL=https://YOUR_PROJECT.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
   ```

   You can find these in the Supabase project's API settings. Keep this key private: it gives the app server access to the database. Never put it in frontend code or commit it to Git.
4. Install the updated dependencies and restart the app. The sidebar will indicate when Supabase is connected.
5. On **Data Admin**, choose **Import all local CSV data into Supabase** to copy the current CSV datasets. After that, app edits are saved to Supabase.

The app continues to use local CSV files when the Supabase settings are absent. When configured, datasets not imported yet can still be read from the local CSV files until the first save/import.

The `.env` file is ignored by Git so your key stays local. For deployment, add the same two names as server-side environment variables or Streamlit secrets. Do not use the `anon` key with this setup.
