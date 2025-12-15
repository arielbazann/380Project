import tkinter as tk
from tkinter import ttk, messagebox
import calendar
from datetime import datetime, date, timedelta
import json
import os

calendar.setfirstweekday(calendar.SUNDAY)
DATA_FILE = "umd_planner_data.json"

# UMD theme colors
UMD_RED = "#E21833"
UMD_BLACK = "#000000"
UMD_GOLD = "#FFD200"
UMD_LIGHT = "#FFF5CC"

# Legend colors
COLOR_NO_ITEMS = "white"
COLOR_UMD_ONLY = UMD_LIGHT
COLOR_TASK_ONLY = "#D0F0C0"
COLOR_BOTH = "#FFCC80"

UMD_EVENTS = {
    "2025-09-01": ["Labor Day (Federal Holiday)"],
    "2025-09-02": ["Fall 2025 Classes Begin"],
    "2025-10-13": ["Fall Break"],
    "2025-10-14": ["Fall Break"],
    "2025-11-26": ["Thanksgiving Recess"],
    "2025-11-27": ["Thanksgiving Recess"],
    "2025-11-28": ["Thanksgiving Recess"],
    "2025-11-29": ["Thanksgiving Recess"],
    "2025-11-30": ["Thanksgiving Recess"],
    "2025-12-12": ["Last Day of Fall 2025 Classes"],
    "2025-12-13": ["Reading Day"],
    "2025-12-15": ["Final Exams Begin"],
    "2025-12-20": ["Final Exams End"],
    "2026-01-26": ["Spring 2026 classes begin"],
    "2026-03-16": ["Spring Break begins"],
    "2026-03-22": ["Spring Break ends"],
    "2026-05-08": ["Last day of classes"],
    "2026-05-11": ["Final exams begin"],
    "2026-05-18": ["Final exams end"],
}

class Course:
    def __init__(self, code, name, color=None):
        self.code = code
        self.name = name
        self.color = color

    def to_dict(self):
        return {
            "code": self.code,
            "name": self.name,
            "color": self.color,
        }

def course_from_dict(data_dict):
    return Course(
        code=data_dict.get("code"),
        name=data_dict.get("name"),
        color=data_dict.get("color"),
    )

class Task:
    def __init__(self, title, due_date, course_code=None,
                 priority=1, notes="", done=False):
        self.title = title
        self.due_date = due_date
        self.course_code = course_code
        self.priority = priority
        self.notes = notes
        self.done = done

    def to_dict(self):
        return {
            "title": self.title,
            "due_date": self.due_date.isoformat(),
            "course_code": self.course_code,
            "priority": self.priority,
            "notes": self.notes,
            "done": self.done,
        }

def task_from_dict(data_dict):
    # Convert date string back into a date object
    due_str = data_dict.get("due_date")

    try:
        due_date_obj = date.fromisoformat(due_str)
    except:
        due_date_obj = date.today()  # fallback safety

    return Task(
        title=data_dict.get("title", ""),
        due_date=due_date_obj,
        course_code=data_dict.get("course_code"),
        priority=data_dict.get("priority", 1),
        notes=data_dict.get("notes", ""),
        done=data_dict.get("done", False),
    )



