"""TutorLink admin dashboard. Talks to Django only through the JSON API."""
import json
import tkinter as tk
from tkinter import messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000/api/"


class ApiClient:
    def __init__(self):
        self.token = None

    def call(self, path, data=None):
        body = urlencode(data).encode() if data is not None else None
        request = Request(BASE_URL + path, data=body)
        if self.token:
            request.add_header("Authorization", "Token " + self.token)
        try:
            with urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode())
        except HTTPError as error:
            try:
                body = error.read().decode()
                message = json.loads(body).get("error", f"Server error {error.code}")
            except (json.JSONDecodeError, KeyError):
                message = f"Server error {error.code}"
            raise RuntimeError(message)
        except URLError:
            raise RuntimeError("Cannot reach the server. Is runserver running?")


class Dashboard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TutorLink Admin")
        self.geometry("850x450")
        self.api = ApiClient()
        self.show_login()

    def run_safely(self, action):
        try:
            action()
        except (RuntimeError, OSError) as error:
            messagebox.showerror("Error", str(error))

    def show_login(self):
        self.login_frame = ttk.Frame(self, padding=30)
        self.login_frame.pack(expand=True)
        ttk.Label(self.login_frame, text="Username").grid(row=0, column=0, pady=5)
        self.username = ttk.Entry(self.login_frame)
        self.username.grid(row=0, column=1)
        ttk.Label(self.login_frame, text="Password").grid(row=1, column=0, pady=5)
        self.password = ttk.Entry(self.login_frame, show="*")
        self.password.grid(row=1, column=1)
        ttk.Button(
            self.login_frame, text="Log in",
            command=lambda: self.run_safely(self.login),
        ).grid(row=2, column=0, columnspan=2, pady=10)

    def login(self):
        result = self.api.call("token/", {
            "username": self.username.get(),
            "password": self.password.get(),
        })
        self.api.token = result.get("token", "")
        self.login_frame.destroy()
        self.show_main()

    def make_table(self, parent, columns):
        table = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column in columns:
            table.heading(column, text=column.replace("_", " ").title())
            table.column(column, width=100)
        table.pack(fill="both", expand=True, padx=5, pady=5)
        return table

    def add_button(self, parent, text, action):
        ttk.Button(
            parent, text=text, command=lambda: self.run_safely(action)
        ).pack(side="left", padx=5, pady=5)

    def show_main(self):
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True)

        tutor_tab = ttk.Frame(tabs)
        tabs.add(tutor_tab, text="Tutors")
        self.tutors = self.make_table(
            tutor_tab, ("id", "username", "course", "year_level", "status"))
        self.add_button(tutor_tab, "Approve", lambda: self.set_status("approved"))
        self.add_button(tutor_tab, "Reject", lambda: self.set_status("rejected"))
        self.add_button(tutor_tab, "Refresh", self.refresh)

        session_tab = ttk.Frame(tabs)
        tabs.add(session_tab, text="Sessions")
        self.sessions = self.make_table(
            session_tab,
            ("id", "tutor", "subject", "date", "start_time", "slots_left", "status"))
        self.add_button(session_tab, "Delete", self.delete_session)
        self.add_button(session_tab, "Refresh", self.refresh)

        self.run_safely(self.refresh)

    def fill(self, table, data):
        table.delete(*table.get_children())
        for item in data:
            table.insert("", "end", values=[
                item.get(column, "") for column in table["columns"]
            ])

    def refresh(self):
        self.fill(self.tutors, self.api.call("tutors/"))
        self.fill(self.sessions, self.api.call("sessions/"))

    def selected_id(self, table):
        selection = table.selection()
        if not selection:
            raise RuntimeError("Select a row first.")
        return table.set(selection[0], "id")

    def set_status(self, status):
        pk = self.selected_id(self.tutors)
        self.api.call(f"tutors/{pk}/status/", {"status": status})
        self.refresh()

    def delete_session(self):
        pk = self.selected_id(self.sessions)
        if messagebox.askyesno("Confirm", "Delete this session and its bookings?"):
            self.api.call(f"sessions/{pk}/delete/", {})
            self.refresh()


if __name__ == "__main__":
    Dashboard().mainloop()