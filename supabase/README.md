# Connect E-TABO to a new Supabase project

These steps are for the public agrichain repository's **etabo-vercel-android** branch. Keep Railway connected to its existing project. Do not copy real credentials into Git, screenshots, chat or the Android app.

## 1. Create the tables

1. In [Supabase](https://supabase.com/dashboard), open the new project. Confirm its project reference is different from the one used by Railway.
2. In [setup.sql](setup.sql), select **Copy raw file**. In the new project's **SQL Editor**, open a new query, paste the entire script and run it as the default postgres role.
3. Check for **12** under both `etabo_tables` and `rls_enabled`. If the script reports existing E-TABO objects, stop and check the project. It is a one-time initializer for an empty project and does not replace or migrate tables.

The tables use the public schema. The server connects over PostgreSQL as the project database owner. Row-level security is enabled and the anon and authenticated browser roles are denied direct access to the app tables. Account passwords are hashed by Flask. There is no need to create users in Supabase Auth.

## 2. Configure photos

Under **Storage → Buckets**, choose **New bucket**, name it `etabo-images`, leave **Public bucket** off and save. The app handles access to product and delivery photos on the server. Photo storage is required to mark a delivery complete. No public read or write policies are needed.

## 3. Configure Vercel

Go to **Project Settings → Environment Variables** in the [E-TABO project](https://vercel.com/ross-c7f9/etabo/settings/environment-variables). For testing, use Preview scoped to `etabo-vercel-android`. Apply these values to Production only when you want that environment to use this database. Check for older branch overrides. Each setting is a separate variable.

| Name | Value to enter privately |
| --- | --- |
| SUPABASE_DATABASE_URL | New Supabase project's Connect → Transaction pooler URI, port 6543. Replace the password placeholder with the URL-encoded database password. Keep the supplied host, project reference, username and database name. |
| SECRET_KEY | A new, stable, random session signing key. Generate at least 32 random characters in a password manager. |
| ADMIN_USERNAME | Use admin or another reserved username. Choose this before registering users. |
| ADMIN_MASTER_KEY | A strong, unique administrator password. Keep it separate from the session key and database password. |
| SUPABASE_URL | New project HTTPS URL from the Supabase dashboard, typically https://YOUR-PROJECT-REF.supabase.co. |
| SUPABASE_SECRET_KEY | Backend secret key starting with sb_secret_ from Project Settings → API Keys. Do not use a publishable or anon key. |
| SUPABASE_STORAGE_BUCKET | etabo-images |

For older projects a legacy service_role JWT in `SUPABASE_SERVICE_ROLE_KEY` is also supported. Set only one storage key. Do not set ETABO_LOCAL_TEST on Vercel.

## 4. Redeploy and check

1. Open **Deployments** in Vercel. Redeploy the latest successful deployment for **etabo-vercel-android** with the new variables.
2. Open that deployment. Visit **Sign in** with your ADMIN_USERNAME and ADMIN_MASTER_KEY. The first successful admin login creates the admin record. There is no default password.
3. Register a farmer, add a sample product and approve it as admin. Register a buyer, place a small test order, then approve and deliver it as the farmer using a test photo. Confirm the buyer can open the receipt.
4. For the Android app, enter the root HTTPS URL of a deployment accessible to the phone. A protected Vercel preview may require a Vercel login and will not work for general app users.

If sign-in is unavailable, check the Preview variable scope, the length of SECRET_KEY and the database URI. For a connection error, check the pooler password and project reference. For photo errors, make sure the bucket, HTTPS URL and secret key all belong to the same new project.

[Supabase connections](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Storage buckets](https://supabase.com/docs/guides/storage/buckets/creating-buckets) · [API keys](https://supabase.com/docs/guides/getting-started/api-keys) · [Vercel environment variables](https://vercel.com/docs/environment-variables)