class PlannerData:
    def __init__(self):
        self.courses = {}
        self.tasks = []
        self.load()

    def load(self):
        if not os.path.exists(DATA_FILE):
            return
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)

        for c in raw.get("courses", []):
            course = course_from_dict(c)
            self.courses[course.code] = course

        for t in raw.get("tasks", []):
            self.tasks.append(task_from_dict(t))

    def save(self):
        raw = {
            "courses": [c.to_dict() for c in self.courses.values()],
            "tasks": [t.to_dict() for t in self.tasks],
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(raw, f, indent=2)

    # course methods
    def add_course(self, course):
        self.courses[course.code] = course
        self.save()

    def remove_course(self, code):
        if code in self.courses:
            del self.courses[code]
            self.tasks = [t for t in self.tasks if t.course_code != code]
            self.save()

    # task methods
    def _task_sort_key(self, task):
        return (task.due_date, -task.priority)

    def add_task(self, task):
        self.tasks.append(task)
        self.tasks.sort(key=self._task_sort_key)
        self.save()

    def toggle_task_done(self, task):
        task.done = not task.done
        self.save()

    def tasks_for_date(self, target_date):
        result = []
        for task in self.tasks:
            if task.due_date == target_date:
                result.append(task)
        return result

    def tasks_for_range(self, start_date, end_date):
        result = []
        for task in self.tasks:
            if start_date <= task.due_date <= end_date:
                result.append(task)
        return result

    def tasks_today(self):
        today = date.today()
        return self.tasks_for_date(today)

    def tasks_next_days(self, days=7):
        today = date.today()
        return self.tasks_for_range(today, today + timedelta(days=days))

    def counts_by_course(self, tasks):

        counts = {}
        for task in tasks:
            course_code = task.course_code or "(No course)"
            if course_code in counts:
                counts[course_code] += 1
            else:
                counts[course_code] = 1
        return counts


class UMDPlannerApp:
    def __init__(self, root):
        self.root = root
        self.data = PlannerData()

        now = datetime.now()
        self.current_year = now.year
        self.current_month = now.month

        self.root.title("University of Maryland Student Planner")
        self.root.configure(bg=UMD_RED)

        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        # top banner
        banner = tk.Label(
            self.root,
            text="University of Maryland Student Planner",
            font=("Serif Sans", 18, "bold"),
            fg="white",
            bg=UMD_RED,
            pady=8,
        )
        banner.pack(fill="x")

        main_frame = tk.Frame(self.root, bg=UMD_RED)
        main_frame.pack(fill="both", expand=True)

        # sidebar
        self.sidebar = tk.Frame(main_frame, bg=UMD_BLACK, width=220)
        self.sidebar.pack(side="left", fill="y")

        # main content
        content = tk.Frame(main_frame, bg="white")
        content.pack(side="right", fill="both", expand=True)

        self.build_sidebar(self.sidebar)

        # tabs
        self.notebook = ttk.Notebook(content)
        self.notebook.pack(fill="both", expand=True)

        self.month_frame = tk.Frame(self.notebook, bg=UMD_RED)
        self.agenda_frame = tk.Frame(self.notebook, bg="black")
        self.courses_frame = tk.Frame(self.notebook, bg="black")

        self.notebook.add(self.month_frame, text="Month")
        self.notebook.add(self.agenda_frame, text="Agenda")
        self.notebook.add(self.courses_frame, text="Courses")

        self.build_month_view()
        self.build_agenda_view()
        self.build_courses_view()

    def build_sidebar(self, sidebar):
        title = tk.Label(
            sidebar,
            text="Today",
            fg="white",
            bg=UMD_BLACK,
            font=("Serif Sans", 14, "bold"),
        )
        title.pack(pady=(10, 5))

        self.today_label = tk.Label(
            sidebar,
            text="",
            fg="white",
            bg=UMD_BLACK,
        )
        self.today_label.pack()

        self.today_tasks_label = tk.Label(
            sidebar,
            text="",
            fg="white",
            bg=UMD_BLACK,
            justify="left",
        )
        self.today_tasks_label.pack(pady=(5, 10))

        week_title = tk.Label(
            sidebar,
            text="Next 7 days",
            fg=UMD_GOLD,
            bg=UMD_BLACK,
            font=("Serif Sans", 12, "bold"),
        )
        week_title.pack(pady=(10, 5))

        self.week_tasks_label = tk.Label(
            sidebar,
            text="",
            fg="white",
            bg=UMD_BLACK,
            justify="left",
        )
        self.week_tasks_label.pack()

        add_task_btn = tk.Button(
            sidebar,
            text="Add Task",
            command=self.open_add_task_dialog,
            bg=UMD_GOLD,
            fg="black",
        )
        add_task_btn.pack(pady=(20, 5), fill="x", padx=10)

        add_course_btn = tk.Button(
            sidebar,
            text="Add Course",
            command=self.open_add_course_dialog,
            bg="#DDDDDD",
            fg="black",
        )
        add_course_btn.pack(pady=5, fill="x", padx=10)

    # Month tab
    def build_month_view(self):
        for w in self.month_frame.winfo_children():
            w.destroy()

        header = tk.Frame(self.month_frame, bg=UMD_RED)
        header.pack(fill="x", pady=5)

        prev_btn = tk.Button(header, text="◀", command=self.prev_month)
        prev_btn.pack(side="left", padx=5)

        self.month_label = tk.Label(
            header,
            text=f"{calendar.month_name[self.current_month]} {self.current_year}",
            font=("Serif Sans", 14, "bold"),
            bg=UMD_RED,
        )
        self.month_label.pack(side="left", padx=10)

        next_btn = tk.Button(header, text="▶", command=self.next_month)
        next_btn.pack(side="left")

        legend = tk.Frame(self.month_frame, bg=UMD_RED)
        legend.pack(fill="x", pady=5)

        def legend_item(color, text):
            box = tk.Label(legend, bg=color, width=2, height=1)
            box.pack(side="left", padx=(5, 2))
            lbl = tk.Label(legend, text=text, bg=UMD_RED)
            lbl.pack(side="left", padx=(0, 10))

        legend_item(COLOR_NO_ITEMS, "No items")
        legend_item(COLOR_UMD_ONLY, "UMD event")
        legend_item(COLOR_TASK_ONLY, "Your tasks")
        legend_item(COLOR_BOTH, "Both")

        self.calendar_frame = tk.Frame(self.month_frame, bg=UMD_RED)
        self.calendar_frame.pack(fill="both", expand=True)

        self.draw_month_calendar()

    def draw_month_calendar(self):
        for w in self.calendar_frame.winfo_children():
            w.destroy()

        # weekday header
        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        for col, name in enumerate(days):
            lbl = tk.Label(
                self.calendar_frame,
                text=name,
                bg=UMD_RED,
                font=("Serif Sans", 16, "bold", "italic"),
            )
            lbl.grid(row=0, column=col, padx=3, pady=3)

        cal = calendar.monthcalendar(self.current_year, self.current_month)

        for row_idx, week in enumerate(cal, start=1):
            for col_idx, day in enumerate(week):
                if day == 0:
                    lbl = tk.Label(
                        self.calendar_frame,
                        text="",
                        bg="white",
                        width=4,
                        height=2,
                    )
                    lbl.grid(row=row_idx, column=col_idx, padx=2, pady=2)
                    continue

                d = date(self.current_year, self.current_month, day)
                key = d.isoformat()

                has_tasks = len(self.data.tasks_for_date(d)) > 0
                has_umd = key in UMD_EVENTS

                if has_umd and has_tasks:
                    bg = COLOR_BOTH
                elif has_umd:
                    bg = COLOR_UMD_ONLY
                elif has_tasks:
                    bg = COLOR_TASK_ONLY
                else:
                    bg = COLOR_NO_ITEMS

                day_label = tk.Label(
                    self.calendar_frame,
                    text=str(day),
                    width=8,
                    height=4,
                    bg=bg,
                    fg="black",
                    relief="raised",
                    bd=1,
                )
                day_label.grid(row=row_idx, column=col_idx, padx=2, pady=2)
                day_label.bind("<Button-1>", lambda event, dd=d: self.on_day_click(dd))

    # Agenda tab
    def build_agenda_view(self):
        for w in self.agenda_frame.winfo_children():
            w.destroy()

        top = tk.Frame(self.agenda_frame, bg="white")
        top.pack(fill="x", pady=5)

        lbl = tk.Label(
            top,
            text="Upcoming tasks (next 30 days)",
            font=("Serif Sans", 12, "bold"),
            bg="white",
        )
        lbl.pack(side="left", padx=10)

        self.agenda_tree = ttk.Treeview(
            self.agenda_frame,
            columns=("date", "course", "title", "priority", "done"),
            show="headings",
            height=12,
        )
        self.agenda_tree.pack(fill="both", expand=True, padx=10, pady=5)

        self.agenda_tree.heading("date", text="Due Date")
        self.agenda_tree.heading("course", text="Course")
        self.agenda_tree.heading("title", text="Title")
        self.agenda_tree.heading("priority", text="Pri")
        self.agenda_tree.heading("done", text="Done")

        self.agenda_tree.column("date", width=90)
        self.agenda_tree.column("course", width=80)
        self.agenda_tree.column("title", width=250)
        self.agenda_tree.column("priority", width=40, anchor="center")
        self.agenda_tree.column("done", width=40, anchor="center")

        self.agenda_tree.bind("<Double-1>", self.on_agenda_double_click)

    # Courses tab
    def build_courses_view(self):
        for w in self.courses_frame.winfo_children():
            w.destroy()

        top = tk.Frame(self.courses_frame, bg="white")
        top.pack(fill="x", pady=5)

        lbl = tk.Label(
            top,
            text="Courses",
            font=("Serif Sans", 12, "bold"),
            bg="white",
        )
        lbl.pack(side="left", padx=10)

        self.courses_listbox = tk.Listbox(self.courses_frame)
        self.courses_listbox.pack(fill="both", expand=True, padx=10, pady=5)

        btn_frame = tk.Frame(self.courses_frame, bg="white")
        btn_frame.pack(fill="x", pady=5)

        add_btn = tk.Button(
            btn_frame,
            text="Add Course",
            command=self.open_add_course_dialog,
        )
        add_btn.pack(side="left", padx=5)

        del_btn = tk.Button(
            btn_frame,
            text="Remove Selected",
            command=self.remove_selected_course,
        )
        del_btn.pack(side="left", padx=5)

    # refresh helpers
    def refresh_all(self):
        self.refresh_sidebar()
        self.refresh_month()
        self.refresh_agenda()
        self.refresh_courses()

    def refresh_sidebar(self):
        today = date.today()
        self.today_label.config(text=today.strftime("%A, %B %d, %Y"))

        today_tasks = self.data.tasks_today()
        if not today_tasks:
            txt = "No tasks due today."
        else:
            lines = [
                f"• {t.title} ({t.course_code or 'No course'})"
                for t in today_tasks
            ]
            txt = "\n".join(lines)
        self.today_tasks_label.config(text=txt)

        week_tasks = self.data.tasks_next_days(7)
        if not week_tasks:
            txt = "No tasks in next 7 days."
        else:
            counts = self.data.counts_by_course(week_tasks)
            lines = [f"{code}: {count}" for code, count in counts.items()]
            txt = "\n".join(lines)
        self.week_tasks_label.config(text=txt)

    def refresh_month(self):
        if hasattr(self, "month_label"):
            self.month_label.config(
                text=f"{calendar.month_name[self.current_month]} {self.current_year}"
            )
        if hasattr(self, "calendar_frame"):
            self.draw_month_calendar()

    def refresh_agenda(self):
        for row in self.agenda_tree.get_children():
            self.agenda_tree.delete(row)

        today = date.today()
        upcoming = self.data.tasks_for_range(today, today + timedelta(days=30))

        for t in upcoming:
            if t.course_code and t.course_code in self.data.courses:
                course_label = t.course_code
            else:
                course_label = t.course_code or ""
            self.agenda_tree.insert(
                "",
                "end",
                values=(
                    t.due_date.isoformat(),
                    course_label,
                    t.title,
                    t.priority,
                    "✔" if t.done else "",
                ),
            )

    def refresh_courses(self):
        self.courses_listbox.delete(0, tk.END)
        for code, course in sorted(self.data.courses.items()):
            self.courses_listbox.insert(tk.END, f"{code} - {course.name}")

    # month navigation
    def prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.refresh_month()

    def next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.refresh_month()

    # day click
    def on_day_click(self, d):
        key = d.isoformat()
        tasks = self.data.tasks_for_date(d)
        events = UMD_EVENTS.get(key, [])

        lines = [d.strftime("%A, %B %d, %Y"), ""]
        lines.append("UMD events:")
        if events:
            for e in events:
                lines.append(f"  • {e}")
        else:
            lines.append("  (none)")
        lines.append("")
        lines.append("Your tasks:")
        if tasks:
            for t in tasks:
                status = "✔" if t.done else " "
                lines.append(
                    f"  [{status}] {t.title} ({t.course_code or 'No course'})"
                )
        else:
            lines.append("  (none)")

        messagebox.showinfo("Day details", "\n".join(lines))

        if messagebox.askyesno("Add task", "Add a new task for this day?"):
            self.open_add_task_dialog(default_date=d)

    # dialogs
    def open_add_task_dialog(self, default_date=None):
        win = tk.Toplevel(self.root)
        win.title("Add Task")

        tk.Label(win, text="Title:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        title_entry = tk.Entry(win, width=30)
        title_entry.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(win, text="Due date (YYYY-MM-DD):").grid(
            row=1, column=0, sticky="e", padx=5, pady=5
        )
        date_entry = tk.Entry(win, width=15)
        date_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        if default_date:
            date_entry.insert(0, default_date.isoformat())

        tk.Label(win, text="Course:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        course_codes = list(self.data.courses.keys())
        course_var = tk.StringVar(value=course_codes[0] if course_codes else "")
        course_combo = ttk.Combobox(
            win,
            textvariable=course_var,
            values=course_codes,
            state="readonly",
        )
        course_combo.grid(row=2, column=1, sticky="w", padx=5, pady=5)

        tk.Label(win, text="Priority (1–3):").grid(
            row=3, column=0, sticky="e", padx=5, pady=5
        )
        priority_var = tk.IntVar(value=1)
        priority_combo = ttk.Combobox(
            win,
            textvariable=priority_var,
            values=['1 (Highest)', '2 (Medium)', '3 (Lowest)'],
            state="readonly",
        )
        priority_combo.grid(row=3, column=1, sticky="w", padx=5, pady=5)

        tk.Label(win, text="Notes:").grid(row=4, column=0, sticky="ne", padx=5, pady=5)
        notes_text = tk.Text(win, width=30, height=4)
        notes_text.grid(row=4, column=1, padx=5, pady=5)

        def on_save():
            title = title_entry.get().strip()
            date_str = date_entry.get().strip()
            notes = notes_text.get("1.0", "end").strip()
            course_code = course_var.get() or None
            priority = priority_var.get()

            if not title or not date_str:
                messagebox.showerror("Error", "Title and date are required.")
                return
            try:
                d = date.fromisoformat(date_str)
            except ValueError:
                messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD.")
                return

            task = Task(
                title=title,
                due_date=d,
                course_code=course_code,
                priority=priority,
                notes=notes,
            )
            self.data.add_task(task)
            self.refresh_all()
            win.destroy()

        save_btn = tk.Button(win, text="Save", command=on_save, bg=UMD_GOLD)
        save_btn.grid(row=5, column=0, columnspan=2, pady=10)

    def open_add_course_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Add Course")

        tk.Label(win, text="Course code (e.g. ENES232):").grid(
            row=0, column=0, sticky="e", padx=5, pady=5
        )
        code_entry = tk.Entry(win, width=15)
        code_entry.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(win, text="Course name:").grid(
            row=1, column=0, sticky="e", padx=5, pady=5
        )
        name_entry = tk.Entry(win, width=30)
        name_entry.grid(row=1, column=1, padx=5, pady=5)

        def on_save():
            code = code_entry.get().strip().upper()
            name = name_entry.get().strip()
            if not code or not name:
                messagebox.showerror("Error", "Code and name are required.")
                return
            course = Course(code=code, name=name)
            self.data.add_course(course)
            self.refresh_all()
            win.destroy()

        save_btn = tk.Button(win, text="Save", command=on_save, bg="#DDDDDD")
        save_btn.grid(row=2, column=0, columnspan=2, pady=10)

    # course removal
    def remove_selected_course(self):
        sel = self.courses_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        text = self.courses_listbox.get(idx)
        code = text.split(" - ")[0]
        if messagebox.askyesno("Confirm",f"Remove course '{code}' and all its tasks?"):
            self.data.remove_course(code)
            self.refresh_all()

    def on_agenda_double_click(self, event):
        item_id = self.agenda_tree.focus()
        if not item_id:
            return
        values = self.agenda_tree.item(item_id, "values")
        due_str, course_code, title, pri, done_flag = values

        for t in self.data.tasks:
            if (
                t.title == title
                and t.due_date.isoformat() == due_str
                and (t.course_code or "") == (course_code or "")
            ):
                self.data.toggle_task_done(t)
                self.refresh_all()


def main():
    root = tk.Tk()
    app = UMDPlannerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()



