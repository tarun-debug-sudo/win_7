import ast
import operator
import random
import os
import tkinter as tk
from tkinter import messagebox, filedialog, scrolledtext
from time import strftime
from urllib.request import urlopen, Request
from html.parser import HTMLParser
from html import unescape

WINDOW_BG = "#F5F5F7"
TITLE_BG = "#E8E8ED"
BUTTON_BG = "#FFFFFF"
BUTTON_ACTIVE = "#E5E5EA"
TEXT = "#1D1D1F"
MUTED = "#6E6E73"
ACCENT = "#0A84FF"
BORDER = "#D2D2D7"
DOCK_BG = "#D8D8DE"
FONT = ("SF Pro Text", 10)
MONO_FONT = ("SF Mono", 10)
PASSWORD = "win95"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
SIM_DRIVE = os.path.join(SCRIPT_DIR, "MacOS_Drive")
os.makedirs(SIM_DRIVE, exist_ok=True)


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


def mix_color(start, end, amount):
    start = start.lstrip("#")
    end = end.lstrip("#")
    values = []
    for index in (0, 2, 4):
        a = int(start[index:index + 2], 16)
        b = int(end[index:index + 2], 16)
        values.append(round(a + (b - a) * amount))
    return "#%02X%02X%02X" % tuple(values)


def classic_button(parent, text, command, **kwargs):
    options = {
        "bg": BUTTON_BG,
        "fg": TEXT,
        "font": FONT,
        "relief": "flat",
        "bd": 0,
        "highlightthickness": 1,
        "highlightbackground": BORDER,
        "activebackground": BUTTON_ACTIVE,
        "activeforeground": TEXT,
        "padx": 10,
        "pady": 5,
    }
    options.update(kwargs)
    return tk.Button(parent, text=text, command=command, **options)


def make_window(parent, title, size="500x350"):
    win = tk.Toplevel(parent)
    win.overrideredirect(True)
    win.title(title)
    win.geometry(size)
    win.configure(bg=BORDER)

    outer = tk.Frame(win, bg=WINDOW_BG, bd=1, relief="solid")
    outer.pack(fill="both", expand=True)

    title_bar = tk.Frame(outer, bg=TITLE_BG, height=38)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)

    controls = tk.Frame(title_bar, bg=TITLE_BG)
    controls.pack(side="left", padx=8, pady=8)

    def toggle_zoom():
        win.attributes("-fullscreen", not win.attributes("-fullscreen"))

    for symbol, color, command in [
        ("●", "#FF5F57", win.destroy),
        ("●", "#FEBC2E", win.iconify),
        ("●", "#28C840", toggle_zoom),
    ]:
        tk.Button(
            controls, text=symbol, fg=color, bg=TITLE_BG,
            activebackground=TITLE_BG, activeforeground=color,
            relief="flat", bd=0, font=("SF Pro Text", 12),
            width=2, height=1, command=command
        ).pack(side="left", padx=2)

    title_label = tk.Label(
        title_bar, text=title, bg=TITLE_BG, fg=TEXT,
        font=("SF Pro Text", 10, "bold")
    )
    title_label.pack(side="left", expand=True)

    drag_offset = [0, 0]

    def start_drag(event):
        drag_offset[0] = event.x_root - win.winfo_rootx()
        drag_offset[1] = event.y_root - win.winfo_rooty()

    def drag(event):
        x = event.x_root - drag_offset[0]
        y = event.y_root - drag_offset[1]
        win.geometry(f"+{x}+{y}")

    for widget in (title_bar, title_label):
        widget.bind("<ButtonPress-1>", start_drag)
        widget.bind("<B1-Motion>", drag)

    win.lift()
    return win, outer


