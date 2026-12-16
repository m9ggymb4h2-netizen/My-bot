import os
from flask import Flask, request, session, redirect

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret")

PASSWORD = os.getenv("DASHBOARD_PASSWORD")

LOGIN_PAGE = """
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>دخول شاليه مطر</title>
<style>
body {
    background:#07182d;
    color:white;
    font-family:Arial;
    text-align:center;
    padding:50px 20px;
}
.card {
    background:#102b49;
    padding:25px;
    margin:auto;
    max-width:350px;
    border-radius:15px;
}
input,button {
    padding:12px;
    margin:10px;
    border-radius:8px;
    border:0;
}
button {
    background:#168de0;
    color:white;
}
</style>
</head>
<body>
<div class="card">
<h1>شاليه مطر</h1>
<h2>تسجيل الدخول</h2>
<form method="POST">
<input type="password" name="password" placeholder="كلمة المرور" required>
<br>
<button type="submit">دخول</button>
</form>
{{ error }}
</div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if not PASSWORD:
        return "يجب إعداد كلمة مرور اللوحة أولاً.", 503

    if request.method == "POST":
        if request.form.get("password") == PASSWORD:
            session["logged_in"] = True
            return redirect("/panel")
        return LOGIN_PAGE.replace("{{ error }}", "كلمة المرور غير صحيحة.")

    if session.get("logged_in"):
        return redirect("/panel")

    return LOGIN_PAGE.replace("{{ error }}", "")

@app.route("/panel")
def panel():
    if not session.get("logged_in"):
        return redirect("/")

    return """
    <html lang="ar" dir="rtl">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>شاليه مطر</title>
    <style>
    body {
        background:#07182d;
        color:white;
        font-family:Arial;
        text-align:center;
        padding:30px;
    }
    h1 {color:#39a9ff;}
    .card {
        background:#102b49;
        padding:20px;
        margin:15px auto;
        border-radius:12px;
        max-width:400px;
    }
    a {color:#39a9ff;}
    </style>
    </head>
    <body>
    <h1>شاليه مطر</h1>
    <h2>لوحة التحكم الرئيسية</h2>
    <div class="card">🎫 نظام التذاكر</div>
    <div class="card">⛓️ نظام السجن</div>
    <div class="card">🛡️ نظام الحماية</div>
    <div class="card">💰 نظام البنك</div>
    <div class="card">🎮 نظام الألعاب</div>
    <div class="card">⚙️ إدارة الصلاحيات</div>
    <a href="/logout">تسجيل الخروج</a>
    </body>
    </html>
    """

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
