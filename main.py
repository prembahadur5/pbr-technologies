from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import hmac, os, re, uuid

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from motor.motor_asyncio import AsyncIOMotorClient
from starlette.middleware.sessions import SessionMiddleware

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

mongo_url = os.getenv("MONGO_URL", "")
db_name = os.getenv("DB_NAME", "pbr_technologies")
client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000) if mongo_url else None
db = client[db_name] if client else None

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    if client:
        client.close()

app = FastAPI(title="PBR Technologies", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "CHANGE_THIS_SESSION_SECRET_BEFORE_DEPLOYMENT"),
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

SERVICES = [
    {"icon":"▦", "title":"Custom ERP Systems", "desc":"Inventory, finance, production — tuned to your workflow."},
    {"icon":"▣", "title":"Mobile Apps (iOS/Android)", "desc":"Native and cross-platform, built to scale."},
    {"icon":"⌘", "title":"Web Applications", "desc":"Fast, reliable, delightful web products."},
    {"icon":"✧", "title":"UI/UX Product Design", "desc":"Design systems and flows that convert."},
    {"icon":"◎", "title":"AI & Automation", "desc":"LLM copilots, doc QA, workflow automation."},
    {"icon":"⚙", "title":"Maintenance & Support", "desc":"Keep your systems fast, secure, and evolving."},
]
ROLES = [
    {"id":"senior-fullstack", "title":"Senior Full-Stack Engineer", "dept":"Engineering", "location":"Remote / Delhi", "type":"Full-time"},
    {"id":"mobile-lead", "title":"Mobile Apps Lead (React Native)", "dept":"Engineering", "location":"Remote", "type":"Full-time"},
    {"id":"product-designer", "title":"Product Designer", "dept":"UI/UX", "location":"Remote", "type":"Full-time"},
    {"id":"ai-eng", "title":"AI Engineer (LLMs/RAG)", "dept":"AI", "location":"Remote", "type":"Full-time"},
]
NAV = [("Home","/"),("Services","/services"),("Portfolio","/portfolio"),("Blog","/blog"),("Careers","/careers"),("About","/about"),("Contact","/contact")]

async def collection_items(name: str, query: dict, limit: int = 100):
    if db is None:
        return []
    try:
        return await db[name].find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    except Exception:
        return []

def page_context(request: Request, **kwargs):
    return {"request": request, "nav": NAV, "year": datetime.now().year,
            "admin_user": request.session.get("admin_user"), **kwargs}

def render(request: Request, template: str, **kwargs):
    return TEMPLATES.TemplateResponse(template, page_context(request, **kwargs))

@app.get("/health")
async def health():
    return {"status":"ok", "database_configured": bool(db)}

@app.get("/api/")
async def api_root():
    return {"message":"PBR Technologies API is running"}

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    portfolio = await collection_items("portfolio", {"published": True}, 3)
    return render(request, "home.html", title="Software Development Company in Bhadohi | PBR Technologies", services=SERVICES, portfolio=portfolio)

@app.get("/services", response_class=HTMLResponse)
async def services_page(request: Request):
    return render(request, "services.html", title="Software Development Services | PBR Technologies", services=SERVICES)

@app.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    team = await collection_items("team", {"published": {"$ne": False}})
    return render(request, "about.html", title="About PBR Technologies", team=team)

@app.get("/portfolio", response_class=HTMLResponse)
async def portfolio(request: Request, category: str = "All"):
    items = await collection_items("portfolio", {"published": True})
    if category != "All":
        items = [p for p in items if p.get("category") == category]
    return render(request, "portfolio.html", title="Portfolio | PBR Technologies", items=items, category=category,
                  categories=["All","ERP","Mobile Apps","Web","AI","UI/UX"])

@app.get("/blog", response_class=HTMLResponse)
async def blog(request: Request):
    posts = await collection_items("blog", {"published": True})
    return render(request, "blog.html", title="Technology Blog | PBR Technologies", posts=posts)

@app.get("/blog/{slug}", response_class=HTMLResponse)
async def blog_article(request: Request, slug: str):
    post = await db.blog.find_one({"slug": slug, "published": True}, {"_id":0}) if db is not None else None
    if not post:
        raise HTTPException(404, "Article not found")
    return render(request, "article.html", title=f"{post.get('title','Blog')} | PBR Technologies", post=post)

@app.get("/contact", response_class=HTMLResponse)
async def contact(request: Request, sent: int = 0):
    return render(request, "contact.html", title="Contact PBR Technologies", sent=sent)

