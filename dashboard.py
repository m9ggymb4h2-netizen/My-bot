from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return """
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>شاليه مطر</title>
        <style>
            body {
                background: #07182d;
                color: white;
                font-family: Arial;
                text-align: center;
                padding: 30px;
            }
            h1 { color: #39a9ff; }
            .card {
                background: #102b49;
                padding: 20px;
                margin: 15px auto;
                border-radius: 12px;
                max-width: 400px;
            }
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

        <p>مرحباً بك في لوحة تحكم شاليه مطر</p>
    </body>
    </html>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
