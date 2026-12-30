
# 🚀 Portify AI

### Build Your Professional Identity with AI

Portify AI is an AI-powered personal portfolio platform designed to help individuals create, customize, and manage their professional portfolios.

The platform aims to make portfolio creation easier for students, developers, and professionals by providing a user-friendly interface and intelligent portfolio-building capabilities.

---

## ✨ Features

- 👤 User Registration and Login
- 🔐 User Authentication
- 🎨 Personalized Portfolio Management
- 💼 Professional Profile Creation
- 📱 Responsive User Interface
- 🤖 AI-powered portfolio features (under development)
- 🗂️ Organized portfolio sections
- 🛠️ Django-powered backend

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| HTML5 | Webpage structure |
| CSS3 | Styling |
| JavaScript | Frontend interactivity |
| SQLite / MySQL | Database |
| Git & GitHub | Version control |

---

## 📂 Project Structure

```text
portify-ai/
│
├── accounts/
│   └── User authentication
│
├── portfolios/
│   └── Portfolio management
│
├── templates/
│   └── HTML templates
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ⚙️ Installation and Setup

Follow these steps to download and run Portify AI on your local machine.

### 1. Prerequisites

Make sure you have installed:

- Python 3.10 or above
- Git
- VS Code (recommended)
- MySQL (if using MySQL database)

### 2. Clone the Repository

Open your terminal or PowerShell and run:

```bash
git clone https://github.com/YOUR_USERNAME/portify-ai.git
```

Navigate to the project directory:

```bash
cd portify-ai
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

For Windows CMD:

```cmd
venv\Scripts\activate
```

### 5. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

If you don't have a requirements.txt file, install Django first:

```bash
pip install django
```

### 6. Configure Environment Variables

Create a `.env` file in the project root if your project uses environment variables.

Example:

```env
SECRET_KEY=your_secret_key
DEBUG=True
DB_ENGINE=sqlite
```

For MySQL, configure the appropriate database engine, database name, username, password, host and port according to your Django settings.

**Important:** Never upload your `.env` file or secret credentials to GitHub.

### 7. Apply Database Migrations

Run the following commands:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Create Superuser (Optional)

To access the Django admin panel:

```bash
python manage.py createsuperuser
```

Follow the instructions to create your admin account.

### 9. Run the Development Server

Start the Django development server:

```bash
python manage.py runserver
```

Open your browser and visit:

**http://127.0.0.1:8000/**

Your Portify AI application should now be running locally!

---

## 🧪 Development

To stop the development server, press:

```text
CTRL + C
```

To check your installed Django version:

```bash
python -m django --version
```

---

## 🔒 Security

- Never expose Django secret keys.
- Never upload database passwords.
- Keep `.env` files out of Git.
- Use `DEBUG=False` in production.
- Configure secure settings before deployment.

---

## 🚧 Project Status

<kbd>Under Development</kbd>

Portify AI is currently under development. New features, improvements, and AI integrations will be added in future updates.

---

## 👨‍💻 Developer

**Harish Kumar K**

B.Tech – Artificial Intelligence and Data Science

Interested in Artificial Intelligence, Machine Learning, Data Science and Full-Stack Development.

---

## 🤝 Contributions

Suggestions, feedback, and contributions are welcome!

---

⭐ If you like this project, don't forget to give it a star on GitHub.

**Made with ❤️ by Harish Kumar**
