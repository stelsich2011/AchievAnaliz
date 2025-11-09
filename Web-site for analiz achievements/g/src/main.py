from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from urllib.parse import unquote
from datetime import datetime
from sqlalchemy import delete as sql_delete, and_
from sqlalchemy.orm import Session
from sqlalchemy.future import select
from sqlalchemy import update
import uuid
import shutil
from fastapi import UploadFile, File
import init
import function
import sqlite3
import uvicorn
import os
from pathlib import Path
from typing import Optional
from datetime import datetime

grades = [
    "1А", "1Б", "1В", "2А", "2Б", "2В", "3А", "3Б", "3В", 
    "4А", "4Б", "4В", "5А", "5Б", "5В", "6А", "6Б", "6В", 
    "7А", "7Б", "7В", "8А", "8Б", "8В", "9А", "9Б", "9В", 
    "10А", "10Б", "10В", "11А", "11Б", "11В"
]

# Инициализация приложения
init.Base.metadata.create_all(init.engine)
app = FastAPI()

# Определяем пути ОТНОСИТЕЛЬНО текущего файла
BASE_DIR = Path(__file__).resolve().parent
static_dir = BASE_DIR / "static"
uploads_dir = static_dir / "uploads"

# Создаем папки если их нет
uploads_dir.mkdir(parents=True, exist_ok=True)

# Подключаем статику
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

@app.get("/logout", tags="Выход")
async def logout(request: Request):
    redirect = RedirectResponse(url="/", status_code=303)
    redirect.delete_cookie(key="id")
    redirect.delete_cookie(key="name")
    redirect.delete_cookie(key="lastname")
    redirect.delete_cookie(key="username")
    return redirect

@app.get("/register", tags="Регистрация")
async def register(request: Request):
    return templates.TemplateResponse("reg.html", {"request": request})

@app.post("/doregister", tags="Регистрация")
async def doregister(
    request: Request,
    name: str = Form(...),
    lastname: str = Form(...),
    login: str = Form(None),
    grade: str = Form(...),
    password: str = Form(...),
    spassword: str = Form(...),
):
    print(name, lastname, login, password, spassword)
    if password != spassword or grade not in grades:
        return RedirectResponse("/register", status_code=303)
    with Session(init.engine) as conn:
        stmt = select(init.User).where(init.User.username == login)
        data = conn.execute(stmt).fetchall()
        if data:
            return JSONResponse({"error": "Пользователь с таким логином уже есть"}, status_code=400)
        else:
            user = init.User(
                name=name,
                lastname=lastname,
                username=login,
                grade=grade,
                password=function.hash_password(password),
            )
            conn.add(user)
            conn.commit()
    
    with Session(init.engine) as conn:
        stmt = select(init.User).where(init.User.username == login)
        user_data = conn.execute(stmt).scalar_one()
        user_id = user_data.id
    
    redirect = RedirectResponse(url="/", status_code=303)
    redirect.set_cookie(key="id", value=str(user_id))
    redirect.set_cookie(key="name", value=function.encrypt(name))
    redirect.set_cookie(key="lastname", value=function.encrypt(lastname))
    redirect.set_cookie(key="username", value=function.encrypt(login))
    return redirect

@app.get("/login", tags="Логин")
async def login(request: Request):
    if request.cookies.get("id"):
        return RedirectResponse(url="/", status_code=303)
    else:
        return templates.TemplateResponse("login.html", {"request": request})

@app.post("/dologin", tags="Логин")
async def dologin(
    request: Request,
    auth: str = Form(...),
    password: str = Form(...)
):
    with Session(init.engine) as conn:
        stmt = select(init.User).where(init.User.username == auth)
        data = conn.execute(stmt).scalars().first()
        
        if data and data.password == function.hash_password(password):
            redirect = RedirectResponse(url="/", status_code=303)
            redirect.set_cookie(key="id", value=str(data.id))
            redirect.set_cookie(key="name", value=function.encrypt(data.name))
            redirect.set_cookie(key="lastname", value=function.encrypt(data.lastname))
            redirect.set_cookie(key="username", value=function.encrypt(data.username))
            return redirect
        else:
            return JSONResponse({"error": "Неверный логин или пароль"}, status_code=400)

@app.get("/", tags="Главная")     
async def main(request: Request):
    if request.cookies.get("id"):        
        return templates.TemplateResponse("main.html", {"request":request, "grades":grades, "user":function.decrypt(request.cookies.get("username"))})
    else:
        return templates.TemplateResponse("main.html", {"request":request, "grades":grades})

@app.get("/privacypolicy", tags="Политика конфиденциальности")
async def privacy_policy(request: Request):
    user = None
    if request.cookies.get("id"):
        user = function.decrypt(request.cookies.get("username"))
    
    return templates.TemplateResponse("privacypolicy.html", {
        "request": request,
        "user": user
    })

@app.get("/grade/{grade}")
async def grade(request: Request, grade: str):
    with Session(init.engine) as conn:
        stmt = select(init.User).where(init.User.grade == grade)
        data = conn.execute(stmt).scalars().all()
        users = []
        if data:
            for user in data:
                users.append({
                    "name": user.name,
                    "lastname": user.lastname,
                    "username": user.username,
                })
            
            # СОРТИРОВКА ПО АЛФАВИТУ: сначала по фамилии, затем по имени
            users.sort(key=lambda x: (x['lastname'].lower(), x['name'].lower()))

    if request.cookies.get("id"):
        return templates.TemplateResponse("users.html", {
            "request": request, 
            "users": users, 
            "user": function.decrypt(request.cookies.get("username")),
            "current_grade": grade  # Добавляем для отображения в заголовке
        })
    else:
        return templates.TemplateResponse("users.html", {
            "request": request, 
            "users": users,
            "current_grade": grade  # Добавляем для отображения в заголовке
        })
    
