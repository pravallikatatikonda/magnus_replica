
import os
import uuid

from fastapi import (
    FastAPI, Depends, Request, HTTPException,
    UploadFile, File
)
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from app.database import get_db
from app.models import User, Employee, EmployeeSkill
from app.schemas import UserCreate, UserLogin, EmployeeCreate, EmployeeUpdate


app = FastAPI(title="Magnus Application Replica")

password_hash = PasswordHash.recommended()

UPLOAD_DIR = "app/static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

templates = Jinja2Templates(directory="app/templates")


# Authentication Middleware
@app.middleware("http")
async def authentication_middleware(request: Request, call_next):
    public_paths = [
        "/login",
        "/register",
        "/logout",
        "/docs",
        "/openapi.json",
        "/redoc"
    ]

    path = request.url.path

    if path in public_paths or path.startswith("/static/"):
        return await call_next(request)

    if not request.session.get("user_id"):
        return RedirectResponse(url="/login", status_code=303)

    return await call_next(request)

from dotenv import load_dotenv

load_dotenv()

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET")
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


# Page Routes
@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={"request": request}
    )


PAGE_ROUTES = {
    "/employees-page": "employees.html",
    "/tabs": "tabs.html",
    "/menu": "menu.html",
    "/autocomplete": "autocomplete.html",
    "/collapse": "collapse.html",
    "/images-page": "images.html",
    "/slider": "slider.html",
    "/tooltip": "tooltip.html",
    "/popup": "popup.html",
    "/links": "links.html",
    "/css-properties": "css_properties.html",
    "/iframe": "iframe.html",
    "/settings": "settings.html"
}


def render_page(request: Request, template_name: str):
    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={"request": request}
    )


from functools import partial

for route, template_name in PAGE_ROUTES.items():
    app.add_api_route(
        route,
        partial(render_page, template_name=template_name),
        methods=["GET"],
        name=route.replace("/", "").replace("-", "_")
    )

# Employee CRUD APIs
@app.post("/employees")
def create_employee(employee: EmployeeCreate, db: Session = Depends(get_db)):
    new_employee = Employee(
        first_name=employee.first_name,
        last_name=employee.last_name,
        email=employee.email,
        mobile_number=employee.mobile_number,
        date_of_birth=employee.date_of_birth,
        gender=employee.gender,
        address=employee.address,
        country=employee.country,
        city=employee.city
    )

    for skill in employee.skills:
        new_employee.skills.append(EmployeeSkill(skill_name=skill))

    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)

    return {
        "message": "Employee created successfully!",
        "employee_id": new_employee.id
    }


@app.get("/employees")
def get_employees(
    name: str = None,
    mobile: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Employee)

    if name:
        query = query.filter(
            (Employee.first_name.ilike(f"%{name}%")) |
            (Employee.last_name.ilike(f"%{name}%"))
        )

    if mobile:
        query = query.filter(
            Employee.mobile_number.ilike(f"%{mobile}%")
        )

    employees = query.all()

    return [
        {
            "id": employee.id,
            "first_name": employee.first_name,
            "last_name": employee.last_name,
            "email": employee.email,
            "mobile_number": employee.mobile_number,
            "date_of_birth": employee.date_of_birth,
            "gender": employee.gender,
            "address": employee.address,
            "country": employee.country,
            "city": employee.city,
            "skills": [skill.skill_name for skill in employee.skills]
        }
        for employee in employees
    ]


@app.put("/employees/{employee_id}")
def update_employee(
    employee_id: str,
    employee: EmployeeUpdate,
    db: Session = Depends(get_db)
):
    existing_employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not existing_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    existing_employee.first_name = employee.first_name
    existing_employee.last_name = employee.last_name
    existing_employee.email = employee.email
    existing_employee.mobile_number = employee.mobile_number
    existing_employee.date_of_birth = employee.date_of_birth
    existing_employee.gender = employee.gender
    existing_employee.address = employee.address
    existing_employee.country = employee.country
    existing_employee.city = employee.city

    existing_employee.skills.clear()

    for skill in employee.skills:
        existing_employee.skills.append(EmployeeSkill(skill_name=skill))

    db.commit()

    return {"message": "Employee updated successfully!"}


@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    db.delete(employee)
    db.commit()

    return {"message": "Employee deleted successfully!"}


# Image Upload and Display
@app.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Only image files are allowed"
        )

    extension = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{extension}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    with open(file_path, "wb") as image:
        image.write(await file.read())

    return {
        "message": "Image uploaded successfully",
        "filename": filename
    }


@app.get("/images")
def get_images():
    return [
        {
            "filename": filename,
            "url": f"/static/uploads/{filename}"
        }
        for filename in os.listdir(UPLOAD_DIR)
    ]


# User Authentication APIs
@app.post("/register")
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(
        (User.username == user_data.username) |
        (User.email == user_data.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists"
        )

    new_user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=password_hash.hash(user_data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "username": new_user.username
    }


@app.post("/login")
def login_user(
    user_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.username == user_data.username
    ).first()

    if not user or not password_hash.verify(
        user_data.password, user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")

    request.session.clear()
    request.session["user_id"] = user.id

    return {
        "message": "Login successful",
        "username": user.username
    }


@app.post("/logout")
def logout_user(request: Request):
    request.session.clear()
    return {"message": "Logged out successfully"}


@app.get("/login")
def login_page(request: Request):
    return render_page(request, "login.html")
