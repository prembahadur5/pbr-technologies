# PBR Technologies — Python / FastAPI + Jinja2 migration

This project replaces the React-rendered frontend with server-rendered Jinja2 templates served by FastAPI. The original React ZIP is not modified.

## Included
- Python FastAPI application (`main.py`)
- Jinja2 templates for Home, Services, About, Portfolio, Blog, Blog article, Careers and Contact
- Responsive CSS and a tiny vanilla-JavaScript mobile navigation toggle
- MongoDB reads for published portfolio, blog and team records
- Contact inquiry and job application form submissions saved to MongoDB
- Optional resume upload (PDF/DOC/DOCX, 5 MB maximum)
- Session-based admin login and read-only Leads / Applications inbox
- Health endpoint at `/health`

## Important source limitations
The uploaded ZIP contains a very small FastAPI backend with only `/api/`, `/api/status` and `/api/status` POST/GET. It does **not** contain implementations for the React frontend's referenced endpoints such as `/auth/login`, `/admin/analytics`, `/admin/leads`, `/admin/blog`, `/portfolio`, `/team`, `/upload` and `/careers/apply`. The migration implements public-page reads and form submission storage where practical, plus a simple read-only admin inbox. It does not yet recreate all admin CRUD, roles, authentication token flows, or the original React admin editors.

The ZIP also has no local logo/image asset directory. The header uses the existing gradient-symbol brand treatment from the React layout; the homepage hero image remains the same remote Unsplash image referenced in the React source.

## Windows local setup
1. Install Python 3.11 or newer.
2. Extract this folder, for example to `C:\xampp\htdocs\pbr-technologies-python`.
3. Open PowerShell in that folder.
4. Create and activate a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

6. Copy `.env.example` to `.env` and fill in your MongoDB connection details. Set a long random `SESSION_SECRET`, plus a unique `ADMIN_EMAIL` and `ADMIN_PASSWORD`. Do not commit `.env` to GitHub.
7. Start the site:

   ```powershell
   uvicorn main:app --reload
   ```

8. Open `http://127.0.0.1:8000`.
   - Website: `/`
   - Admin login: `/admin/login`
   - Health check: `/health`

## Before deployment
- Set `COOKIE_SECURE=true` behind HTTPS.
- Set strong secrets and admin credentials in the host's environment settings; never upload `.env`.
- Ensure MongoDB network access and database user permissions are configured for the host.
- Configure persistent storage for `/uploads` or switch resumes to object storage; free hosts may erase local files on redeploy/restart.
- Confirm the production database contains the expected collections and document shapes.
- Do not point `pbrtechnologies.shop` at this app until local testing and deployment verification are complete.

## Existing data compatibility
The code reads MongoDB collections named `portfolio`, `blog`, and `team`, and writes `leads` and `job_applications`. These names/fields are inferred from the React API calls and page components; verify against the actual production database before connecting it. No database migration or deletion is performed by this project.