@app.post("/contact")
async def contact_submit(request: Request, name: str = Form(...), email: str = Form(...),
                         phone: str = Form(""), company: str = Form(""), project_type: str = Form(...),
                         budget: str = Form(...), timeline: str = Form(...), description: str = Form(...),
                         nda: Optional[str] = Form(None), honeypot: str = Form("")):
    if honeypot.strip():
        return RedirectResponse("/contact?sent=1", status_code=303)
    if db is None:
        return render(request, "contact.html", title="Contact PBR Technologies", error="The database is not configured yet.")
    await db.leads.insert_one({"id":str(uuid.uuid4()),"name":name.strip(),"email":email.strip().lower(),"phone":phone.strip(),
        "company":company.strip(),"project_type":project_type,"budget":budget,"timeline":timeline,
        "description":description.strip(),"nda":bool(nda),"status":"new","created_at":datetime.now(timezone.utc).isoformat()})
    return RedirectResponse("/contact?sent=1", status_code=303)

@app.get("/careers", response_class=HTMLResponse)
async def careers(request: Request, sent: int = 0):
    return render(request, "careers.html", title="Careers | PBR Technologies", roles=ROLES, sent=sent)

@app.post("/careers/apply")
async def career_submit(request: Request, name: str = Form(...), email: str = Form(...),
                        phone: str = Form(""), role: str = Form(...), cover_letter: str = Form(""),
                        honeypot: str = Form(""), resume: Optional[UploadFile] = File(None)):
    if honeypot.strip():
        return RedirectResponse("/careers?sent=1", status_code=303)
    if db is None:
        return render(request, "careers.html", title="Careers | PBR Technologies", roles=ROLES, error="The database is not configured yet.")
    resume_path = ""
    if resume and resume.filename:
        suffix = Path(resume.filename).suffix.lower()
        if suffix not in {".pdf", ".doc", ".docx"}:
            raise HTTPException(400, "Resume must be PDF, DOC, or DOCX")
        content = await resume.read()
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(400, "Resume must be 5 MB or smaller")
        safe_name = f"{uuid.uuid4().hex}{suffix}"
        (UPLOAD_DIR / safe_name).write_bytes(content)
        resume_path = f"/uploads/{safe_name}"
    await db.job_applications.insert_one({"id":str(uuid.uuid4()),"name":name.strip(),"email":email.strip().lower(),
        "phone":phone.strip(),"role":role,"cover_letter":cover_letter.strip(),"resume_url":resume_path,
        "status":"new","created_at":datetime.now(timezone.utc).isoformat()})
    return RedirectResponse("/careers?sent=1", status_code=303)

# Minimal admin area: secure session login + read-only inbox. Configure credentials in .env.
def admin_required(request: Request):
    return bool(request.session.get("admin_user"))

@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login(request: Request, error: int = 0):
    if admin_required(request):
        return RedirectResponse("/admin", status_code=303)
    return render(request, "admin/login.html", title="Admin Login", error=error)

@app.post("/admin/login")
async def admin_login_post(request: Request, email: str = Form(...), password: str = Form(...)):
    expected_email = os.getenv("ADMIN_EMAIL", "")
    expected_password = os.getenv("ADMIN_PASSWORD", "")
    if not expected_email or not expected_password:
        return RedirectResponse("/admin/login?error=2", status_code=303)
    if hmac.compare_digest(email.strip().lower(), expected_email.strip().lower()) and hmac.compare_digest(password, expected_password):
        request.session["admin_user"] = expected_email
        return RedirectResponse("/admin", status_code=303)
    return RedirectResponse("/admin/login?error=1", status_code=303)

@app.post("/admin/logout")
async def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/admin/login", status_code=303)

@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    if not admin_required(request): return RedirectResponse("/admin/login", status_code=303)
    counts = {"leads":0,"applications":0,"posts":0,"portfolio":0}
    if db is not None:
        for key, coll in [("leads","leads"),("applications","job_applications"),("posts","blog"),("portfolio","portfolio")]:
            try: counts[key] = await db[coll].count_documents({})
            except Exception: pass
    return render(request, "admin/dashboard.html", title="Admin Dashboard", counts=counts)

@app.get("/admin/leads", response_class=HTMLResponse)
async def admin_leads(request: Request):
    if not admin_required(request): return RedirectResponse("/admin/login", status_code=303)
    leads = await collection_items("leads", {})
    return render(request, "admin/list.html", title="Leads", heading="Contact inquiries", items=leads, kind="lead")

@app.get("/admin/applications", response_class=HTMLResponse)
async def admin_applications(request: Request):
    if not admin_required(request): return RedirectResponse("/admin/login", status_code=303)
    apps = await collection_items("job_applications", {})
    return render(request, "admin/list.html", title="Applications", heading="Job applications", items=apps, kind="application")

@app.exception_handler(404)
async def not_found(request: Request, exc):
    response = render(request, "404.html", title="Page not found")
    response.status_code = 404
    return response

from workers import asgi

Default = asgi.entrypoint(app)
