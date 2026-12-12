import os
from fastapi import FastAPI, Request, Form
from sqlmodel import SQLModel, Session, Field, select, create_engine
from sqlalchemy.pool import NullPool
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

app = FastAPI()
template = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

#--------model--------
class Student(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    age: int
    phone: str

#------schema-----

database_url = os.getenv("DATABASE_URL")
if not database_url:
    if os.getenv("VERCEL"):
        database_url = "sqlite:////tmp/database.db"
    else:
        database_url = "sqlite:///database.db"

engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
    poolclass=NullPool,
)
SQLModel.metadata.create_all(engine)


@app.post("/addstd")
def add_std(request: Request, name: str = Form(...), age: int = Form(...), phone: str = Form(...)):
    add_student = Student(name=name, age=age, phone=phone)
    with Session(engine) as session:
        session.add(add_student)
        session.commit()
        session.refresh(add_student)
    return "student added successfully..!"

@app.get("/getstd")
def get_std(request: Request):
    with Session(engine) as session:
        statement = select(Student)
        students = session.exec(statement).all()

    return template.TemplateResponse(
        request=request,
        name="std.html",
        context={"student":students}
    )

@app.get("/")
def home(request: Request):
    return template.TemplateResponse(
        request=request,
        name="index.html"
    )

@app.delete("/delete/{student_id}", response_class=HTMLResponse)
def delete_std(request: Request, student_id: int):

    with Session(engine) as session:

        # البحث عن الطالب
        student = session.get(Student, student_id)

        # التأكد من وجود الطالب
        if not student:
            return HTMLResponse(
                content="Student not found",
                status_code=404
            )

        # حذف الطالب
        session.delete(student)
        session.commit()

        # جلب الطلاب بعد الحذف
        students = session.exec(select(Student)).all()

    # إرجاع الجدول المحدث
    return template.TemplateResponse(
        request=request,
        name="std.html",
        context={"student": students}
    )