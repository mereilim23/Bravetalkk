import uuid
import json
import os
from datetime import datetime

from fastapi import FastAPI, Request, Form, Response, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from database import db

app = FastAPI()

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

sessions = {}

# Путь к файлу с отзывами
REVIEWS_FILE = "data/reviews.json"

# Создайте директорию и файл если их нет
os.makedirs("data", exist_ok=True)
if not os.path.exists(REVIEWS_FILE):
    with open(REVIEWS_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

# Создаем таблицу корзины при запуске
db.create_cart_table()


# Вспомогательная функция для получения текущего пользователя
def get_current_user(request: Request):
    session_id = request.cookies.get("session_id")
    if session_id and session_id in sessions:
        email = sessions[session_id]
        return db.get_user_by_email(email)
    return None


@app.get(path="/", response_class=HTMLResponse)
async def read_index(request: Request):
    return templates.TemplateResponse("2.html", {"request": request, "title": "Главная"})


@app.get(path="/login", response_class=HTMLResponse)
async def read_about(request: Request):
    return templates.TemplateResponse("3.html", {"request": request, "title": "Логин"})


@app.post(path="/login", response_class=HTMLResponse)
def login(request: Request, response: Response, email: str = Form(...), password: str = Form(...)):
    user = db.get_user_by_email(email)
    print(user)
    if not user or str(user['Password']) != password:
        return templates.TemplateResponse("3.html", {"request": request, "error": "Неверный логин или пароль"})

    session_id = str(uuid.uuid4())
    sessions[session_id] = email

    response = RedirectResponse(url="/profile", status_code=302)
    response.set_cookie(key="session_id", value=session_id, httponly=True)
    return response


@app.get("/logout")
def logout(response: Response, request: Request):
    session_id = request.cookies.get("session_id")
    if session_id and session_id in sessions:
        del sessions[session_id]

    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.get(path="/register", response_class=HTMLResponse)
async def register_form(request: Request):
    return templates.TemplateResponse("4.html", {"request": request, "title": "Тіркелу"})


@app.post(path="/register", response_class=HTMLResponse)
async def register_user(
        request: Request,
        name: str = Form(...),
        surname: str = Form(...),
        email: str = Form(...),
        password: str = Form(...)
):
    if not name or not surname or not email or not password:
        return templates.TemplateResponse("4.html", {
            "request": request,
            "title": "Тіркелу",
            "error": "Барлық өрістер міндетті толтырылуы керек!",
            "name": name,
            "surname": surname,
            "email": email
        })

    success = db.insert_user(name, surname, email, password)

    if success:
        return RedirectResponse(url="/", status_code=303)
    else:
        return templates.TemplateResponse("4.html", {
            "request": request,
            "title": "Тіркелу",
            "error": "Бұл email бойынша пайдаланушы тіркелген немесе қате орын алды!",
            "name": name,
            "surname": surname,
            "email": email
        })


@app.get("/admin/users")
async def view_users(request: Request):
    users = db.get_all_users()
    return templates.TemplateResponse("users.html", {
        "request": request,
        "title": "Пользователи",
        "users": users
    })


@app.get(path="/exercises", response_class=HTMLResponse)
async def read_exercises(request: Request):
    exercises = db.get_all_exercises()
    user = get_current_user(request)

    # Проверяем, какие упражнения уже в корзине
    cart_items = {}
    if user:
        cart_items_list = db.get_cart_items(user['Email'])
        for item in cart_items_list:
            if item['item_type'] == 'exercise':
                cart_items[item['item_id']] = True

    return templates.TemplateResponse("jat1.html", {
        "request": request,
        "title": "Упражнения",
        "exercises": exercises,
        "cart_items": cart_items,
        "user": user
    })


@app.get(path="/exercise/{exercise_id}", response_class=HTMLResponse)
async def read_exercise(request: Request, exercise_id: int):
    exercise = db.get_exercise_by_id(exercise_id)
    user = get_current_user(request)

    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    # Проверяем, в корзине ли упражнение
    in_cart = False
    if user:
        in_cart = db.is_in_cart(user['Email'], exercise_id, 'exercise')

    return templates.TemplateResponse("video1.html", {
        "request": request,
        "title": exercise.get('name', f'Exercise {exercise_id}'),
        "exercise": exercise,
        "user": user,
        "in_cart": in_cart
    })


@app.get(path="/motivation", response_class=HTMLResponse)
async def read_motivations(request: Request):
    motivations = db.get_all_motivations()
    user = get_current_user(request)

    # Проверяем, какие мотивации уже в корзине
    cart_items = {}
    if user:
        cart_items_list = db.get_cart_items(user['Email'])
        for item in cart_items_list:
            if item['item_type'] == 'motivation':
                cart_items[item['item_id']] = True

    return templates.TemplateResponse("7.html", {
        "request": request,
        "title": "Мотивациялар",
        "motivations": motivations,
        "cart_items": cart_items,
        "user": user
    })


@app.get(path="/motivation/{motivation_id}", response_class=HTMLResponse)
async def read_motivation(request: Request, motivation_id: int):
    motivation = db.get_motivation_by_id(motivation_id)
    user = get_current_user(request)

    if not motivation:
        raise HTTPException(status_code=404, detail="Motivation not found")

    # Проверяем, в корзине ли мотивация
    in_cart = False
    if user:
        in_cart = db.is_in_cart(user['Email'], motivation_id, 'motivation')

    return templates.TemplateResponse("9.html", {
        "request": request,
        "title": motivation.get('name', f'Motivation {motivation_id}'),
        "motivation": motivation,
        "user": user,
        "in_cart": in_cart
    })


@app.get(path="/otzyv", response_class=HTMLResponse)
async def read_contact(request: Request):
    try:
        with open(REVIEWS_FILE, "r", encoding="utf-8") as f:
            reviews = json.load(f)
    except:
        reviews = []

    user = get_current_user(request)

    return templates.TemplateResponse("otz.html", {
        "request": request,
        "title": "Пікірлер",
        "reviews": reviews,
        "user": user
    })


@app.get(path="/profile", response_class=HTMLResponse)
async def read_profile(request: Request):
    user = get_current_user(request)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    return templates.TemplateResponse("avtor.html", {
        "request": request,
        "title": "Профиль",
        "first_name": user['Name'],
        "last_name": user['Surname'],
        "email": user['Email']
    })


# Маршруты для корзины
@app.get("/cart", response_class=HTMLResponse)
async def view_cart(request: Request):
    user = get_current_user(request)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    cart_items = db.get_cart_items(user['Email'])

    return templates.TemplateResponse("cart.html", {
        "request": request,
        "title": "Менің сақталғандарым",
        "user": user,
        "cart_items": cart_items
    })


@app.post("/cart/add")
async def add_to_cart(request: Request, item_id: int = Form(...), item_type: str = Form(...)):
    user = get_current_user(request)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    success = db.add_to_cart(user['Email'], item_id, item_type)

    if success:
        return RedirectResponse(url=request.headers.get('referer', '/'), status_code=303)
    else:
        raise HTTPException(status_code=400, detail="Не удалось добавить в корзину")


@app.post("/cart/remove")
async def remove_from_cart(request: Request, item_id: int = Form(...), item_type: str = Form(...)):
    user = get_current_user(request)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    success = db.remove_from_cart(user['Email'], item_id, item_type)

    if success:
        return RedirectResponse(url=request.headers.get('referer', '/'), status_code=303)
    else:
        raise HTTPException(status_code=400, detail="Не удалось удалить из корзины")


# API для AJAX операций с корзиной
@app.post("/api/cart/toggle")
async def toggle_cart_item(request: Request):
    user = get_current_user(request)

    if not user:
        return JSONResponse({"success": False, "error": "Требуется авторизация"}, status_code=401)

    data = await request.json()
    item_id = data.get("item_id")
    item_type = data.get("item_type")

    if not item_id or not item_type:
        return JSONResponse({"success": False, "error": "Не указан item_id или item_type"}, status_code=400)

    # Проверяем, есть ли уже в корзине
    is_in_cart = db.is_in_cart(user['Email'], item_id, item_type)

    if is_in_cart:
        # Удаляем из корзины
        success = db.remove_from_cart(user['Email'], item_id, item_type)
        action = "removed"
    else:
        # Добавляем в корзину
        success = db.add_to_cart(user['Email'], item_id, item_type)
        action = "added"

    if success:
        return JSONResponse({
            "success": True,
            "action": action,
            "in_cart": not is_in_cart
        })
    else:
        return JSONResponse({"success": False, "error": "Ошибка операции"}, status_code=500)


@app.get("/api/cart/count")
async def get_cart_count(request: Request):
    user = get_current_user(request)

    if not user:
        return JSONResponse({"count": 0})

    cart_items = db.get_cart_items(user['Email'])
    return JSONResponse({"count": len(cart_items)})


# Новые API endpoints для отзывов
@app.get("/api/current-user")
async def get_current_user_api(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


@app.post("/api/reviews")
async def create_review(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    data = await request.json()

    try:
        with open(REVIEWS_FILE, "r", encoding="utf-8") as f:
            reviews = json.load(f)
    except:
        reviews = []

    new_review = {
        "id": len(reviews) + 1,
        "user_name": f"{user['Name']} {user['Surname']}",
        "user_initials": f"{user['Name'][0]}{user['Surname'][0]}".upper(),
        "text": data["text"],
        "date": data["date"]
    }

    reviews.insert(0, new_review)

    with open(REVIEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)

    return {"success": True}


@app.get("/api/reviews")
async def get_reviews():
    try:
        with open(REVIEWS_FILE, "r", encoding="utf-8") as f:
            reviews = json.load(f)
        return reviews
    except:
        return []

# Добавить этот endpoint в main.py после других маршрутов
@app.get("/check-auth")
async def check_auth(request: Request):
    user = get_current_user(request)
    return {"authenticated": user is not None}


# Добавь эти маршруты в main.py после других маршрутов

@app.get("/test", response_class=HTMLResponse)
async def take_test(request: Request):
    return templates.TemplateResponse("test.html", {
        "request": request,
        "title": "Сынақ - Қорқынышыңызды анықтаңыз"
    })


@app.get("/test-result", response_class=HTMLResponse)
async def test_result(request: Request):
    # Получаем параметры из URL
    score = request.query_params.get("score", "0")

    # Определяем тип страха по баллам
    fear_type = ""
    advice = ""

    score_int = int(score)

    if score_int <= 10:
        fear_type = "Азайған қорқыныш"
        advice = "Сізде салыстырмалы түрде азайған қорқыныш бар. Бұл көбінесе жағымды сыртқы факторлар мен сіздің позитивті көзқарасыңызбен байланысты. Өз сәттеріңізді есте сақтап, шағын аудиториялармен бастаңыз."
    elif score_int <= 18:
        fear_type = "Орташа қорқыныш"
        advice = "Сізде орташа деңгейдегі қорқыныш бар, бұл көпшілік адамдарда кездеседі. Тәжірибе арқылы осы қорқынышты азайта аласыз. Кішігірім презентациялардан бастап, біртіндеп күрделірек жағдайларға көшіңіз."
    elif score_int <= 26:
        fear_type = "Жоғары қорқыныш"
        advice = "Сізде айтарлықтай қорқыныш бар. Бұл көбінесе мінсіз болуға ұмтылыспен байланысты болуы мүмкін. Өзіңізге мейірімді болыңыз, қателердің қалыпты екенін түсініңіз. Техникалық әдістерді (тыныс алу жаттығулары, бейнелеу) қолданыңыз."
    else:
        fear_type = "Өте жоғары қорқыныш"
        advice = "Сізде өте жоғары деңгейдегі қорқыныш бар. Бұл көбінесе терен психологиялық факторлармен байланысты болуы мүмкін. Кәсіби көмек (психолог немесе коуч) пайдалы болуы мүмкін. Өте қадамдық тәсілмен жұмыс істеңіз: алдымен жеке, кейін бір адамға, содан кейін шағын топқа сөйлеу."

    return templates.TemplateResponse("rez.html", {
        "request": request,
        "title": "Сынақ нәтижесі",
        "score": score,
        "fear_type": fear_type,
        "advice": advice,
        "max_score": 40
    })

# Закрываем соединение при завершении приложения
@app.on_event("shutdown")
def shutdown_event():
    db.close()