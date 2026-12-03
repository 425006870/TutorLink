# TutorLink — Peer Tutoring & Learning Support System

TutorLink links students with needed support with students who can provide it. Volunteers list what tutoring they are able to provide. Students search for and book sessions. An administrator manages the tutors and sessions through a dashboard on a computer. The system is designed around the "Tanglaw" theme.

## Features

- **User Roles**: Register and log in as either a **Student** or a **Tutor**. 
- **Session Management**: Tutors can create and manage tutoring sessions (subject, topic, date, time, slots, and location).
- **Booking System**: Students can book available slots, view their bookings, and cancel if needed.
- **Feedback and Ratings**: Students can rate a session once it is marked completed.
- **JSON API**: Lists sessions and subjects. Staff log in with a token to approve or reject tutors and delete sessions.
- **Admin Dashboard**: A Tkinter desktop app that connects to the website through the API.
- **Clean Minimalist Design**: Custom warm-toned styling ("Tanglaw" amber theme) for a comfortable user experience.

---

## Tech Stack

- **Backend**: Python 3.x, Django 4.2
- **Database**: SQLite (for development)
- **Frontend**: HTML5, Custom CSS, Django Templates
- **Desktop**: Tkinter

---

## Local Installation & Setup

Follow these steps to set up and run the project locally on your machine:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/425006870/TutorLink.git
   cd TutorLink
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # On Windows (Command Prompt):
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the root directory and add your secret key:
   ```env
   DJANGO_SECRET_KEY=your-secret-key-here
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   ```

5. **Run database migrations:**
   ```bash
   python manage.py migrate
   ```

6. **Create a superuser (for Django admin and the desktop dashboard):**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

8. Open your browser and go to: `http://127.0.0.1:8000/`

9. **Add subjects:** log in at `http://127.0.0.1:8000/admin/` with your superuser account and add at least one **Subject**, so tutors can post sessions.

---

## Admin Dashboard

Keep the server running. Open a second terminal in the project folder, activate the virtual environment, then run:

```bash
python desktop/admin_dashboard.py
```

Log in with a staff or superuser account. From the dashboard you can approve or reject tutors, view sessions, and delete sessions.

---

## API Endpoints

All endpoints start with `/api/`. Requests that send data use form data, and responses are JSON. Rate limit errors also return JSON.

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `token/` | Staff username and password | Returns a token that expires after 8 hours |
| GET | `sessions/` | Public | Lists tutoring sessions |
| GET | `subjects/` | Public | Lists subjects |
| GET | `tutors/` | Staff token | Lists tutors and their approval status |
| POST | `tutors/<id>/status/` | Staff token | Sets `status` to `approved` or `rejected` |
| POST | `sessions/<id>/delete/` | Staff token | Deletes a session |

Send the token in this header: `Authorization: Token <your-token>`

Each endpoint allows 100 requests per 5 minutes from the same IP address.