def start_desktop(root):
    root.title("macOS")
    root.configure(bg="#1C1C1E")
    root.attributes("-fullscreen", True)

    def toggle_fullscreen(event=None):
        root.attributes("-fullscreen", not root.attributes("-fullscreen"))

    root.bind("<Escape>", toggle_fullscreen)

    menubar = tk.Frame(root, bg=WINDOW_BG, height=28)
    menubar.pack(side="top", fill="x")
    menubar.pack_propagate(False)

    dock = tk.Frame(root, bg=DOCK_BG, height=72)
    dock.pack(side="bottom", fill="x")
    dock.pack_propagate(False)
    dock_inner = tk.Frame(dock, bg=DOCK_BG)
    dock_inner.pack(expand=True)

    desktop = tk.Canvas(root, bg="#5E5CE6", bd=0, highlightthickness=0)
    desktop.pack(fill="both", expand=True)

    def draw_wallpaper(event=None):
        width = max(desktop.winfo_width(), 1)
        height = max(desktop.winfo_height(), 1)
        desktop.delete("wallpaper")
        steps = 80
        for index in range(steps):
            color = mix_color("#5E5CE6", "#1C1C1E", index / (steps - 1))
            top = index * height / steps
            bottom = (index + 1) * height / steps + 1
            desktop.create_rectangle(
                0, top, width, bottom,
                fill=color, outline=color, tags="wallpaper"
            )
        desktop.tag_lower("wallpaper")

    desktop.bind("<Configure>", draw_wallpaper)

    launchpad = None
    icon_items = []

    def open_notepad(filepath=None):
        win, outer = make_window(root, "Notepad", "650x450")

        menubar_widget = tk.Menu(win)
        win.config(menu=menubar_widget)
        file_menu = tk.Menu(menubar_widget, tearoff=0)
        menubar_widget.add_cascade(label="File", menu=file_menu)

        text = tk.Text(
            outer, wrap="word", font=("SF Mono", 11),
            relief="flat", bd=0, undo=True, bg="white", fg=TEXT,
            insertbackground=TEXT
        )
        text.pack(fill="both", expand=True, padx=12, pady=12)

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
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    win.title(f"Notepad - {os.path.basename(path)}")
                    messagebox.showinfo("Notepad", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        file_menu.add_command(label="New", command=do_new)
        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Close", command=win.destroy)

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
        win, outer = make_window(root, "Calculator", "280x360")
        display = tk.Entry(
            outer, justify="right", font=("SF Pro Display", 24),
            bd=0, relief="flat", bg=WINDOW_BG, fg=TEXT
        )
        display.pack(fill="x", padx=12, pady=12)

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
            row_frame = tk.Frame(outer, bg=WINDOW_BG)
            row_frame.pack(fill="both", expand=True, padx=8, pady=2)
            for value in row:
                classic_button(
                    row_frame, value, lambda v=value: press(v),
                    font=("SF Pro Text", 14)
                ).pack(side="left", fill="both", expand=True, padx=3, pady=3)

    def open_paint():
        win, outer = make_window(root, "Paint", "600x430")
        toolbar = tk.Frame(outer, bg=WINDOW_BG)
        toolbar.pack(fill="x", padx=8, pady=8)

        color = tk.StringVar(value="#000000")
        for label, value in [
            ("Black", "#000000"), ("Red", "#FF3B30"),
            ("Blue", "#0A84FF"), ("Green", "#34C759"),
        ]:
            tk.Radiobutton(
                toolbar, text=label, variable=color, value=value,
                bg=WINDOW_BG, fg=TEXT, font=FONT,
                activebackground=WINDOW_BG, selectcolor=BUTTON_BG
            ).pack(side="left", padx=4)

        canvas = tk.Canvas(outer, bg="white", cursor="cross", relief="flat", bd=0)
        canvas.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        def paint(event):
            radius = 3
            canvas.create_oval(
                event.x - radius, event.y - radius,
                event.x + radius, event.y + radius,
                fill=color.get(), outline=color.get()
            )

        canvas.bind("<B1-Motion>", paint)
        canvas.bind("<Button-1>", paint)

    def open_my_computer():
        win, outer = make_window(root, "My Computer", "480x380")
        tk.Label(
            outer, text="My Computer", bg=WINDOW_BG, fg=TEXT,
            font=("SF Pro Text", 14, "bold")
        ).pack(pady=(16, 8))

        listbox = tk.Listbox(
            outer, font=MONO_FONT, bg="white", fg=TEXT,
            relief="flat", bd=0, selectbackground="#D6E8FF",
            selectforeground=TEXT, activestyle="none"
        )
        listbox.pack(fill="both", expand=True, padx=16, pady=8)

        def refresh_list():
            listbox.delete(0, "end")
            listbox.insert("end", "💽  Local Disk (C:)")
            listbox.insert("end", "")
            try:
                files = sorted(os.listdir(SIM_DRIVE))
                if not files:
                    listbox.insert("end", "(empty - save files from Notepad)")
                else:
                    for name in files:
                        full = os.path.join(SIM_DRIVE, name)
                        if os.path.isdir(full):
                            listbox.insert("end", f"📁  {name}")
                        else:
                            listbox.insert("end", f"📄  {name}")
            except Exception as e:
                listbox.insert("end", f"(error: {e})")

        refresh_list()

        def on_double(event=None):
            selection = listbox.curselection()
            if not selection:
                return
            item = listbox.get(selection[0])
            if "📄" in item:
                name = item.split("📄", 1)[-1].strip()
                if not name:
                    return
                path = os.path.join(SIM_DRIVE, name)
                if os.path.isfile(path):
                    open_notepad(path)
                else:
                    messagebox.showerror("Error", f"File not found:\n{path}")

        listbox.bind("<Double-Button-1>", on_double)

        btn_frame = tk.Frame(outer, bg=WINDOW_BG)
        btn_frame.pack(fill="x", padx=12, pady=(0, 12))
        classic_button(btn_frame, "Refresh", refresh_list).pack(side="left", padx=4)
        classic_button(btn_frame, "Open selected", on_double).pack(side="left", padx=4)

    def open_terminal():
        win, outer = make_window(root, "Terminal", "620x400")

        output = tk.Text(
            outer, bg="#1C1C1E", fg="#F5F5F7", insertbackground="white",
            font=MONO_FONT, relief="flat", bd=0, wrap="word", state="disabled"
        )
        output.pack(fill="both", expand=True, padx=12, pady=(12, 4))

        command_entry = tk.Entry(
            outer, bg="#1C1C1E", fg="#F5F5F7", insertbackground="white",
            font=MONO_FONT, relief="flat", bd=0
        )
        command_entry.pack(fill="x", padx=12, pady=(4, 12))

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

            print_line(f"user@macOS ~ % {command}")
            parts = command.split(maxsplit=1)
            name = parts[0].lower()
            argument = parts[1] if len(parts) > 1 else ""

            if name in ("help", "?"):
                print_line("Commands: help, ver, dir, ls, date, time, echo, cls, clear, type, cat, pwd, whoami, exit")
            elif name == "ver":
                print_line("macOS Simulator")
            elif name in ("dir", "ls"):
                print_line(" Directory of /Users/user")
                print_line("Applications      Documents      Downloads")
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
            elif name in ("cls", "clear"):
                output.config(state="normal")
                output.delete("1.0", "end")
                output.config(state="disabled")
            elif name in ("type", "cat"):
                path = os.path.join(SIM_DRIVE, argument)
                if os.path.isfile(path):
                    try:
                        with open(path, "r", encoding="utf-8", errors="replace") as f:
                            print_line(f.read())
                    except Exception as e:
                        print_line(str(e))
                else:
                    print_line("File not found.")
            elif name == "pwd":
                print_line("/Users/user")
            elif name == "whoami":
                print_line("user")
            elif name == "exit":
                win.destroy()
            else:
                print_line(f"zsh: command not found: {name}")

        print_line("macOS Terminal")
        print_line("Type HELP to see available commands.")
        print_line(f"Simulated drive: {SIM_DRIVE}")
        command_entry.bind("<Return>", run_command)
        command_entry.focus_set()

    def open_tic_tac_toe():
        win, outer = make_window(root, "Tic-Tac-Toe", "320x390")
        board = [""] * 9
        turn = ["X"]

        status = tk.Label(outer, text="X's turn", bg=WINDOW_BG, fg=TEXT, font=FONT)
        status.pack(pady=10)
        grid = tk.Frame(outer, bg=WINDOW_BG)
        grid.pack()
        buttons = []

        def winner():
            lines = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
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
            for button in buttons:
                button.config(text="")

        for index in range(9):
            button = tk.Button(
                grid, text="", width=5, height=2, font=("SF Pro Text", 18),
                bg=BUTTON_BG, fg=TEXT, relief="flat", bd=0,
                activebackground=BUTTON_ACTIVE,
                command=lambda i=index: play(i)
            )
            button.grid(row=index // 3, column=index % 3, padx=3, pady=3)
            buttons.append(button)

        classic_button(outer, "New Game", reset).pack(pady=10)

    def open_guessing_game():
        win, outer = make_window(root, "Number Guessing Game", "340x280")
        secret = [random.randint(1, 20)]
        attempts = [0]

        tk.Label(outer, text="Guess a number from 1 to 20", bg=WINDOW_BG, fg=TEXT, font=FONT).pack(pady=(24, 10))
        entry = tk.Entry(outer, justify="center", font=("SF Pro Text", 16), relief="flat", bd=0)
        entry.pack(fill="x", padx=24)
        result = tk.Label(outer, text="", bg=WINDOW_BG, fg=TEXT, font=FONT)
        result.pack(pady=12)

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
        classic_button(outer, "Guess", guess).pack(pady=4)
        classic_button(outer, "New Game", new_game).pack(pady=4)

    def open_minesweeper():
        win, outer = make_window(root, "Minesweeper", "340x440")
        rows, cols, mine_count = 9, 9, 10
        mines, revealed, flags = set(), set(), set()
        buttons = {}
        game_over = [False]
        first_click = [True]

        status = tk.Label(outer, text="Find all 10 mines", bg=WINDOW_BG, fg=TEXT, font=("SF Pro Text", 10, "bold"))
        status.pack(pady=8)

        board = tk.Frame(outer, bg=BORDER, bd=1, relief="solid")
        board.pack(padx=8, pady=6)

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
                buttons[cell].config(text="*", bg="#FF8080")

        def reveal(row, col):
            if game_over[0] or (row, col) in revealed or (row, col) in flags:
                return
            if first_click[0]:
                available = [(r, c) for r in range(rows) for c in range(cols) if (r, c) != (row, col)]
                mines.update(random.sample(available, mine_count))
                first_click[0] = False
            if (row, col) in mines:
                game_over[0] = True
                buttons[(row, col)].config(text="*", bg="#FF8080")
                show_mines()
                status.config(text="Game over")
                return

            pending = [(row, col)]
            colors = {1: "#0A84FF", 2: "#34C759", 3: "#FF3B30", 4: "#5E5CE6",
                      5: "#AF52DE", 6: "#64D2FF", 7: "#1D1D1F", 8: "#8E8E93"}

            while pending:
                cell = pending.pop()
                if cell in revealed or cell in flags:
                    continue
                revealed.add(cell)
                r, c = cell
                count = nearby_mines(r, c)
                button = buttons[cell]
                button.config(text=str(count) if count else "", relief="flat", state="disabled", bg="#E5E5EA")
                if count:
                    button.config(fg=colors[count])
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
                buttons[cell].config(text="F", fg="#FF3B30")
            status.config(text=f"Flags: {len(flags)} / {mine_count}")
            return "break"

        def new_game():
            mines.clear()
            revealed.clear()
            flags.clear()
            game_over[0] = False
            first_click[0] = True
            status.config(text="Find all 10 mines")
            for button in buttons.values():
                button.config(text="", state="normal", relief="flat", bg=BUTTON_BG, fg=TEXT)

        for row in range(rows):
            for col in range(cols):
                button = tk.Button(
                    board, text="", width=2, height=1,
                    font=("SF Pro Text", 10, "bold"),
                    bg=BUTTON_BG, fg=TEXT, relief="flat", bd=0,
                    activebackground=BUTTON_ACTIVE,
                    command=lambda r=row, c=col: reveal(r, c)
                )
                button.grid(row=row, column=col, padx=1, pady=1)
                button.bind("<Button-3>", lambda e, r=row, c=col: toggle_flag(e, r, c))
                buttons[(row, col)] = button

        classic_button(outer, "New Game", new_game).pack(pady=6)

    def open_about():
        messagebox.showinfo(
            "About This Mac",
            "macOS\n\nA fully operable desktop simulator\nwith Safari, Notepad (save/load),\nand downloadable apps.\n\nPassword: win95"
        )

    downloadable_apps = {
        "solitaire": {"name": "Solitaire", "symbol": "🃏", "desc": "Classic Solitaire (simple version)", "func": None},
        "clock": {"name": "Clock", "symbol": "🕐", "desc": "Digital clock", "func": None},
        "snake": {"name": "Snake", "symbol": "🐍", "desc": "Classic Snake game", "func": None},
        "excel": {"name": "Excel", "symbol": "📊", "desc": "Simple spreadsheet", "func": None},
        "vscode": {"name": "VS Code", "symbol": "💻", "desc": "Lightweight code editor", "func": None},
        "word": {"name": "Word", "symbol": "📝", "desc": "Word processor", "func": None},
        "powerpoint": {"name": "PowerPoint", "symbol": "📽️", "desc": "Simple presentation viewer", "func": None},
        "media_player": {"name": "Media Player", "symbol": "🎵", "desc": "Music player with visualizer", "func": None},
        "piskel": {"name": "Pixel Paint", "symbol": "🎨", "desc": "Pixel art editor", "func": None},
        "tetris": {"name": "Tetris", "symbol": "🧱", "desc": "Classic Tetris clone", "func": None},
    }
    installed_extra = set()

    def open_solitaire():
        win, outer = make_window(root, "Solitaire", "420x340")
        tk.Label(outer, text="🃏 Solitaire", bg=WINDOW_BG, fg=TEXT, font=("SF Pro Text", 16, "bold")).pack(pady=24)
        tk.Label(outer, text="Simple Klondike-style placeholder.\nDeal cards and try to build foundations!", bg=WINDOW_BG, fg=MUTED, font=FONT).pack()
        classic_button(outer, "Deal New Game", lambda: messagebox.showinfo("Solitaire", "New game dealt!\n(Full play logic coming in a future update)")).pack(pady=24)

    def open_clock_app():
        win, outer = make_window(root, "Clock", "280x180")
        label = tk.Label(outer, bg=WINDOW_BG, font=("SF Mono", 28, "bold"), fg=ACCENT)
        label.pack(expand=True)

        def tick():
            if win.winfo_exists():
                label.config(text=strftime("%H:%M:%S"))
                win.after(1000, tick)

        tick()

    def open_snake():
        win, outer = make_window(root, "Snake", "420x460")
        canvas = tk.Canvas(outer, width=400, height=400, bg="#1C1C1E", highlightthickness=0)
        canvas.pack(padx=10, pady=10)
        score_label = tk.Label(outer, text="Score: 0", bg=WINDOW_BG, fg=TEXT, font=FONT)
        score_label.pack()

        cell = 20
        direction = ["Right"]
        snake = [(5, 10), (4, 10), (3, 10)]
        food = [random.randint(0, 19), random.randint(0, 19)]
        score = [0]
        running = [True]

        def draw():
            canvas.delete("all")
            for x, y in snake:
                canvas.create_rectangle(x * cell, y * cell, (x + 1) * cell, (y + 1) * cell, fill="#34C759")
            fx, fy = food
            canvas.create_oval(fx * cell, fy * cell, (fx + 1) * cell, (fy + 1) * cell, fill="#FF3B30")

        def move():
            if not running[0] or not win.winfo_exists():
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

            if head[0] < 0 or head[0] >= 20 or head[1] < 0 or head[1] >= 20 or tuple(head) in snake:
                running[0] = False
                canvas.create_text(200, 200, text="GAME OVER", fill="white", font=("SF Pro Display", 24, "bold"))
                return

            snake.insert(0, tuple(head))
            if tuple(head) == tuple(food):
                score[0] += 10
                score_label.config(text=f"Score: {score[0]}")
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

    def open_excel():
        win, outer = make_window(root, "Excel", "700x480")
        rows, cols = 8, 6
        cells = {}
        formula_bar = tk.Entry(outer, font=MONO_FONT, relief="flat", bd=0)
        formula_bar.pack(fill="x", padx=12, pady=(12, 6))

        grid_frame = tk.Frame(outer, bg=WINDOW_BG)
        grid_frame.pack(fill="both", expand=True, padx=12, pady=6)

        tk.Label(grid_frame, text="", width=4, bg=WINDOW_BG).grid(row=0, column=0)
        for c in range(cols):
            tk.Label(grid_frame, text=chr(65 + c), width=10, bg=TITLE_BG, fg=TEXT, relief="flat", bd=0).grid(row=0, column=c + 1, sticky="nsew")

        def on_cell_focus(r, c):
            key = (r, c)
            formula_bar.delete(0, "end")
            formula_bar.insert(0, cells[key].get())

        for r in range(rows):
            tk.Label(grid_frame, text=str(r + 1), width=4, bg=TITLE_BG, fg=TEXT, relief="flat", bd=0).grid(row=r + 1, column=0, sticky="nsew")
            for c in range(cols):
                entry = tk.Entry(grid_frame, width=10, font=MONO_FONT, relief="flat", bd=0, justify="right")
                entry.grid(row=r + 1, column=c + 1, sticky="nsew", padx=1, pady=1)
                cells[(r, c)] = entry
                entry.bind("<FocusIn>", lambda ev, rr=r, cc=c: on_cell_focus(rr, cc))

        status = tk.Label(outer, text="Click cells to edit. Simple grid (no full formulas yet).", bg=WINDOW_BG, fg=MUTED, font=("SF Pro Text", 9))
        status.pack(pady=4)

        def clear_all():
            for entry in cells.values():
                entry.delete(0, "end")

        classic_button(outer, "Clear All", clear_all).pack(pady=6)

    def open_vscode():
        win, outer = make_window(root, "Visual Studio Code", "750x500")
        outer.configure(bg="#1E1E1E")
        toolbar = tk.Frame(outer, bg="#1E1E1E")
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="  VS Code", bg="#1E1E1E", fg="#CCCCCC", font=("SF Pro Text", 10)).pack(side="left", padx=8, pady=6)

        text = tk.Text(
            outer, wrap="none", font=MONO_FONT,
            bg="#1E1E1E", fg="#D4D4D4", insertbackground="white",
            relief="flat", undo=True, tabs=("4c",)
        )
        text.pack(fill="both", expand=True, padx=4, pady=4)

        status = tk.Label(outer, text="Ln 1, Col 1  |  UTF-8  |  Plain Text", bg=ACCENT, fg="white", font=("SF Pro Text", 9), anchor="w")
        status.pack(fill="x")

        current_file = [None]

        def update_status(event=None):
            try:
                position = text.index("insert")
                line, column = position.split(".")
                status.config(text=f"Ln {line}, Col {int(column) + 1}  |  UTF-8  |  Plain Text")
            except Exception:
                pass

        text.bind("<KeyRelease>", update_status)
        text.bind("<ButtonRelease>", update_status)

        menubar_widget = tk.Menu(win)
        win.config(menu=menubar_widget)
        file_menu = tk.Menu(menubar_widget, tearoff=0)
        menubar_widget.add_cascade(label="File", menu=file_menu)

        def do_open():
            path = filedialog.askopenfilename(
                initialdir=SIM_DRIVE, title="Open File",
                filetypes=[("All files", "*.*"), ("Python", "*.py"), ("Text", "*.txt")]
            )
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Visual Studio Code - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("VS Code", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(
                initialdir=SIM_DRIVE, defaultextension=".txt",
                filetypes=[("All files", "*.*"), ("Python", "*.py"), ("Text", "*.txt")]
            )
            if path:
                current_file[0] = path
                do_save()
                win.title(f"Visual Studio Code - {os.path.basename(path)}")

        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Close", command=win.destroy)

        text.insert("1.0", "# Welcome to VS Code\nprint('Hello from macOS!')\n")

    def open_word():
        win, outer = make_window(root, "Word", "700x500")
        toolbar = tk.Frame(outer, bg=WINDOW_BG)
        toolbar.pack(fill="x", padx=8, pady=6)
        classic_button(toolbar, "B", lambda: None).pack(side="left", padx=2)
        classic_button(toolbar, "I", lambda: None).pack(side="left", padx=2)
        classic_button(toolbar, "U", lambda: None).pack(side="left", padx=2)

        text = tk.Text(outer, wrap="word", font=("Times New Roman", 12), relief="flat", bd=0, undo=True, bg="white", fg=TEXT)
        text.pack(fill="both", expand=True, padx=12, pady=12)

        current_file = [None]

        menubar_widget = tk.Menu(win)
        win.config(menu=menubar_widget)
        file_menu = tk.Menu(menubar_widget, tearoff=0)
        menubar_widget.add_cascade(label="File", menu=file_menu)

        def do_open():
            path = filedialog.askopenfilename(initialdir=SIM_DRIVE, title="Open", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Word - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("Word", "Document saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(initialdir=SIM_DRIVE, defaultextension=".txt", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if path:
                current_file[0] = path
                do_save()
                win.title(f"Word - {os.path.basename(path)}")

        file_menu.add_command(label="New", command=lambda: text.delete("1.0", "end"))
        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Close", command=win.destroy)

        text.insert("1.0", "Start typing your document here...\n")

    def open_powerpoint():
        win, outer = make_window(root, "PowerPoint", "640x480")
        slides = [
            "Welcome to PowerPoint!\n\nClick Next to see more slides.",
            "Slide 2: Features\n\n• Simple presentations\n• macOS look\n• Easy navigation",
            "Slide 3: Thank You\n\nThis is a lightweight simulator.\nEnjoy macOS!",
        ]
        current = [0]
        content = tk.Label(
            outer, text=slides[0], bg="white", fg=TEXT,
            font=("SF Pro Display", 16), justify="left", anchor="nw",
            relief="flat", bd=0, padx=24, pady=24
        )
        content.pack(fill="both", expand=True, padx=16, pady=16)

        def next_slide():
            current[0] = (current[0] + 1) % len(slides)
            content.config(text=slides[current[0]])

        def prev_slide():
            current[0] = (current[0] - 1) % len(slides)
            content.config(text=slides[current[0]])

        btn_frame = tk.Frame(outer, bg=WINDOW_BG)
        btn_frame.pack(fill="x", pady=8)
        classic_button(btn_frame, "← Previous", prev_slide).pack(side="left", padx=12)
        classic_button(btn_frame, "Next →", next_slide).pack(side="right", padx=12)

    def open_media_player():
        win, outer = make_window(root, "Media Player", "420x340")
        canvas = tk.Canvas(outer, bg="#1C1C1E", height=180, highlightthickness=0)
        canvas.pack(fill="x", padx=12, pady=12)

        bars = []
        for index in range(20):
            bars.append(canvas.create_rectangle(10 + index * 18, 160, 22 + index * 18, 160, fill="#34C759"))

        playing = [False]

        def animate():
            if not win.winfo_exists():
                return
            if playing[0]:
                for index, bar in enumerate(bars):
                    height = random.randint(10, 140)
                    canvas.coords(bar, 10 + index * 18, 160 - height, 22 + index * 18, 160)
            win.after(100, animate)

        status = tk.Label(outer, text="Ready", bg=WINDOW_BG, fg=TEXT, font=FONT)
        status.pack()

        def play():
            playing[0] = True
            status.config(text="Playing...  ♪ ♫  (simulated)")
            animate()

        def stop():
            playing[0] = False
            status.config(text="Stopped")

        btn_frame = tk.Frame(outer, bg=WINDOW_BG)
        btn_frame.pack(pady=10)
        classic_button(btn_frame, "▶ Play", play).pack(side="left", padx=6)
        classic_button(btn_frame, "■ Stop", stop).pack(side="left", padx=6)

    def open_pixel_paint():
        win, outer = make_window(root, "Pixel Paint", "520x500")
        size = 16
        pixel = 20
        colors = ["#000000", "#FFFFFF", "#FF3B30", "#34C759", "#0A84FF", "#FFCC00", "#AF52DE", "#64D2FF"]
        current_color = [colors[0]]

        toolbar = tk.Frame(outer, bg=WINDOW_BG)
        toolbar.pack(fill="x", padx=8, pady=8)
        for color in colors:
            button = tk.Button(
                toolbar, bg=color, width=2, height=1, relief="flat", bd=0,
                activebackground=color,
                command=lambda c=color: current_color.__setitem__(0, c)
            )
            button.pack(side="left", padx=3)

        canvas = tk.Canvas(outer, width=size * pixel, height=size * pixel, bg="white", relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDER)
        canvas.pack(padx=12, pady=8)

        grid = [[None for _ in range(size)] for _ in range(size)]

        def draw_pixel(event):
            x = event.x // pixel
            y = event.y // pixel
            if 0 <= x < size and 0 <= y < size:
                if grid[y][x]:
                    canvas.delete(grid[y][x])
                grid[y][x] = canvas.create_rectangle(
                    x * pixel, y * pixel, (x + 1) * pixel, (y + 1) * pixel,
                    fill=current_color[0], outline="#E5E5EA"
                )

        canvas.bind("<B1-Motion>", draw_pixel)
        canvas.bind("<Button-1>", draw_pixel)

        def clear():
            canvas.delete("all")
            for y in range(size):
                for x in range(size):
                    grid[y][x] = None

        classic_button(outer, "Clear", clear).pack(pady=6)

    def open_tetris():
        win, outer = make_window(root, "Tetris", "320x500")
        cols, rows = 10, 18
        cell_size = 22
        canvas = tk.Canvas(outer, width=cols * cell_size, height=rows * cell_size, bg="#1C1C1E", highlightthickness=0)
        canvas.pack(padx=12, pady=12)
        score_label = tk.Label(outer, text="Score: 0", bg=WINDOW_BG, fg=TEXT, font=FONT)
        score_label.pack()

        shapes = [
            [[1, 1, 1, 1]], [[1, 1], [1, 1]], [[0, 1, 0], [1, 1, 1]],
            [[1, 1, 0], [0, 1, 1]], [[0, 1, 1], [1, 1, 0]],
            [[1, 0, 0], [1, 1, 1]], [[0, 0, 1], [1, 1, 1]],
        ]
        colors = ["#64D2FF", "#FFCC00", "#AF52DE", "#34C759", "#FF3B30", "#0A84FF", "#FF9F0A"]

        board = [[0] * cols for _ in range(rows)]
        current = [None]
        score = [0]
        running = [True]
        position = [0, 3]

        def collides(dr=0, dc=0, shape=None):
            selected = shape or current[0]["shape"]
            for r, row in enumerate(selected):
                for c, value in enumerate(row):
                    if value:
                        nr, nc = position[0] + r + dr, position[1] + c + dc
                        if nr >= rows or nc < 0 or nc >= cols or (nr >= 0 and board[nr][nc]):
                            return True
            return False

        def new_piece():
            index = random.randint(0, len(shapes) - 1)
            current[0] = {"shape": shapes[index], "color": colors[index]}
            position[0] = 0
            position[1] = cols // 2 - len(shapes[index][0]) // 2
            if collides():
                running[0] = False
                canvas.create_text(cols * cell_size // 2, rows * cell_size // 2, text="GAME OVER", fill="white", font=("SF Pro Display", 20, "bold"))

        def merge():
            shape = current[0]["shape"]
            for r, row in enumerate(shape):
                for c, value in enumerate(row):
                    if value and position[0] + r >= 0:
                        board[position[0] + r][position[1] + c] = current[0]["color"]

        def clear_lines():
            nonlocal board
            new_board = [row for row in board if any(cell == 0 for cell in row)]
            cleared = rows - len(new_board)
            for _ in range(cleared):
                new_board.insert(0, [0] * cols)
            board = new_board
            score[0] += cleared * 100
            score_label.config(text=f"Score: {score[0]}")

        def draw():
            canvas.delete("all")
            for r in range(rows):
                for c in range(cols):
                    if board[r][c]:
                        canvas.create_rectangle(c * cell_size, r * cell_size, (c + 1) * cell_size, (r + 1) * cell_size, fill=board[r][c], outline="#333333")
            if current[0]:
                shape = current[0]["shape"]
                for r, row in enumerate(shape):
                    for c, value in enumerate(row):
                        if value:
                            x = (position[1] + c) * cell_size
                            y = (position[0] + r) * cell_size
                            canvas.create_rectangle(x, y, x + cell_size, y + cell_size, fill=current[0]["color"], outline="white")

        def tick():
            if not running[0] or not win.winfo_exists():
                return
            if not collides(dr=1):
                position[0] += 1
            else:
                merge()
                clear_lines()
                new_piece()
            draw()
            win.after(400, tick)

        def on_key(event):
            if not running[0]:
                return
            key = event.keysym
            if key == "Left" and not collides(dc=-1):
                position[1] -= 1
            elif key == "Right" and not collides(dc=1):
                position[1] += 1
            elif key == "Down" and not collides(dr=1):
                position[0] += 1
            elif key in ("Up", "x"):
                shape = current[0]["shape"]
                rotated = [list(row) for row in zip(*shape[::-1])]
                if not collides(shape=rotated):
                    current[0]["shape"] = rotated
            draw()

        win.bind("<Key>", on_key)
        win.focus_set()
        new_piece()
        draw()
        tick()

    downloadable_apps["solitaire"]["func"] = open_solitaire
    downloadable_apps["clock"]["func"] = open_clock_app
    downloadable_apps["snake"]["func"] = open_snake
    downloadable_apps["excel"]["func"] = open_excel
    downloadable_apps["vscode"]["func"] = open_vscode
    downloadable_apps["word"]["func"] = open_word
    downloadable_apps["powerpoint"]["func"] = open_powerpoint
    downloadable_apps["media_player"]["func"] = open_media_player
    downloadable_apps["piskel"]["func"] = open_pixel_paint
    downloadable_apps["tetris"]["func"] = open_tetris

    def open_chrome():
        win, outer = make_window(root, "Safari", "850x600")

        toolbar = tk.Frame(outer, bg=TITLE_BG)
        toolbar.pack(fill="x", padx=8, pady=8)

        classic_button(toolbar, "←", lambda: None).pack(side="left", padx=2)
        classic_button(toolbar, "→", lambda: None).pack(side="left", padx=2)
        classic_button(toolbar, "Home", lambda: go_home()).pack(side="left", padx=6)

        url_var = tk.StringVar(value="https://www.google.com")
        url_entry = tk.Entry(toolbar, textvariable=url_var, font=FONT, relief="flat", bd=0, bg="white")
        url_entry.pack(side="left", fill="x", expand=True, padx=6)

        store_button_frame = tk.Frame(outer, bg=WINDOW_BG)
        store_button_frame.pack(side="bottom", fill="x", padx=12, pady=6)
        for column in range(3):
            store_button_frame.columnconfigure(column, weight=1)

        content = scrolledtext.ScrolledText(
            outer, wrap="word", font=MONO_FONT,
            bg="white", fg=TEXT, relief="flat", bd=0
        )
        content.pack(fill="both", expand=True, padx=12, pady=(0, 12))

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
                "  apps          →  Download extra programs\n"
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
                request = Request(raw, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"})
                with urlopen(request, timeout=8) as response:
                    html = response.read().decode("utf-8", errors="replace")
                parser = TextExtractor()
                parser.feed(html)
                text = parser.get_text()
                if len(text) > 15000:
                    text = text[:15000] + "\n\n… (page truncated)"
                set_content(f"URL: {raw}\n{'=' * 60}\n\n{text}")
            except Exception as e:
                set_content(f"Could not load page.\n\nError: {e}\n\nTry another URL or visit the special page:  apps")

        def show_app_store():
            lines = [
                "App Store / Downloads",
                "=" * 50,
                "",
                "Click an app below to download & install it.",
                "Installed apps appear on the desktop, Launchpad and Dock.",
                "",
            ]
            for key, info in downloadable_apps.items():
                status = "✓ INSTALLED" if key in installed_extra else "Click to install"
                lines.append(f"  {info['symbol']}  {info['name']}")
                lines.append(f"      {info['desc']}")
                lines.append(f"      Status: {status}")
                lines.append("")

            set_content("\n".join(lines))

            for child in list(store_button_frame.children.values()):
                child.destroy()

            def install(key):
                if key in installed_extra:
                    messagebox.showinfo("Already installed", f"{downloadable_apps[key]['name']} is already installed.")
                    return
                installed_extra.add(key)
                messagebox.showinfo("Download complete", f"{downloadable_apps[key]['name']} has been installed!\n\nIt now appears on the desktop, Launchpad and Dock.")
                refresh_desktop_icons()
                refresh_dock()
                show_app_store()

            for index, (key, info) in enumerate(downloadable_apps.items()):
                state = "disabled" if key in installed_extra else "normal"
                classic_button(
                    store_button_frame,
                    f"Install {info['name']}",
                    lambda k=key: install(k),
                    state=state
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

    def get_app_list():
        core = [
            ("💻", "My Computer", open_my_computer),
            ("📝", "Notepad", open_notepad),
            ("🧮", "Calculator", open_calculator),
            ("🎨", "Paint", open_paint),
            ("⌘", "Terminal", open_terminal),
            ("🧭", "Safari", open_chrome),
            ("💣", "Minesweeper", open_minesweeper),
            ("⭕", "Tic-Tac-Toe", open_tic_tac_toe),
            ("🔢", "Guessing Game", open_guessing_game),
            ("ℹ️", "About This Mac", open_about),
        ]
        extra = []
        for key in sorted(installed_extra):
            info = downloadable_apps[key]
            extra.append((info["symbol"], info["name"], info["func"]))
        return core + extra

    def refresh_desktop_icons():
        desktop.delete("icon")
        icon_items.clear()
        max_rows = max(1, (root.winfo_screenheight() - 160) // 90)
        for row, (symbol, label, command) in enumerate(get_app_list()):
            column = row // max_rows
            line = row % max_rows
            x = root.winfo_screenwidth() - 90 - column * 120
            y = 50 + line * 90
            tag = f"icon{row}"

            desktop.create_text(x + 1, y + 1, text=symbol, fill="#000000", font=("Apple Color Emoji", 22), tags=("icon", tag))
            desktop.create_text(x, y, text=symbol, fill="white", font=("Apple Color Emoji", 22), tags=("icon", tag))
            desktop.create_text(x + 1, y + 31, text=label, fill="#000000", font=("SF Pro Text", 9, "bold"), justify="center", width=110, tags=("icon", tag))
            desktop.create_text(x, y + 30, text=label, fill="white", font=("SF Pro Text", 9, "bold"), justify="center", width=110, tags=("icon", tag))
            desktop.tag_bind(tag, "<Button-1>", lambda e, c=command: c())
            icon_items.append(tag)

    def open_from_launchpad(command):
        nonlocal launchpad
        if launchpad and launchpad.winfo_exists():
            launchpad.destroy()
            launchpad = None
        command()

    def toggle_launchpad():
        nonlocal launchpad
        if launchpad and launchpad.winfo_exists():
            launchpad.destroy()
            launchpad = None
            return

        launchpad = tk.Toplevel(root)
        launchpad.overrideredirect(True)
        launchpad.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
        launchpad.configure(bg="#1C1C1E")

        header = tk.Frame(launchpad, bg="#1C1C1E")
        header.pack(fill="x", padx=30, pady=24)
        tk.Label(header, text="Launchpad", bg="#1C1C1E", fg="white", font=("SF Pro Display", 24, "bold")).pack(side="left")
        classic_button(header, "Close", toggle_launchpad).pack(side="right")

        grid = tk.Frame(launchpad, bg="#1C1C1E")
        grid.pack(padx=30, pady=20)

        for index, (symbol, label, command) in enumerate(get_app_list()):
            button = tk.Button(
                grid, text=f"{symbol}\n{label}", command=lambda c=command: open_from_launchpad(c),
                bg="#2C2C2E", fg="white", activebackground="#3A3A3C",
                activeforeground="white", relief="flat", bd=0,
                font=("SF Pro Text", 11), width=12, height=4, wraplength=110
            )
            button.grid(row=index // 6, column=index % 6, padx=16, pady=16)

        launchpad.bind("<Escape>", lambda e: toggle_launchpad())
        launchpad.focus_set()
        launchpad.lift()

    def refresh_dock():
        for child in dock_inner.winfo_children():
            child.destroy()
        for symbol, label, command in get_app_list():
            button = tk.Button(
                dock_inner, text=symbol, command=command,
                bg="#E8E8ED", fg=TEXT, font=("Apple Color Emoji", 20),
                relief="flat", bd=0, activebackground="white",
                width=3, height=2
            )
            button.pack(side="left", padx=3, pady=8)

        tk.Frame(dock_inner, bg="#AEAEB2", width=2).pack(side="left", fill="y", padx=8, pady=10)
        tk.Button(
            dock_inner, text="🗑", bg="#E8E8ED", relief="flat", bd=0,
            activebackground="white", font=("Apple Color Emoji", 20),
            width=3, height=2,
            command=lambda: messagebox.showinfo("Trash", "Trash is empty.")
        ).pack(side="left", padx=3, pady=8)

    apple_menu = tk.Menu(menubar, tearoff=0, bg=WINDOW_BG, fg=TEXT)
    apple_menu.add_command(label="About This Mac", command=open_about)
    apple_menu.add_command(label="Launchpad", command=toggle_launchpad)
    apple_menu.add_separator()
    apple_menu.add_command(label="Shut Down…", command=root.destroy)

    def show_apple_menu():
        apple_menu.tk_popup(apple_button.winfo_rootx(), apple_button.winfo_rooty() + apple_button.winfo_height())
        apple_menu.grab_release()

    apple_button = tk.Button(
        menubar, text="", bg=WINDOW_BG, fg=TEXT, relief="flat", bd=0,
        activebackground=BUTTON_ACTIVE, font=("SF Pro Text", 14),
        command=show_apple_menu, width=3
    )
    apple_button.pack(side="left", padx=8, pady=2)

    for label in ("Finder", "File", "Edit", "View", "Window", "Help"):
        tk.Label(menubar, text=label, bg=WINDOW_BG, fg=TEXT, font=FONT).pack(side="left", padx=8)

    launchpad_button = tk.Button(
        menubar, text="▦", bg=WINDOW_BG, fg=TEXT, relief="flat", bd=0,
        activebackground=BUTTON_ACTIVE, font=("SF Pro Text", 12),
        command=toggle_launchpad, width=3
    )
    launchpad_button.pack(side="right", padx=6, pady=2)

    clock = tk.Label(menubar, bg=WINDOW_BG, fg=TEXT, font=("SF Pro Text", 10, "bold"))
    clock.pack(side="right", padx=12)

    def update_clock():
        clock.config(text=strftime("%a %b %d  %I:%M %p"))
        root.after(1000, update_clock)

    refresh_desktop_icons()
    refresh_dock()
    draw_wallpaper()
    update_clock()
    root.after(200, draw_wallpaper)
    root.after(200, refresh_desktop_icons)


def show_login():
    login = tk.Tk()
    login.title("macOS")
    login.geometry("420x280")
    login.resizable(False, False)
    login.configure(bg="#1C1C1E")

    login.update_idletasks()
    x = (login.winfo_screenwidth() // 2) - 210
    y = (login.winfo_screenheight() // 2) - 140
    login.geometry(f"+{x}+{y}")

    content = tk.Frame(login, bg="#1C1C1E")
    content.pack(fill="both", expand=True, padx=40, pady=30)

    tk.Label(content, text="👤", bg="#1C1C1E", font=("Apple Color Emoji", 36)).pack(pady=(0, 8))
    tk.Label(content, text="user", bg="#1C1C1E", fg="white", font=("SF Pro Display", 18, "bold")).pack(pady=(0, 20))

    password_entry = tk.Entry(content, show="*", font=("SF Pro Text", 14), relief="flat", bd=0, width=24, bg="white", fg=TEXT)
    password_entry.pack(pady=(0, 12))
    password_entry.focus_set()

    status = tk.Label(content, text="", bg="#1C1C1E", fg="#FF6B61", font=FONT)
    status.pack()

    def attempt_login(event=None):
        if password_entry.get() == PASSWORD:
            login.destroy()
            root = tk.Tk()
            start_desktop(root)
            root.mainloop()
        else:
            status.config(text="Incorrect password. Try again.")
            password_entry.delete(0, "end")
            password_entry.focus_set()

    button_frame = tk.Frame(content, bg="#1C1C1E")
    button_frame.pack(pady=(12, 0))

    classic_button(button_frame, "Log In", attempt_login, width=12).pack(side="left", padx=6)
    classic_button(button_frame, "Cancel", login.destroy, width=12).pack(side="left", padx=6)

    password_entry.bind("<Return>", attempt_login)
    login.mainloop()


if __name__ == "__main__":
    show_login()