@app.get("/profile/{user}")
async def user(request: Request, user: str):
    current_user_cookie = request.cookies.get("username")
    current_user = function.decrypt(current_user_cookie) if current_user_cookie else None
    
    with Session(init.engine) as conn:
        stmt = select(init.Reword).where(init.Reword.owner == user)
        data = conn.execute(stmt).scalars().all()
        rewords = []
        if data:
            for row in data:
                rewords.append({
                    "id": row.id,
                    "owner": row.owner,
                    "name": row.name,
                    "image_path": row.image_path,
                })
        return templates.TemplateResponse("user.html", {
            "request": request, 
            "rewords": rewords, 
            "profile_owner": user, 
            "current_user": current_user
        })

# Страница редактирования достижения
@app.get("/edit-reword/{reword_id}")
async def edit_reword_page(request: Request, reword_id: int):
    # Проверяем авторизацию
    current_user_cookie = request.cookies.get("username")
    if not current_user_cookie:
        return RedirectResponse("/login", status_code=303)
    
    current_user = function.decrypt(current_user_cookie)
    
    with Session(init.engine) as conn:
        # Получаем достижение для редактирования
        stmt = select(init.Reword).where(init.Reword.id == reword_id)
        reword = conn.execute(stmt).scalar_one_or_none()
        
        if not reword:
            return JSONResponse({"error": "Достижение не найдено"}, status_code=404)
        
        # Проверяем, что пользователь редактирует свое достижение
        if reword.owner != current_user:
            return JSONResponse({"error": "Недостаточно прав"}, status_code=403)
        
        return templates.TemplateResponse("edit_reword.html", {
            "request": request,
            "reword": reword,
            "current_user": current_user
        })
    
@app.post("/add-reword")
async def add_reword(
    owner: str = Form(...),
    name: str = Form(...),
    image: UploadFile = File(...)
):
    # Генерируем уникальное имя файла
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = image.filename.split('.')[-1] if '.' in image.filename else 'jpg'
    filename = f"{owner}_{timestamp}.{file_extension}"
    file_path = uploads_dir / filename
    
    # Сохраняем файл
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)
    
    # Сохраняем в базу данных
    with Session(init.engine) as conn:
        new_reword = init.Reword(
            owner=owner,
            name=name,
            image_path=filename
        )
        conn.add(new_reword)
        conn.commit()
    
    return RedirectResponse(url=f"/profile/{owner}", status_code=303)

# Функция редактирования достижения
@app.post("/edit-reword/{reword_id}")
async def edit_reword(
    request: Request,
    reword_id: int,
    name: str = Form(...),
    image: UploadFile = File(None)
):
    # Проверяем авторизацию
    current_user_cookie = request.cookies.get("username")
    if not current_user_cookie:
        return RedirectResponse("/login", status_code=303)
    
    current_user = function.decrypt(current_user_cookie)
    
    with Session(init.engine) as conn:
        # Получаем достижение для редактирования
        stmt = select(init.Reword).where(init.Reword.id == reword_id)
        reword = conn.execute(stmt).scalar_one_or_none()
        
        if not reword:
            return JSONResponse({"error": "Достижение не найдено"}, status_code=404)
        
        # Проверяем, что пользователь редактирует свое достижение
        if reword.owner != current_user:
            return JSONResponse({"error": "Недостаточно прав"}, status_code=403)
        
        # Обновляем описание
        update_data = {"name": name}
        
        # Если загружено новое изображение
        if image and image.filename:
            # Удаляем старое изображение
            if reword.image_path:
                old_file_path = uploads_dir / reword.image_path
                if old_file_path.exists():
                    old_file_path.unlink()
            
            # Сохраняем новое изображение
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_extension = image.filename.split('.')[-1] if '.' in image.filename else 'jpg'
            filename = f"{current_user}_{timestamp}.{file_extension}"
            file_path = uploads_dir / filename
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(image.file, buffer)
            
            update_data["image_path"] = filename
        
        # Обновляем запись в БД
        update_stmt = (
            update(init.Reword)
            .where(init.Reword.id == reword_id)
            .values(**update_data)
        )
        conn.execute(update_stmt)
        conn.commit()
    
    return RedirectResponse(url=f"/profile/{current_user}", status_code=303)

# Функция удаления достижения
@app.post("/delete-reword/{reword_id}")
async def delete_reword(
    request: Request,
    reword_id: int
):
    # Проверяем авторизацию
    current_user_cookie = request.cookies.get("username")
    if not current_user_cookie:
        return RedirectResponse("/login", status_code=303)
    
    current_user = function.decrypt(current_user_cookie)
    
    with Session(init.engine) as conn:
        # Получаем награду для проверки владельца
        stmt = select(init.Reword).where(init.Reword.id == reword_id)
        reword = conn.execute(stmt).scalar_one_or_none()
        
        if not reword:
            return JSONResponse({"error": "Награда не найдена"}, status_code=404)
        
        # Проверяем, что пользователь удаляет свою награду
        if reword.owner != current_user:
            return JSONResponse({"error": "Недостаточно прав"}, status_code=403)
        
        # Удаляем файл изображения
        if reword.image_path:
            file_path = uploads_dir / reword.image_path
            if file_path.exists():
                file_path.unlink()
        
        # Удаляем запись из БД
        delete_stmt = sql_delete(init.Reword).where(init.Reword.id == reword_id)
        conn.execute(delete_stmt)
        conn.commit()
    
    return RedirectResponse(url=f"/profile/{current_user}", status_code=303)

if __name__ == "__main__":
    init.Base.metadata.create_all(init.engine)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)