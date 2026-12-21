import ast
import json
import operator
import random
import os
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, filedialog, scrolledtext
from time import strftime
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from html.parser import HTMLParser
from html import unescape

# ---------- Windows 7 theme ----------
DESKTOP   = "#1E3A5F"      # deep blue desktop
GRAY      = "#F0F0F0"      # light window background (Win7 style)
TITLE_BLUE = "#1F5C99"     # modern blue title bar
TASKBAR   = "#1A1A1A"      # dark taskbar
TEXT      = "#000000"
FONT      = ("Segoe UI", 9)

PASSWORD = "win7"

# Simulated hard drive (real folder next to the script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()


@dataclass(frozen=True)
class DesktopConfig:
    title: str = "Windows 7"
    password: str = PASSWORD
    base_dir: str = SCRIPT_DIR
    drive_dir: str = ""
    wallpaper_path: str = ""
    state_path: str = os.path.join(os.path.expanduser("~"), ".tk_desktop_session.json")
    desktop_color: str = DESKTOP
    window_bg: str = GRAY
    title_color: str = TITLE_BLUE
    taskbar_color: str = TASKBAR
    text_color: str = TEXT
    font: tuple = FONT
    fullscreen: bool = True
    additional_apps: tuple = ()


class DesktopSession:
    def __init__(self, path):
        self.path = path
        self.enabled = bool(path)

    def load(self):
        if not self.enabled:
            return {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def save(self, data):
        if not self.enabled or not self.path:
            return
        path = os.path.abspath(self.path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temporary = path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(temporary, path)

    def clear(self):
        if self.path and os.path.isfile(self.path):
            os.remove(self.path)
        self.enabled = False


# ---------- HTML text extractor for the browser ----------
class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.result = []
        self.ignore = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.ignore = True
        if tag in ("br", "p", "div", "h1", "h2", "h3", "li", "tr"):
            self.result.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.ignore = False
        if tag in ("p", "div", "h1", "h2", "h3", "li"):
            self.result.append("\n")

    def handle_data(self, data):
        if not self.ignore:
            text = data.strip()
            if text:
                self.result.append(text + " ")

    def get_text(self):
        return unescape("".join(self.result)).strip()


def _make_window(parent, title, size="500x350", config=None):
    config = config or DesktopConfig()
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry(size)
    win.configure(bg=config.window_bg)

    outer = tk.Frame(win, bg=config.window_bg, bd=1, relief="solid")
    outer.pack(fill="both", expand=True)

    title_bar = tk.Frame(outer, bg=config.title_color, height=28)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)

    tk.Label(
        title_bar, text=title, bg=config.title_color, fg="white",
        font=("Segoe UI", 9, "bold")
    ).pack(side="left", padx=8)

    tk.Button(
        title_bar, text="×", command=win.destroy,
        bg="#E81123", fg="white", font=("Segoe UI", 10, "bold"),
        width=3, relief="flat", bd=0, activebackground="#F1707A"
    ).pack(side="right")

    return win, outer


def _classic_button(parent, text, command, config=None, **kwargs):
    config = config or DesktopConfig()
    return tk.Button(
        parent, text=text, command=command,
        bg="#E1E1E1", fg=config.text_color, font=config.font, relief="raised", bd=1,
        activebackground="#D0D0D0",
        **kwargs
    )


def start_desktop(root, config=None, session=None, on_logout=None, on_shutdown=None):
    """Build a configurable desktop after successful login."""
    config = config or DesktopConfig()
    session = session or DesktopSession(config.state_path)
    DESKTOP = config.desktop_color
    GRAY = config.window_bg
    TITLE_BLUE = config.title_color
    TASKBAR = config.taskbar_color
    TEXT = config.text_color
    FONT = config.font
    SCRIPT_DIR = config.base_dir
    SIM_DRIVE = config.drive_dir or os.path.join(SCRIPT_DIR, "Win7_Drive")
    os.makedirs(SIM_DRIVE, exist_ok=True)

    def make_window(parent, title, size="500x350"):
        return _make_window(parent, title, size, config)

    def classic_button(parent, text, command, **kwargs):
        return _classic_button(parent, text, command, config, **kwargs)

    root.title(config.title)
    root.configure(bg=DESKTOP)
    if config.fullscreen:
        try:
            root.attributes("-fullscreen", True)
        except tk.TclError:
            pass
    else:
        root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}")

    def toggle_fullscreen(event=None):
        try:
            root.attributes("-fullscreen", not root.attributes("-fullscreen"))
        except tk.TclError:
            pass

    root.bind("<Escape>", toggle_fullscreen)

    wallpaper = None
    wallpaper_path = config.wallpaper_path or os.path.join(SCRIPT_DIR, "win7_wallpaper.jpg")

    if os.path.isfile(wallpaper_path):
        try:
            from PIL import Image, ImageTk
            with Image.open(wallpaper_path) as source:
                image = source.convert("RGB")
            image = image.resize(
                (root.winfo_screenwidth(), root.winfo_screenheight()),
                Image.LANCZOS
            )
            wallpaper = ImageTk.PhotoImage(image)
        except Exception:
            wallpaper = None

    root._wallpaper = wallpaper

    if wallpaper is not None:
        desktop = tk.Label(
            root, image=wallpaper, borderwidth=0, highlightthickness=0
        )
    else:
        desktop = tk.Frame(root, bg=DESKTOP)
    desktop.pack(fill="both", expand=True)

    start_menu = None
    icon_buttons = []

    # ------------------------------------------------------------------
    # Built-in applications
    # ------------------------------------------------------------------
    def open_notepad(filepath=None):
        win, outer = make_window(root, "Notepad", "650x450")

        menubar = tk.Menu(win)
        win.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)

        text = tk.Text(
            outer, wrap="word", font=("Consolas", 11),
            relief="sunken", bd=1, undo=True, bg="white"
        )
        text.pack(fill="both", expand=True, padx=4, pady=4)

        current_file = [filepath]
        if filepath and os.path.isfile(filepath):
            try:
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    text.insert("1.0", f.read())
                win.title(f"Notepad - {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not open file:\n{e}")

        def do_new():
            if messagebox.askyesno("Notepad", "Clear the current document?"):
                text.delete("1.0", "end")
                current_file[0] = None
                win.title("Notepad")

        def do_open():
            path = filedialog.askopenfilename(
                initialdir=SIM_DRIVE,
                title="Open",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Notepad - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("Notepad", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(
                initialdir=SIM_DRIVE,
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if path:
                current_file[0] = path
                do_save()
                win.title(f"Notepad - {os.path.basename(path)}")

        file_menu.add_command(label="New", command=do_new)
        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=win.destroy)

    def safe_calculate(expression):
        operations = {
            ast.Add: operator.add, ast.Sub: operator.sub,
            ast.Mult: operator.mul, ast.Div: operator.truediv,
            ast.USub: operator.neg, ast.UAdd: operator.pos,
        }

        def evaluate(node):
            if isinstance(node, ast.Expression):
                return evaluate(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            if isinstance(node, ast.BinOp) and type(node.op) in operations:
                return operations[type(node.op)](evaluate(node.left), evaluate(node.right))
            if isinstance(node, ast.UnaryOp) and type(node.op) in operations:
                return operations[type(node.op)](evaluate(node.operand))
            raise ValueError("Invalid expression")

        return evaluate(ast.parse(expression, mode="eval"))

    def open_calculator():
        win, outer = make_window(root, "Calculator", "280x340")
        display = tk.Entry(outer, justify="right", font=("Segoe UI", 18), bd=2, relief="sunken")
        display.pack(fill="x", padx=8, pady=8)

        def press(value):
            if value == "C":
                display.delete(0, "end")
            elif value == "=":
                try:
                    answer = safe_calculate(display.get())
                    display.delete(0, "end")
                    display.insert(0, str(answer))
                except Exception:
                    display.delete(0, "end")
                    display.insert(0, "Error")
            else:
                display.insert("end", value)

        for row in [
            ("7", "8", "9", "/"),
            ("4", "5", "6", "*"),
            ("1", "2", "3", "-"),
            ("0", ".", "=", "+"),
            ("C",),
        ]:
            row_frame = tk.Frame(outer, bg=GRAY)
            row_frame.pack(fill="both", expand=True, padx=5)
            for value in row:
                classic_button(row_frame, value, lambda v=value: press(v)).pack(
                    side="left", fill="both", expand=True, padx=2, pady=2
                )

    def open_paint():
        win, outer = make_window(root, "Paint", "600x430")
        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=5, pady=5)

        color = tk.StringVar(value="#000000")
        for label, value in [
            ("Black", "#000000"), ("Red", "#e11d1d"),
            ("Blue", "#1455cc"), ("Green", "#178a38"),
        ]:
            tk.Radiobutton(
                toolbar, text=label, variable=color, value=value,
                bg=GRAY, font=FONT
            ).pack(side="left")

        canvas = tk.Canvas(outer, bg="white", cursor="cross", relief="sunken", bd=1)
        canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        def paint(event):
            r = 3
            canvas.create_oval(
                event.x - r, event.y - r, event.x + r, event.y + r,
                fill=color.get(), outline=color.get()
            )

        canvas.bind("<B1-Motion>", paint)

    def open_my_computer():
        win, outer = make_window(root, "Computer", "480x340")
        tk.Label(
            outer, text="Computer", bg=GRAY, fg=TEXT,
            font=("Segoe UI", 12, "bold")
        ).pack(pady=(12, 4))

        listbox = tk.Listbox(outer, font=("Consolas", 10), bg="white", relief="sunken", bd=1)
        listbox.pack(fill="both", expand=True, padx=12, pady=8)

        listbox.insert("end", "💽  Local Disk (C:)")
        listbox.insert("end", "")
        try:
            for name in sorted(os.listdir(SIM_DRIVE)):
                full = os.path.join(SIM_DRIVE, name)
                if os.path.isdir(full):
                    listbox.insert("end", f"📁  {name}")
                else:
                    listbox.insert("end", f"📄  {name}")
        except Exception:
            listbox.insert("end", "(empty)")

        def on_double(event):
            sel = listbox.curselection()
            if not sel:
                return
            item = listbox.get(sel[0])
            if item.startswith("📄"):
                name = item[3:].strip()
                path = os.path.join(SIM_DRIVE, name)
                if name.lower().endswith(".txt"):
                    open_notepad(path)

        listbox.bind("<Double-Button-1>", on_double)

    def open_terminal():
        win, outer = make_window(root, "Command Prompt", "620x400")

        output = tk.Text(
            outer, bg="black", fg="#c0c0c0", insertbackground="white",
            font=("Consolas", 10), relief="sunken", bd=1, wrap="word", state="disabled"
        )
        output.pack(fill="both", expand=True, padx=6, pady=(6, 2))

        command_entry = tk.Entry(
            outer, bg="black", fg="#c0c0c0", insertbackground="white",
            font=("Consolas", 10), relief="sunken", bd=1
        )
        command_entry.pack(fill="x", padx=6, pady=(2, 6))

        def print_line(text):
            output.config(state="normal")
            output.insert("end", text + "\n")
            output.see("end")
            output.config(state="disabled")

        def run_command(event=None):
            command = command_entry.get().strip()
            command_entry.delete(0, "end")
            if not command:
                return

            print_line(f"C:\\Users\\User> {command}")
            parts = command.split(maxsplit=1)
            name = parts[0].lower()
            argument = parts[1] if len(parts) > 1 else ""

            if name in ("help", "?"):
                print_line("Commands: help, ver, dir, date, time, echo, cls, type, exit")
            elif name == "ver":
                print_line("Microsoft Windows [Version 6.1.7601]")
            elif name == "dir":
                print_line(" Directory of C:\\")
                print_line("Windows       <DIR>")
                print_line("Program Files <DIR>")
                print_line("Users         <DIR>")
                try:
                    for f in os.listdir(SIM_DRIVE):
                        print_line(f"  {f}")
                except Exception:
                    pass
            elif name == "date":
                print_line(strftime("%m/%d/%Y"))
            elif name == "time":
                print_line(strftime("%I:%M:%S %p"))
            elif name == "echo":
                print_line(argument)
            elif name == "cls":
                output.config(state="normal")
                output.delete("1.0", "end")
                output.config(state="disabled")
            elif name == "type":
                path = os.path.join(SIM_DRIVE, argument)
                if os.path.isfile(path):
                    try:
                        with open(path, "r", encoding="utf-8", errors="replace") as f:
                            print_line(f.read())
                    except Exception as e:
                        print_line(str(e))
                else:
                    print_line("File not found.")
            elif name == "exit":
                win.destroy()
            else:
                print_line(f"'{name}' is not recognized as an internal or external command.")

        print_line("Microsoft Windows [Version 6.1.7601]")
        print_line("Copyright (c) 2009 Microsoft Corporation.  All rights reserved.")
        print_line("")
        print_line(f"Simulated drive: {SIM_DRIVE}")
        command_entry.bind("<Return>", run_command)
        command_entry.focus_set()

    def open_tic_tac_toe():
        win, outer = make_window(root, "Tic-Tac-Toe", "320x370")
        board = [""] * 9
        turn = ["X"]

        status = tk.Label(outer, text="X's turn", bg=GRAY, font=FONT)
        status.pack(pady=8)
        grid = tk.Frame(outer, bg=GRAY)
        grid.pack()
        buttons = []

        def winner():
            lines = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
            for a, b, c in lines:
                if board[a] and board[a] == board[b] == board[c]:
                    return board[a]
            return None

        def play(index):
            if board[index] or winner() or all(board):
                return
            mark = turn[0]
            board[index] = mark
            buttons[index].config(text=mark)
            result = winner()
            if result:
                status.config(text=f"{result} wins!")
            elif all(board):
                status.config(text="It's a tie!")
            else:
                turn[0] = "O" if mark == "X" else "X"
                status.config(text=f"{turn[0]}'s turn")

        def reset():
            board[:] = [""] * 9
            turn[0] = "X"
            status.config(text="X's turn")
            for b in buttons:
                b.config(text="")

        for index in range(9):
            btn = tk.Button(
                grid, text="", width=5, height=2, font=("Segoe UI", 16),
                bg="#E1E1E1", relief="raised", bd=1,
                command=lambda i=index: play(i)
            )
            btn.grid(row=index // 3, column=index % 3, padx=2, pady=2)
            buttons.append(btn)

        classic_button(outer, "New Game", reset).pack(pady=8)

    def open_guessing_game():
        win, outer = make_window(root, "Number Guessing Game", "340x260")
        secret = [random.randint(1, 20)]
        attempts = [0]

        tk.Label(outer, text="Guess a number from 1 to 20", bg=GRAY, font=FONT).pack(pady=(20, 8))
        entry = tk.Entry(outer, justify="center", font=("Segoe UI", 14))
        entry.pack()
        result = tk.Label(outer, text="", bg=GRAY, font=FONT)
        result.pack(pady=10)

        def guess():
            try:
                number = int(entry.get())
            except ValueError:
                result.config(text="Enter a whole number.")
                return
            if not 1 <= number <= 20:
                result.config(text="Choose a number from 1 to 20.")
                return
            attempts[0] += 1
            if number == secret[0]:
                result.config(text=f"You got it in {attempts[0]} guesses!")
            elif number < secret[0]:
                result.config(text="Too low—try again.")
            else:
                result.config(text="Too high—try again.")

        def new_game():
            secret[0] = random.randint(1, 20)
            attempts[0] = 0
            entry.delete(0, "end")
            result.config(text="New number picked!")

        entry.bind("<Return>", lambda e: guess())
        classic_button(outer, "Guess", guess).pack(pady=3)
        classic_button(outer, "New Game", new_game).pack(pady=3)

    def open_minesweeper():
        win, outer = make_window(root, "Minesweeper", "340x420")
        rows, cols, mine_count = 9, 9, 10
        mines, revealed, flags = set(), set(), set()
        buttons = {}
        game_over = [False]
        first_click = [True]

        status = tk.Label(outer, text="Find all 10 mines", bg=GRAY, font=("Segoe UI", 9, "bold"))
        status.pack(pady=6)

        board = tk.Frame(outer, bg="#C0C0C0", bd=2, relief="sunken")
        board.pack(padx=5, pady=4)

        def neighbors(row, col):
            return [
                (r, c)
                for r in range(max(0, row - 1), min(rows, row + 2))
                for c in range(max(0, col - 1), min(cols, col + 2))
                if (r, c) != (row, col)
            ]

        def nearby_mines(row, col):
            return sum(cell in mines for cell in neighbors(row, col))

        def show_mines():
            for cell in mines:
                buttons[cell].config(text="*", bg="#ff8080")

        def reveal(row, col):
            if game_over[0] or (row, col) in revealed or (row, col) in flags:
                return
            if first_click[0]:
                available = [(r, c) for r in range(rows) for c in range(cols) if (r, c) != (row, col)]
                mines.update(random.sample(available, mine_count))
                first_click[0] = False
            if (row, col) in mines:
                game_over[0] = True
                buttons[(row, col)].config(text="*", bg="#ff8080")
                show_mines()
                status.config(text="Game over")
                return

            pending = [(row, col)]
            colors = {1: "#0000ff", 2: "#008000", 3: "#ff0000", 4: "#000080",
                      5: "#800000", 6: "#008080", 7: "#000000", 8: "#808080"}

            while pending:
                cell = pending.pop()
                if cell in revealed or cell in flags:
                    continue
                revealed.add(cell)
                r, c = cell
                count = nearby_mines(r, c)
                btn = buttons[cell]
                btn.config(text=str(count) if count else "", relief="sunken", state="disabled", bg="#E0E0E0")
                if count:
                    btn.config(fg=colors[count])
                else:
                    pending.extend(neighbors(r, c))

            if len(revealed) == rows * cols - mine_count:
                game_over[0] = True
                status.config(text="You win!")

        def toggle_flag(event, row, col):
            cell = (row, col)
            if game_over[0] or cell in revealed:
                return "break"
            if cell in flags:
                flags.remove(cell)
                buttons[cell].config(text="")
            else:
                flags.add(cell)
                buttons[cell].config(text="F", fg="#ff0000")
            status.config(text=f"Flags: {len(flags)} / {mine_count}")
            return "break"

        def new_game():
            mines.clear()
            revealed.clear()
            flags.clear()
            game_over[0] = False
            first_click[0] = True
            status.config(text="Find all 10 mines")
            for btn in buttons.values():
                btn.config(text="", state="normal", relief="raised", bg="#E1E1E1", fg=TEXT)

        for row in range(rows):
            for col in range(cols):
                btn = tk.Button(
                    board, text="", width=2, height=1,
                    font=("Segoe UI", 9, "bold"),
                    bg="#E1E1E1", relief="raised", bd=1,
                    command=lambda r=row, c=col: reveal(r, c)
                )
                btn.grid(row=row, column=col)
                btn.bind("<Button-3>", lambda e, r=row, c=col: toggle_flag(e, r, c))
                buttons[(row, col)] = btn

        classic_button(outer, "New Game", new_game).pack(pady=5)

    def open_about():
        messagebox.showinfo(
            f"About {config.title}",
            f"{config.title}\n\nA fully operable desktop simulator\nwith Chrome, Notepad (save/load),\nand downloadable apps."
        )

    # ------------------------------------------------------------------
    # Chrome + App Downloader
    # ------------------------------------------------------------------
    downloadable_apps = {
        "solitaire": {
            "name": "Solitaire",
            "symbol": "🃏",
            "desc": "Classic Solitaire",
            "func": None,
        },
        "clock": {
            "name": "Clock",
            "symbol": "🕐",
            "desc": "Digital clock",
            "func": None,
        },
        "snake": {
            "name": "Snake",
            "symbol": "🐍",
            "desc": "Classic Snake game",
            "func": None,
        },
    }
    installed_extra = set(session.load().get("installed_apps", []))

    def save_session():
        session.save({
            "authenticated": True,
            "installed_apps": sorted(installed_extra),
        })

    def open_solitaire():
        win, outer = make_window(root, "Solitaire", "400x300")
        tk.Label(outer, text="🃏 Solitaire", bg=GRAY, font=("Segoe UI", 14, "bold")).pack(pady=20)
        tk.Label(outer, text="(Simple placeholder – deal and play coming soon!)", bg=GRAY, font=FONT).pack()
        classic_button(outer, "Deal New Game", lambda: messagebox.showinfo("Solitaire", "New game dealt!")).pack(pady=20)

    def open_clock_app():
        win, outer = make_window(root, "Clock", "280x180")
        lbl = tk.Label(outer, bg=GRAY, font=("Consolas", 28, "bold"), fg=TITLE_BLUE)
        lbl.pack(expand=True)

        def tick():
            lbl.config(text=strftime("%H:%M:%S"))
            win.after(1000, tick)
        tick()

    def open_snake():
        win, outer = make_window(root, "Snake", "420x460")
        canvas = tk.Canvas(outer, width=400, height=400, bg="black")
        canvas.pack(padx=5, pady=5)
        score_lbl = tk.Label(outer, text="Score: 0", bg=GRAY, font=FONT)
        score_lbl.pack()

        cell = 20
        direction = ["Right"]
        snake = [(5, 10), (4, 10), (3, 10)]
        food = [random.randint(0, 19), random.randint(0, 19)]
        score = [0]
        running = [True]

        def draw():
            canvas.delete("all")
            for x, y in snake:
                canvas.create_rectangle(x*cell, y*cell, (x+1)*cell, (y+1)*cell, fill="#00ff00")
            fx, fy = food
            canvas.create_oval(fx*cell, fy*cell, (fx+1)*cell, (fy+1)*cell, fill="#ff0000")

        def move():
            if not running[0]:
                return
            head = list(snake[0])
            if direction[0] == "Right":
                head[0] += 1
            elif direction[0] == "Left":
                head[0] -= 1
            elif direction[0] == "Up":
                head[1] -= 1
            elif direction[0] == "Down":
                head[1] += 1

            if (head[0] < 0 or head[0] >= 20 or head[1] < 0 or head[1] >= 20 or tuple(head) in snake):
                running[0] = False
                canvas.create_text(200, 200, text="GAME OVER", fill="white", font=("Segoe UI", 24, "bold"))
                return

            snake.insert(0, tuple(head))
            if tuple(head) == tuple(food):
                score[0] += 10
                score_lbl.config(text=f"Score: {score[0]}")
                food[0] = random.randint(0, 19)
                food[1] = random.randint(0, 19)
            else:
                snake.pop()

            draw()
            win.after(120, move)

        def on_key(event):
            key = event.keysym
            if key == "Up" and direction[0] != "Down":
                direction[0] = "Up"
            elif key == "Down" and direction[0] != "Up":
                direction[0] = "Down"
            elif key == "Left" and direction[0] != "Right":
                direction[0] = "Left"
            elif key == "Right" and direction[0] != "Left":
                direction[0] = "Right"

        win.bind("<Key>", on_key)
        win.focus_set()
        draw()
        move()

    downloadable_apps["solitaire"]["func"] = open_solitaire
    downloadable_apps["clock"]["func"] = open_clock_app
    downloadable_apps["snake"]["func"] = open_snake

    def open_vscode():
        win, outer = make_window(root, "Visual Studio Code", "700x450")
        outer.configure(bg="#1E1E1E")

        toolbar = tk.Frame(outer, bg="#252526")
        toolbar.pack(fill="x", padx=4, pady=4)
        current_file = [None]
        status = tk.StringVar(value="Untitled")

        editor = tk.Text(
            outer, bg="#1E1E1E", fg="#D4D4D4", insertbackground="white",
            font=("Consolas", 11), relief="flat", wrap="none", undo=True
        )
        editor.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        tk.Label(
            outer, textvariable=status, bg="#252526", fg="#CCCCCC",
            font=("Consolas", 9), anchor="w"
        ).pack(fill="x", padx=6, pady=(0, 4))

        def set_editor(content):
            editor.delete("1.0", "end")
            editor.insert("1.0", content)
            editor.edit_reset()

        def do_open():
            path = filedialog.askopenfilename(
                initialdir=SIM_DRIVE,
                title="Open file",
                filetypes=[("All files", "*.*")],
            )
            if not path:
                return
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception as e:
                messagebox.showerror("VS Code", str(e))
                return
            current_file[0] = path
            set_editor(content)
            win.title(f"Visual Studio Code - {os.path.basename(path)}")
            status.set(path)

        def do_save():
            if not current_file[0]:
                do_save_as()
                return
            try:
                with open(current_file[0], "w", encoding="utf-8") as f:
                    f.write(editor.get("1.0", "end-1c"))
            except Exception as e:
                messagebox.showerror("VS Code", str(e))
                return
            win.title(f"Visual Studio Code - {os.path.basename(current_file[0])}")
            status.set(f"Saved {current_file[0]}")

        def do_save_as():
            path = filedialog.asksaveasfilename(
                initialdir=SIM_DRIVE,
                title="Save file as",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("Python files", "*.py"), ("All files", "*.*")],
            )
            if path:
                current_file[0] = path
                do_save()

        def save_shortcut(event=None):
            do_save()
            return "break"

        classic_button(toolbar, "Open...", do_open).pack(side="left", padx=2)
        classic_button(toolbar, "Save", do_save).pack(side="left", padx=2)
        classic_button(toolbar, "Save As...", do_save_as).pack(side="left", padx=2)
        win.bind("<Control-s>", save_shortcut)
        win.bind("<Command-s>", save_shortcut)
        set_editor(f'''def greet(name):
    return f"Hello, {{name}}!"

print(greet("{config.title}"))
''')

    def open_youtube():
        win, outer = make_window(root, "YouTube", "700x450")
        outer.configure(bg="#0F0F0F")

        header = tk.Frame(outer, bg="#0F0F0F")
        header.pack(fill="x", padx=10, pady=8)

        tk.Label(
            header, text="▶ YouTube", bg="#0F0F0F", fg="white",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left")

        search = tk.Entry(header, font=FONT)
        search.pack(side="right", fill="x", expand=True, padx=8)

        player = tk.Frame(outer, bg="black", height=220)
        player.pack(fill="x", padx=10)
        player.pack_propagate(False)

        tk.Label(
            player, text="▶", bg="black", fg="white",
            font=("Segoe UI", 36)
        ).pack(expand=True)

        current = tk.StringVar(value="Select a video below")
        tk.Label(
            outer, textvariable=current, bg="#0F0F0F", fg="#AAAAAA",
            font=FONT
        ).pack(anchor="w", padx=12, pady=8)

        search.bind(
            "<Return>",
            lambda e: current.set(f"Search (simulated): {search.get()}")
        )

        videos = [
            "Windows 7 desktop tour",
            "Lo-fi hip hop radio",
            "Coding with Python"
        ]
        for title in videos:
            tk.Button(
                outer, text=title, anchor="w", bg="#212121", fg="white",
                font=FONT, relief="flat", activebackground="#383838",
                command=lambda t=title: current.set(f"Now playing (simulated): {t}")
            ).pack(fill="x", padx=10, pady=3)

    def open_bandlab():
        win, outer = make_window(root, "BandLab", "700x450")
        outer.configure(bg="#1C1C1E")

        toolbar = tk.Frame(outer, bg="#1C1C1E")
        toolbar.pack(fill="x", padx=8, pady=8)

        playing = [False]

        def toggle_play():
            playing[0] = not playing[0]
            play_btn.config(text="Stop" if playing[0] else "Play")

        def stop():
            playing[0] = False
            play_btn.config(text="Play")

        play_btn = classic_button(toolbar, "Play", toggle_play)
        play_btn.pack(side="left", padx=4)
        classic_button(toolbar, "Stop", stop).pack(side="left", padx=4)

        tracks = [
            ("Drums", "#E67E22"),
            ("Bass", "#3498DB"),
            ("Guitar", "#2ECC71"),
            ("Vocals", "#9B59B6")
        ]
        for name, color in tracks:
            row = tk.Frame(outer, bg="#1C1C1E")
            row.pack(fill="x", padx=8, pady=4)

            tk.Label(
                row, text=name, bg="#1C1C1E", fg="white",
                font=FONT, width=8
            ).pack(side="left")

            canvas = tk.Canvas(
                row, bg="#2C2C2E", height=42, highlightthickness=0
            )
            canvas.pack(side="left", fill="x", expand=True)
            canvas.create_rectangle(10, 8, 180, 34, fill=color, outline="")
            canvas.create_rectangle(200, 8, 360, 34, fill=color, outline="")

    def open_list_app(title, symbol, bg, items):
        win, outer = make_window(root, title, "480x360")
        outer.configure(bg=bg)

        tk.Label(
            outer, text=f"{symbol} {title}", bg=bg, fg="white",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(18, 12))

        for item in items:
            tk.Label(
                outer, text=item, bg=bg, fg="#E0E0E0",
                font=FONT, anchor="w"
            ).pack(fill="x", padx=24, pady=4)

        classic_button(outer, "Close", win.destroy).pack(pady=12)

    def open_spotify():
        open_list_app(
            "Spotify", "🎧", "#121212",
            ["Today's top hits", "Lo-fi beats", "Windows 7 classics"]
        )

    def open_discord():
        open_list_app(
            "Discord", "💬", "#36393F",
            ["# general", "# windows-7", "# gaming"]
        )

    def open_github():
        open_list_app(
            "GitHub", "🐙", "#24292F",
            ["my-windows7-project", "python-experiments", "dotfiles"]
        )

    downloadable_apps.update({
        "vscode": {
            "name": "VS Code", "symbol": "🟦",
            "desc": "Simulated code editor", "func": open_vscode
        },
        "youtube": {
            "name": "YouTube", "symbol": "▶️",
            "desc": "Simulated video app", "func": open_youtube
        },
        "bandlab": {
            "name": "BandLab", "symbol": "🎵",
            "desc": "Simulated music studio", "func": open_bandlab
        },
        "spotify": {
            "name": "Spotify", "symbol": "🎧",
            "desc": "Simulated music player", "func": open_spotify
        },
        "discord": {
            "name": "Discord", "symbol": "💬",
            "desc": "Simulated chat", "func": open_discord
        },
        "github": {
            "name": "GitHub", "symbol": "🐙",
            "desc": "Simulated repositories", "func": open_github
        },
    })

    def open_chrome():
        win, outer = make_window(root, "Google Chrome", "850x600")

        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=4, pady=4)

        classic_button(toolbar, "←", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "→", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "Home", lambda: go_home()).pack(side="left", padx=4)

        url_var = tk.StringVar(value="https://www.google.com")
        url_entry = tk.Entry(toolbar, textvariable=url_var, font=("Segoe UI", 10))
        url_entry.pack(side="left", fill="x", expand=True, padx=4)

        content = scrolledtext.ScrolledText(
            outer, wrap="word", font=("Consolas", 10),
            bg="white", relief="sunken", bd=1
        )
        content.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        def set_content(text):
            content.config(state="normal")
            content.delete("1.0", "end")
            content.insert("1.0", text)
            content.config(state="disabled")

        def go_home():
            url_var.set("https://www.google.com")
            set_content(
                "Google\n\n"
                "Type a URL or search term above and press Go / Enter.\n\n"
                "Special pages:\n"
                "  apps          →  Download extra Windows 7 programs\n"
                "  about:blank  →  Empty page\n\n"
                "You can also type real websites (text version only)."
            )

        def navigate(event=None):
            raw = url_var.get().strip()
            if not raw:
                return

            if raw.lower() in ("apps", "apps:", "download", "store"):
                show_app_store()
                return
            if raw.lower() in ("about:blank", "blank"):
                set_content("")
                return

            if not raw.startswith("http://") and not raw.startswith("https://"):
                if " " in raw or "." not in raw:
                    raw = "https://www.google.com/search?q=" + raw.replace(" ", "+")
                else:
                    raw = "https://" + raw
                url_var.set(raw)

            set_content("Loading… please wait…")
            win.update()

            try:
                req = Request(raw, headers={"User-Agent": "Mozilla/5.0 (Windows NT 6.1; Chrome Simulator)"})
                with urlopen(req, timeout=8) as resp:
                    html = resp.read().decode("utf-8", errors="replace")
                parser = TextExtractor()
                parser.feed(html)
                text = parser.get_text()
                if len(text) > 15000:
                    text = text[:15000] + "\n\n… (page truncated)"
                set_content(f"URL: {raw}\n{'='*60}\n\n{text}")
            except Exception as e:
                set_content(f"Could not load page.\n\nError: {e}\n\nTry another URL or visit the special page:  apps")

        def show_app_store():
            lines = [
                "Windows 7  –  App Store / Downloads",
                "=" * 50,
                "",
                "Click an app below to download & install it.",
                "Installed apps appear on the desktop and Start menu.",
                "",
            ]
            for key, info in downloadable_apps.items():
                status = "✓ INSTALLED" if key in installed_extra else "Click to install"
                lines.append(f"  {info['symbol']}  {info['name']}")
                lines.append(f"      {info['desc']}")
                lines.append(f"      Status: {status}")
                lines.append("")

            set_content("\n".join(lines))

            for child in list(outer.children.values()):
                if isinstance(child, tk.Frame) and getattr(child, "_is_store_btns", False):
                    child.destroy()

            btn_frame = tk.Frame(outer, bg=GRAY)
            btn_frame._is_store_btns = True
            btn_frame.pack(fill="x", padx=6, pady=4)

            def install(key):
                if key in installed_extra:
                    messagebox.showinfo("Already installed", f"{downloadable_apps[key]['name']} is already installed.")
                    return
                installed_extra.add(key)
                save_session()
                messagebox.showinfo("Download complete", f"{downloadable_apps[key]['name']} has been installed!\n\nIt now appears on the desktop and in the Start menu.")
                refresh_desktop_icons()
                show_app_store()

            for index, (key, info) in enumerate(downloadable_apps.items()):
                state = "disabled" if key in installed_extra else "normal"
                classic_button(
                    btn_frame,
                    f"Install {info['name']}",
                    lambda k=key: install(k),
                    state=state,
                    width=18
                ).grid(
                    row=index // 3,
                    column=index % 3,
                    padx=4,
                    pady=4,
                    sticky="ew"
                )

        classic_button(toolbar, "Go", navigate).pack(side="left", padx=4)
        url_entry.bind("<Return>", navigate)

        go_home()

    # ------------------------------------------------------------------
    # Dynamic app list
    # ------------------------------------------------------------------
    def get_app_list():
        core = [
            ("💻", "Computer", open_my_computer),
            ("📝", "Notepad", open_notepad),
            ("🧮", "Calculator", open_calculator),
            ("🎨", "Paint", open_paint),
            ("▣", "Command Prompt", open_terminal),
            ("🌐", "Google Chrome", open_chrome),
            ("💣", "Minesweeper", open_minesweeper),
            ("⭕", "Tic-Tac-Toe", open_tic_tac_toe),
            ("🔢", "Guessing Game", open_guessing_game),
            ("ℹ️", "About", open_about),
        ]
        extra = []
        for key in sorted(installed_extra):
            info = downloadable_apps[key]
            extra.append((info["symbol"], info["name"], info["func"]))
        return core + list(config.additional_apps) + extra

    def refresh_desktop_icons():
        for btn in icon_buttons:
            btn.destroy()
        icon_buttons.clear()
        max_rows = max(1, (root.winfo_screenheight() - 100) // 70)
        for index, (symbol, label, command) in enumerate(get_app_list()):
            row = index % max_rows
            column = index // max_rows
            btn = tk.Button(
                desktop, text=f"{symbol}\n{label}", command=command,
                bg=DESKTOP, fg="white", activebackground=DESKTOP,
                activeforeground="white", relief="flat", font=FONT,
                width=12, height=4, wraplength=90
            )
            btn.place(x=14 + column * 110, y=14 + row * 70)
            icon_buttons.append(btn)

    def toggle_start_menu():
        nonlocal start_menu
        if start_menu and start_menu.winfo_exists():
            start_menu.destroy()
            start_menu = None
            return

        start_menu = tk.Frame(root, bg=GRAY, bd=1, relief="solid")
        start_menu.place(x=4, rely=1.0, y=-42, anchor="sw", width=260)

        # Windows 7 style header
        header = tk.Frame(start_menu, bg=TITLE_BLUE, height=40)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text=config.title, bg=TITLE_BLUE, fg="white",
            font=("Segoe UI", 12, "bold"),
            anchor="w", padx=12
        ).pack(side="left", fill="y")

        for _, label, command in get_app_list():
            tk.Button(
                start_menu, text=label, command=command,
                anchor="w", bg=GRAY, fg=TEXT, font=FONT,
                relief="flat", padx=14, pady=5,
                activebackground="#E5F3FF"
            ).pack(fill="x")

        tk.Frame(start_menu, bg="#D0D0D0", height=1).pack(fill="x", padx=8, pady=4)

        if on_logout:
            tk.Button(
                start_menu, text="Log out", command=on_logout,
                anchor="w", bg=GRAY, fg=TEXT, font=FONT,
                relief="flat", padx=14, pady=5,
                activebackground="#E5F3FF"
            ).pack(fill="x")

        tk.Button(
            start_menu, text="Shut down", command=on_shutdown or root.destroy,
            anchor="w", bg=GRAY, fg=TEXT, font=FONT,
            relief="flat", padx=14, pady=5,
            activebackground="#E5F3FF"
        ).pack(fill="x")

    # Build desktop
    refresh_desktop_icons()

    # Taskbar (Windows 7 dark style)
    taskbar = tk.Frame(root, bg=TASKBAR, height=40)
    taskbar.pack(side="bottom", fill="x")
    taskbar.pack_propagate(False)

    # Start button (orb-like)
    start_btn = tk.Button(
        taskbar, text="Start", command=toggle_start_menu,
        bg="#2D5F9A", fg="white", font=("Segoe UI", 10, "bold"),
        relief="flat", padx=16, pady=4,
        activebackground="#3A7BC8"
    )
    start_btn.pack(side="left", padx=6, pady=5)

    clock = tk.Label(taskbar, bg=TASKBAR, fg="white", font=("Segoe UI", 9))
    clock.pack(side="right", padx=12)

    def update_clock():
        clock.config(text=strftime("%I:%M %p"))
        root.after(1000, update_clock)

    update_clock()


class DesktopApplication:
    def __init__(self, root, config=None):
        self.root = root
        self.config = config or DesktopConfig()
        self.session = DesktopSession(self.config.state_path)

    def run(self):
        if self.session.load().get("authenticated"):
            self.open_desktop()
        else:
            self.show_login()
        self.root.mainloop()

    def clear(self):
        try:
            self.root.attributes("-fullscreen", False)
        except tk.TclError:
            pass
        self.root.unbind("<Escape>")
        for child in list(self.root.winfo_children()):
            child.destroy()

    def show_login(self):
        self.clear()
        root = self.root
        config = self.config
        root.title(config.title)
        root.geometry("400x280")
        root.resizable(False, False)
        root.configure(bg=config.desktop_color)
        root.update_idletasks()
        x = (root.winfo_screenwidth() // 2) - 200
        y = (root.winfo_screenheight() // 2) - 140
        root.geometry(f"+{x}+{y}")

        outer = tk.Frame(root, bg=config.window_bg, bd=1, relief="solid")
        outer.pack(fill="both", expand=True, padx=20, pady=20)

        header = tk.Frame(outer, bg=config.title_color, height=32)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text=f"Welcome to {config.title}", bg=config.title_color, fg="white",
            font=("Segoe UI", 11, "bold")
        ).pack(side="left", padx=12, pady=4)

        content = tk.Frame(outer, bg=config.window_bg)
        content.pack(fill="both", expand=True, padx=24, pady=18)

        tk.Label(
            content, text="Enter password to log on:", bg=config.window_bg,
            fg=config.text_color, font=config.font
        ).pack(anchor="w", pady=(0, 8))

        password_entry = tk.Entry(
            content, show="*", font=("Segoe UI", 12), relief="sunken", bd=1, width=28
        )
        password_entry.pack(pady=(0, 12))
        password_entry.focus_set()

        remember_var = tk.BooleanVar(value=self.session.enabled and bool(config.state_path))
        tk.Checkbutton(
            content, text="Remember me on this device", variable=remember_var,
            bg=config.window_bg, fg=config.text_color, font=config.font,
            activebackground=config.window_bg
        ).pack(anchor="w", pady=(0, 8))

        status = tk.Label(content, text="", bg=config.window_bg, fg="#aa0000", font=config.font)
        status.pack()

        def attempt_login(event=None):
            if password_entry.get() != config.password:
                status.config(text="Incorrect password. Try again.")
                password_entry.delete(0, "end")
                password_entry.focus_set()
                return
            saved_apps = self.session.load().get("installed_apps", [])
            self.session.enabled = remember_var.get() and bool(config.state_path)
            try:
                if self.session.enabled:
                    self.session.save({
                        "authenticated": True,
                        "installed_apps": saved_apps,
                    })
                else:
                    self.session.clear()
            except OSError as e:
                status.config(text=f"Could not save session: {e}")
                return
            self.open_desktop()

        btn_frame = tk.Frame(content, bg=config.window_bg)
        btn_frame.pack(pady=(12, 0))

        _classic_button(btn_frame, "OK", attempt_login, config, width=10).pack(side="left", padx=4)
        _classic_button(btn_frame, "Cancel", root.destroy, config, width=10).pack(side="left", padx=4)

        password_entry.bind("<Return>", attempt_login)

    def open_desktop(self):
        self.clear()
        self.root.resizable(True, True)
        start_desktop(
            self.root,
            config=self.config,
            session=self.session,
            on_logout=self.logout,
            on_shutdown=self.root.destroy,
        )

    def logout(self):
        self.session.clear()
        self.show_login()


def show_login(config=None):
    root = tk.Tk()
    DesktopApplication(root, config).run()


if __name__ == "__main__":
    show_login()
