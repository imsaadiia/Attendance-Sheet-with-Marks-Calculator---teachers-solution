import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from datetime import datetime
import json
import os

# ---------- SHEET CLASS ----------
class Sheet:
    def __init__(self, notebook, name, app_reference, data=None):
        self.app = app_reference       # reference to main App
        self.name = name
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text=name)

        self.classes = 5
        self.att_marks = 10
        self.undo_stack = []

        # If data is passed (load from memory), populate it
        self.data = data if data else []
        self.class_names = [f"C{i+1}" for i in range(self.classes)]

        self.setup_ui()
        if self.data:
            self.load_data()

    # ---------- UI ----------
    def setup_ui(self):
        top = ttk.Frame(self.frame)
        top.pack(fill="x")

        ttk.Button(top, text="Add Student", command=self.add_student).pack(side="left")
        ttk.Button(top, text="Add Class", command=self.add_class).pack(side="left")
        ttk.Button(top, text="Rename Class", command=self.rename_class).pack(side="left")
        ttk.Button(top, text="Take Attendance", command=self.take_attendance).pack(side="left")
        ttk.Button(top, text="Undo", command=self.undo).pack(side="left")
        ttk.Button(top, text="Set Marks", command=self.set_marks).pack(side="left")
        ttk.Button(top, text="Calculate", command=self.calculate).pack(side="left")

        self.build_table()

    # ---------- TABLE ----------
    def build_table(self):
        columns = ["Name"] + self.class_names + ["%", "Marks"]
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        self.tree.pack(fill="both", expand=True)

        for i, col in enumerate(columns):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=90)

        self.tree.bind("<Button-1>", self.toggle_attendance)

    def refresh_table(self):
        old_data = [self.tree.item(i)["values"] for i in self.tree.get_children()]
        self.tree.destroy()
        self.build_table()

        for row in old_data:
            new_row = row[:1] + row[1:1+len(self.class_names)] + ["", ""]
            self.tree.insert("", "end", values=new_row)
        self.save_data()

    def load_data(self):
        for row in self.data:
            new_row = row[:1] + row[1:1+len(self.class_names)] + ["", ""]
            self.tree.insert("", "end", values=new_row)

    # ---------- STUDENT ----------
    def add_student(self):
        name = simpledialog.askstring("Student", "Enter student name:")
        if name:
            row = [name] + [""] * len(self.class_names) + ["", ""]
            self.tree.insert("", "end", values=row)
            self.save_data()

    # ---------- CLASS ----------
    def add_class(self):
        self.classes += 1
        self.class_names.append(f"C{self.classes}")
        self.refresh_table()

    def rename_class(self):
        col_num = simpledialog.askinteger("Rename", "Which class number?")
        if not col_num or col_num > self.classes:
            return
        new_name = simpledialog.askstring("New Name", "Enter new class name:")
        if new_name:
            self.class_names[col_num-1] = new_name
            self.refresh_table()

    # ---------- CLICK TOGGLE ----------
    def toggle_attendance(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        row = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        col_index = int(col[1:]) - 1
        if col_index == 0 or col_index > len(self.class_names):
            return
        vals = list(self.tree.item(row)["values"])
        old = vals[col_index]
        self.undo_stack.append((row, col_index, old))
        vals[col_index] = "" if old == "A" else "A" if old == "P" else "P"
        self.tree.item(row, values=vals)
        self.save_data()

    # ---------- UNDO ----------
    def undo(self):
        if not self.undo_stack:
            return
        row, col, value = self.undo_stack.pop()
        vals = list(self.tree.item(row)["values"])
        vals[col] = value
        self.tree.item(row, values=vals)
        self.save_data()

    # ---------- ATTENDANCE ----------
    def take_attendance(self):
        if not self.tree.get_children():
            messagebox.showwarning("Warning", "No students!")
            return
        col = simpledialog.askinteger("Attendance", f"Take attendance for class (1-{len(self.class_names)}):")
        if not col or col > len(self.class_names):
            return
        for row in self.tree.get_children():
            name = self.tree.item(row)["values"][0]
            ans = messagebox.askquestion("Attendance", f"{name}\nPresent?", icon='question')
            mark = "P" if ans == "yes" else "A"
            vals = list(self.tree.item(row)["values"])
            self.undo_stack.append((row, col, vals[col]))
            vals[col] = mark
            self.tree.item(row, values=vals)
        self.save_data()

    # ---------- MARKS ----------
    def set_marks(self):
        m = simpledialog.askinteger("Marks", "Total attendance marks:")
        if m:
            self.att_marks = m

    def calculate(self):
        for row in self.tree.get_children():
            vals = list(self.tree.item(row)["values"])
            present = sum(1 for v in vals[1:1+len(self.class_names)] if v == "P")
            percent = (present / len(self.class_names)) * 100 if self.class_names else 0
            marks = (percent / 100) * self.att_marks
            if len(vals) < len(self.class_names)+3:
                vals += [""] * (len(self.class_names)+3 - len(vals))
            vals[-2] = f"{percent:.1f}%"
            vals[-1] = f"{marks:.2f}"
            self.tree.item(row, values=vals)
        self.save_data()
        messagebox.showinfo("Calculated", "Marks updated!")

    # ---------- SAVE DATA ----------
    def save_data(self):
        # save all current rows
        self.data = [self.tree.item(i)["values"] for i in self.tree.get_children()]
        # update App reference
        self.app.sheets[self.name]["data"] = self.data
        self.app.save_sheets()


# ---------- MAIN APP ----------
class App:
    sheets = {}  # name: {"timestamp":..., "data":...}

    @staticmethod
    def save_sheets():
        with open("sheets.json", "w") as f:
            json.dump(App.sheets, f)

    @staticmethod
    def load_sheets():
        if os.path.exists("sheets.json"):
            with open("sheets.json") as f:
                App.sheets = json.load(f)

    def __init__(self, root):
        self.root = root
        self.root.title("Attendance Sheet Manager")
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)

        # ---------- DASHBOARD ----------
        self.dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_frame, text="Dashboard")

        self.sheet_listbox = tk.Listbox(self.dashboard_frame)
        self.sheet_listbox.pack(fill="both", expand=True)
        self.sheet_listbox.bind("<Double-1>", self.open_sheet)

        # ---------- BUTTONS ----------
        btn_frame = ttk.Frame(root)
        btn_frame.pack(fill="x")
        self.new_sheet_btn = ttk.Button(btn_frame, text="New Sheet", command=self.new_sheet)
        self.new_sheet_btn.pack(side="left", fill="x", expand=True)
        self.delete_sheet_btn = ttk.Button(btn_frame, text="Delete Sheet", command=self.delete_sheet)
        self.delete_sheet_btn.pack(side="left", fill="x", expand=True)

        # Load sheets
        App.load_sheets()
        self.update_dashboard()

    def update_dashboard(self):
        self.sheet_listbox.delete(0, "end")
        for name, info in App.sheets.items():
            ts = info["timestamp"]
            self.sheet_listbox.insert("end", f"{name} (Created: {ts})")

    def new_sheet(self):
        name = simpledialog.askstring("Sheet Name", "Enter sheet name:")
        if name:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            App.sheets[name] = {"timestamp": timestamp, "data": []}
            Sheet(self.notebook, name, self)
            self.update_dashboard()
            self.save_sheets()

    def open_sheet(self, event):
        sel = self.sheet_listbox.curselection()
        if sel:
            idx = sel[0]
            name = list(App.sheets.keys())[idx]
            data = App.sheets[name]["data"]
            Sheet(self.notebook, name, self, data)

    def delete_sheet(self):
        sel = self.sheet_listbox.curselection()
        if not sel:
            messagebox.showwarning("Warning", "Select a sheet to delete!")
            return
        idx = sel[0]
        name = list(App.sheets.keys())[idx]
        confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{name}'?")
        if confirm:
            for tab in self.notebook.tabs():
                tab_text = self.notebook.tab(tab, "text")
                if tab_text == name:
                    self.notebook.forget(tab)
                    break
            del App.sheets[name]
            self.update_dashboard()
            self.save_sheets()

# ---------- RUN ----------
root = tk.Tk()
root.geometry("1000x550")
App(root)
root.mainloop()
