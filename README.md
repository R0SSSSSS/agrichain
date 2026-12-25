# E-TABO · Vercel, Android and installable web app

The web package is a Flask application. The Android client opens that same deployment using a WebView. Use the web package first. GitHub Actions creates a Vercel ZIP, an Android ZIP and a combined backup. The backup contains both ZIPs, checksums and these instructions.

For a fresh Supabase project, start with the [database and storage setup guide](supabase/README.md) and [one-time SQL initializer](supabase/setup.sql).

## 1. Set up the web app

1. Extract E-TABO-Vercel.zip. The project root must contain app.py, requirements.txt and vercel.json. If using GitHub, import this folder into a new repository without any secrets. You can also use the etabo-vercel-android branch as the source of a new Vercel project.
2. In Vercel, use the Flask preset and keep build and output directory overrides empty. Use Python 3.12. Define the variables below in Project Settings → Environment Variables. Use your own values and select the environments you intend to run. Redeploy after any change.
3. For a CLI deployment, run `npx vercel link` inside the extracted folder, configure the project variables in Vercel, then use `npx vercel` for a preview. Run `npx vercel --prod` when ready to make it live. Ignore the build-only android, tests and tools folders if deploying from source.
4. Open the deployment. /etabo-health should show E-TABO/1. This checks the application identity. Check login with a test account separately to verify the database. A Vercel sign-in wall will block the Android connection check. Use a deployment accessible to your intended users.

| Variable | Value |
| --- | --- |
| SECRET_KEY | A fresh random secret of at least 32 characters. Generate one locally with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| SUPABASE_DATABASE_URL | Existing PostgreSQL connection string from Supabase Connect. Use the transaction pooler URI, normally port 6543. Percent-encode special characters in the password. DATABASE_URL and POSTGRES_URL are also accepted, in that order. |
| ADMIN_USERNAME | Existing administrator username. Defaults to admin. |
| ADMIN_MASTER_KEY | A unique, long random password for administrator login. Leave blank to disable admin login. |
| SUPABASE_URL | Project HTTPS URL for photo storage. |
| SUPABASE_SECRET_KEY | Server-only secret key for the private bucket. Alternatively use a legacy service_role JWT in SUPABASE_SERVICE_ROLE_KEY. |
| SUPABASE_STORAGE_BUCKET | Name of your private bucket, defaults to etabo-images. |

Use an existing database matching models.py. No SQL migration, table creation or automatic data import runs during deployment. A blank database needs a separate schema setup. The app writes data during normal use, including initial administrator sign-in, listing creation, orders and approvals. Test on a separate database before connecting production.

Product photos are optional. A delivery photo is required to mark an order Delivered and issue a receipt. Before processing orders, configure a private Supabase Storage bucket and the three storage settings. The server validates and converts new uploads to JPEG. Upload limit is 3 MB per image. Copy existing product image files into the root of that bucket under their stored names, and existing delivery photos into delivery_proofs/ under their stored names. The package excludes user uploads and database contents. Only authorized order participants and administrators can view proof images.

### If the landing page says sign-in is unavailable

Open Vercel → Project Settings → Environment Variables. Set SECRET_KEY to at least 32 random characters and SUPABASE_DATABASE_URL to the database connection string, not the Supabase HTTPS project URL. Enable each variable for the deployment environment that you are testing. A preview branch uses Preview variables. Redeploy the branch after making changes. Never paste actual values in the repository, build logs or chat.

The public home page and install assets remain available without credentials. Account routes return HTTP 503 until configured. No temporary accounts or fallback database are created. The /etabo-health route indicates whether the web process responds. It does not verify database connectivity. If login still fails, check Vercel runtime logs for the E-TABO setup or connection message and verify the database user, host and schema.

## 2. Install

- Android APK (Android 8+). Extract E-TABO-Android.zip, install E-TABO.apk and enter the full trusted HTTPS site address. The test certificate is temporary. Uninstall earlier test versions before installing a new build. Use your own permanent signing key for future production releases.
- Installable web app. Open your deployed site over HTTPS and choose Install app on the landing page. On iPhone use Safari → Share → Add to Home Screen. On desktop use the Chrome or Edge install menu.
- Offline mode shows a reconnect page. Live stock, authentication and orders require internet. Only the offline page and public icons are pre-cached. The APK has no embedded database credentials.

## 3. What this build includes

Based on the public agrichain source. The E-TABO landing page includes an animated landscape, buyer and farmer signup, and an installation guide. Existing order, review, tracking, admin and reporting screens share the same server. Product similarity uses text matching with TF-IDF. Demand labels use historical orders and quantities. The XGBoost risk and complaint panels and on-server model training are omitted in this lightweight build.

## Source and testing

The GitHub branch contains Android source and build tools. The Vercel ZIP contains only the web project. With dependencies installed, run `python -m unittest discover -s tests -v` from the branch checkout. Tests use in-memory SQLite and simulated storage. To rebuild the Android test package on Linux, provide Android SDK platform 35, build-tools 35.0.0, ANDROID_HOME and JDK 17, then run `python android/build.py` followed by `python tools/package.py`. Never commit a signing key or a filled-in .env file.
