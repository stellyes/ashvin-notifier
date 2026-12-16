import ctypes	# vile. absolutely disgusting library. anti-pythonic. borderline hate speech.
import json
import os
import sys
import threading
import time
import tkinter as tk
import webbrowser
from ctypes import wintypes
from tkinter import messagebox, simpledialog, ttk
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import pystray
import requests
from PIL import Image, ImageDraw, ImageTk

HERE = Path(__file__).parent # directory containing this script or bundled assets
FROZEN = getattr(sys, "frozen", False)
DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "Ashvin Notifier" if FROZEN else HERE
NAMES_FILE = DATA_DIR / "names.json"
NOTES_FILE = DATA_DIR / "notifications.json"
MAX_NOTES = 200  # shortcut: oldest notifications are dropped past this, raise it if people need a longer history
RED = "#d92d20"
API = "https://app.ashvin.ai/api/v1"
POLL_SECONDS = 300  # docs ask for polling intervals of 5 minutes or longer
APP_USER_MODEL_ID = "Ashvin.Notifier"


def set_app_user_model_id():
    """Set the application user model ID for Windows taskbar integration."""
    set_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID # wtf kind of API is this setcurrentprocessexplicitappusermodelID be so fkn fr 
    set_id.argtypes = [ctypes.c_wchar_p]
    set_id.restype = ctypes.c_long
    result = set_id(APP_USER_MODEL_ID)
    if result < 0:
        raise OSError(f"Could not set the app identity (HRESULT 0x{result & 0xFFFFFFFF:08X})")


def load_env():
    """Get the deets from the .env file."""
    env = {}
    for line in (DATA_DIR / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def setup_credentials():
    """Prompt for credentials on the first launch of the installed app."""
    env_file = DATA_DIR / ".env"
    if env_file.exists():
        return True

    root = tk.Tk()
    root.withdraw()
    try:
        values = []
        for label, secret in (("API key", True), ("organization ID", False)):
            while True:
                value = simpledialog.askstring(
                    "Ashvin Notifier setup",
                    f"Enter your {label}. Contact your administrator if you need it.",
                    show="*" if secret else None, parent=root,
                )
                if value is None:
                    return False
                value = value.strip()
                if value and not any(c in value for c in "\r\n") and value[0] not in "'\"" and value[-1] not in "'\"":
                    values.append(value)
                    break
                messagebox.showerror("Invalid value", f"Enter a valid {label}.", parent=root)

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with env_file.open("x", encoding="utf-8", newline="\n") as file:
            file.write(f"employee_key={values[0]}\norg_id={values[1]}\n")
        return True
    finally:
        root.destroy()


def load_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2))


def key(first, last):
    return (first.strip().lower(), last.strip().lower())


def matches(doc, names):
    """Monitored (first, last) names that appear among the document's matched patients."""
    wanted = {key(f, l): (f, l) for f, l in names}
    found = {key(p.get("first_name") or "", p.get("last_name") or "") for p in doc.get("patients") or []}
    return [wanted[k] for k in wanted if k in found]


def new_notifications(hits, notes):
    """Notification entries for (doc_id, first, last, created_at) hits not already in notes, oldest first."""
    known = {(n["doc_id"], *key(n["first"], n["last"])) for n in notes}
    return [{"doc_id": d, "first": f, "last": l, "received": c, "read": False}
            for d, f, l, c in sorted(hits, key=lambda h: h[3]) if (d, *key(f, l)) not in known]


def fmt_time(ts):
    """Convert UTC to machine's local timezone"""
    try:
        received = datetime.fromisoformat(ts)
        if received.tzinfo is None:
            received = received.replace(tzinfo=timezone.utc)
        return received.astimezone().strftime("%b %d, %I:%M %p")
    except ValueError:
        return ts


def with_dot(img, size):
    """Copy of img with a red badge dot in its top-right corner; size is the dot diameter in pixels."""
    img = img.copy()
    ImageDraw.Draw(img).ellipse((img.width - size, 0, img.width - 1, size - 1), fill=RED)
    return img


def fetch_recent_docs(api_key, org_id):
    """Documents created in the last 24h. Patient matching happens after receipt, so re-scan the window each poll."""
    since = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    docs, page = [], 1
    while True:
        r = requests.get(
            f"{API}/organization/{org_id}/document",
            headers={"Authorization": f"ApiKey {api_key}"},
            params={"query": f"created_at__ge__{since}", "include_child_files": "true",
                    "sort": "created_at", "order": "desc", "page_size": 100, "page_number": page},
            timeout=30,
        )
        r.raise_for_status()
        body = r.json()
        docs += body["results"]
        if page >= body["pagination"]["num_pages"]:
            return docs
        page += 1


class App:
    def __init__(self):
        set_app_user_model_id()                                         # so that "Python" isn't the displayed app name lol
        env = load_env()                                                # dot env
        self.api_key = env.get("employee_key") or env["manager_key"]    # prefer employee key if available
        self.org_id = env["org_id"]                                     # organization ID 
        self.names = [tuple(n) for n in load_json(NAMES_FILE, [])]      # list of monitored patients
        self.notes = load_json(NOTES_FILE, [])  # newest first          # list of recent notifications
        self.first_poll = True                                          # forces ashvin check on startup

        self.root = tk.Tk()                                                                     # top-level window for the app
        self.root.overrideredirect(True)                                                        # borderless flyout, no taskbar button
        self.root.attributes("-topmost", True)                                                  # keep window above all others, like windows flyouts
        self.root.withdraw()                                                                    # start hidden until explicitly shown 
        self.hidden_at = 0.0                                                                    # timestamp of when the window was last hidden
        self.build_window()                                                                     # construct the main window UI 
        self.root.bind("<FocusOut>", lambda e: self.root.after(10, self.hide_if_unfocused))     # one liner - hide window if it loses focus
        self.root.bind("<Escape>", lambda e: self.hide())                                       # one liner - hide window on escape key press

        self.icon_plain = Image.open(HERE / "ashvin.png").convert("RGBA")                       # tray icon loader
        self.icon_dot = with_dot(self.icon_plain, self.icon_plain.width * 2 // 5)               # tray icon with notification dot redrawn
        self.icon = pystray.Icon("ashvin", self.icon_plain, "Ashvin Notifier", pystray.Menu(    
            pystray.MenuItem("Open", lambda: self.root.after(0, self.toggle), default=True),  
            pystray.MenuItem("Quit", lambda: self.root.after(0, self.quit)),
        ))
        self.refresh_notes()

    def build_window(self):
        # Ashvin brand color/style palette, sampled from ashvin.ai
        colors = {
            "teal": "#0a4e5d",
            "teal_dark": "#083f4b",
            "teal_disabled": "#415257",
            "mist": "#e9f1f4",
            "ink": "#101828",
            "muted": "#606873",
            "line": "#cbd5e1"
        }

        font, bold = ("Segoe UI", 10), ("Segoe UI Semibold", 10) # slop ahh font tbh
        self.root.configure(bg="white")

        # Windows style config. 
        st = ttk.Style(self.root)
        st.theme_use("clam")  # the native "vista" theme ignores custom colors
        st.configure(".", background="white", foreground=colors["ink"], font=font)
        st.configure("Title.TLabel", font=("Segoe UI Semibold", 12))
        st.configure("Brand.TLabel", foreground="#638e98", font=("Segoe UI", 14))
        st.configure("BrandSuffix.TLabel", foreground=colors["muted"], font=("Segoe UI", 14))
        st.configure("Muted.TLabel", foreground=colors["muted"], font=("Segoe UI", 9))

        # Entry field styling
        st.configure("TEntry", fieldbackground="white", bordercolor=colors["line"], lightcolor=colors["line"], darkcolor=colors["line"], padding=6)
        st.map("TEntry", bordercolor=[("focus", colors["teal"])], lightcolor=[("focus", colors["teal"])], darkcolor=[("focus", colors["teal"])])

        # Button styling
        st.configure("TButton", background="white", foreground=colors["teal"], bordercolor=colors["teal"], lightcolor="white",
                     darkcolor="white", focuscolor=colors["teal"], font=bold, padding=(12, 5))
        st.map("TButton", background=[("active", colors["mist"])], lightcolor=[("active", colors["mist"])], darkcolor=[("active", colors["mist"])])
        st.configure("Accent.TButton", background=colors["teal"], foreground="white", lightcolor=colors["teal"], darkcolor=colors["teal"], focuscolor="white")
        active_teal = ("active", colors["teal_dark"])
        st.map("Accent.TButton", background=[active_teal], lightcolor=[active_teal], darkcolor=[active_teal])
        st.configure("Open.Accent.TButton", foreground=colors["mist"], focuscolor=colors["mist"])
        disabled_teal = ("disabled", colors["teal_disabled"])
        open_fill = [disabled_teal, active_teal]
        st.map("Open.Accent.TButton", background=open_fill, lightcolor=open_fill, darkcolor=open_fill,
               bordercolor=[disabled_teal], foreground=[("disabled", colors["line"])])

        # Treeview styling
        st.configure("Treeview", background=colors["mist"], fieldbackground=colors["mist"], foreground=colors["ink"], bordercolor=colors["mist"],
                     lightcolor=colors["mist"], darkcolor=colors["mist"], rowheight=26, font=font)
        st.map("Treeview", background=[("selected", colors["teal"])], foreground=[("selected", "white")])
        st.configure("Treeview.Heading", background="white", foreground=colors["muted"], bordercolor="white",
                     lightcolor="white", darkcolor="white", relief="flat", font=("Segoe UI", 9))
        st.map("Treeview.Heading", background=[("active", "white")])

        # Notebook styling
        st.configure("TNotebook", background="white", bordercolor=colors["line"], lightcolor="white", darkcolor="white",
                     tabmargins=(0, 0, 0, 0))
        st.configure("TNotebook.Tab", background="white", foreground=colors["muted"], bordercolor=colors["line"], lightcolor="white",
                     darkcolor="white", focuscolor="white", font=bold,
                     width=13, anchor="center", padding=(22, 5, 12, 5))  # fixed width; extra left pad offsets the 10px dot image
        st.map("TNotebook.Tab", background=[("selected", colors["mist"])], foreground=[("selected", colors["teal"])],
               lightcolor=[("selected", colors["mist"])], expand=[("selected", (0, 0, 0, 0))],
               padding=[("selected", (22, 5, 12, 5))])  # clam shrinks the selected tab's padding by default

        # Main frame for the application content
        frame = ttk.Frame(self.root, padding=14)
        frame.pack(fill="both", expand=True)
        pad = {"padx": 4, "pady": 4}
        
        # we fucking love LANCZOS 
        self.logo = ImageTk.PhotoImage(Image.open(HERE / "ashvin.png").convert("RGBA").resize((26, 26), Image.LANCZOS)) 
        
        brand = ttk.Frame(frame)
        brand.grid(row=0, column=0, sticky="w", **pad)
        ttk.Label(brand, image=self.logo, text=" ashvin", compound="left", style="Brand.TLabel").pack(side="left")
        ttk.Label(brand, text="notifier", style="BrandSuffix.TLabel").pack(side="left")
        self.tabs = ttk.Notebook(frame)
        self.tabs.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

        names = ttk.Frame(self.tabs, padding=8)
        # Tab badge: dot drawn at the top of a small image so it sits at the label's top-right.
        # Both tabs carry a same-size image so they match in height.
        self.tab_dot = ImageTk.PhotoImage(with_dot(Image.new("RGBA", (10, 20)), 8))
        self.tab_blank = ImageTk.PhotoImage(Image.new("RGBA", (10, 20)))
        self.tabs.add(names, text="Names", image=self.tab_blank, compound="right")
        self.tree = ttk.Treeview(names, show="tree", height=7)
        self.tree.grid(row=0, column=0, columnspan=2, sticky="ew", **pad)
        ttk.Button(names, text="Remove", command=self.remove_name).grid(row=0, column=2, sticky="new", **pad)
        ttk.Label(names, text="First name", style="Muted.TLabel").grid(row=1, column=0, sticky="w", padx=4, pady=(8, 0))
        ttk.Label(names, text="Last name", style="Muted.TLabel").grid(row=1, column=1, sticky="w", padx=4, pady=(8, 0))
        self.first = ttk.Entry(names, width=18, font=font)
        self.last = ttk.Entry(names, width=18, font=font)
        self.first.grid(row=2, column=0, **pad)
        self.last.grid(row=2, column=1, **pad)
        ttk.Button(names, text="Add", style="Accent.TButton", command=self.add_name).grid(row=2, column=2, sticky="ew", **pad)
        self.last.bind("<Return>", lambda e: self.add_name())

        # Notifications tab for displaying patient notifications
        notes = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(notes, text="Notifications", image=self.tab_blank, compound="right")
        self.notes_tree = ttk.Treeview(notes, columns=("patient", "received"), show="headings", height=8)
        self.notes_tree.heading("patient", text="Patient", anchor="w")
        self.notes_tree.heading("received", text="Received", anchor="w")
        self.notes_tree.column("patient", width=170)
        self.notes_tree.column("received", width=140)
        self.notes_tree.tag_configure("unread", font=bold)
        self.notes_tree.tag_configure("read", foreground=colors["muted"])
        self.notes_tree.grid(row=0, column=0, rowspan=3, sticky="nsew", **pad)
        notes.rowconfigure(2, weight=1)  # keep buttons at the top
        self.notes_tree.bind("<Double-1>", self.open_notification)
        ttk.Button(notes, text="Mark read", command=lambda: self.mark_read(self.notes_tree.selection())).grid(
            row=0, column=1, sticky="new", **pad)
        ttk.Button(notes, text="Mark all read", command=lambda: self.mark_read(self.notes_tree.get_children())).grid(
            row=1, column=1, sticky="new", **pad)
        self.open_document_button = ttk.Button(notes, text="Open document", style="Open.Accent.TButton",
                                              command=self.open_notification, state="disabled")
        self.open_document_button.grid(row=2, column=1, sticky="new", **pad)
        self.notes_tree.bind("<<TreeviewSelect>>", self.update_open_document_button)

        # Status bar at the bottom of the main frame
        self.status = ttk.Label(frame, text="Waiting for first check…", style="Muted.TLabel")
        self.status.grid(row=2, column=0, sticky="w", padx=4, pady=(8, 0))
        self.refresh_list()

    def refresh_list(self):
        """ Repopulates name list on Ashvin refresh""" 
        self.tree.delete(*self.tree.get_children())
        for i, (f, l) in enumerate(self.names):
            self.tree.insert("", "end", iid=str(i), text=f"{f} {l}")

    def add_name(self):
        """ Adds a new name to the list if it doesn't already exist """
        f, l = self.first.get().strip(), self.last.get().strip()
        if not f or not l or key(f, l) in {key(*n) for n in self.names}:
            return
        self.names.append((f, l))
        save_json(NAMES_FILE, self.names)
        self.refresh_list()
        self.first.delete(0, tk.END)
        self.last.delete(0, tk.END)
        self.first.focus_set()

    def remove_name(self):
        """ Removes the selected name from the list """
        for i in sorted((int(iid) for iid in self.tree.selection()), reverse=True):
            del self.names[i]
        save_json(NAMES_FILE, self.names)
        self.refresh_list()

    def refresh_notes(self):
        """ Repopulates the notification list on Ashvin refresh """
        self.notes_tree.delete(*self.notes_tree.get_children())
        for i, n in enumerate(self.notes):
            self.notes_tree.insert("", "end", iid=str(i), values=(f'{n["first"]} {n["last"]}', fmt_time(n["received"])),
                                   tags=("read" if n["read"] else "unread",))
        unread = any(not n["read"] for n in self.notes)
        self.tabs.tab(1, image=self.tab_dot if unread else self.tab_blank)
        self.icon.icon = self.icon_dot if unread else self.icon_plain

    def mark_read(self, iids):
        """ Marks the selected notifications as read """
        for iid in iids:
            self.notes[int(iid)]["read"] = True
        save_json(NOTES_FILE, self.notes)
        self.refresh_notes()

    def update_open_document_button(self, event=None):
        self.open_document_button.state(["!disabled"] if len(self.notes_tree.selection()) == 1 else ["disabled"])

    def open_notification(self, event=None):
        """ Opens the selected notification in the default web browser and marks it as read """

        # production safety check here. someone WILL find a way to do this.  
        if event is None:
            selected = self.notes_tree.selection()
            if len(selected) != 1:
                return
            iid = selected[0]
        else:
            iid = self.notes_tree.identify_row(event.y)
            if not iid:
                return

        # Build URL from the document ID and organization ID
        doc_id = self.notes[int(iid)]["doc_id"]
        url = (f"https://app.ashvin.ai/app/organizations/{quote(self.org_id, safe='')}"
               f"/files/{quote(doc_id, safe='')}")
        self.mark_read((iid,))
        try:
            opened = webbrowser.open(url)
        except (OSError, webbrowser.Error) as exc:
            messagebox.showerror("Could not open fax", str(exc), parent=self.root)
            return
        if not opened:
            messagebox.showerror("Could not open fax", "Could not open the default browser.", parent=self.root)

    def on_hits(self, hits):
        """Saves JSON data for new notifications, triggers notifications for new items"""
        new = new_notifications(hits, self.notes)
        if new:
            self.notes = (new[::-1] + self.notes)[:MAX_NOTES]
            save_json(NOTES_FILE, self.notes)
            self.refresh_notes()
            # The first check after launch only fills the tab, so a restart doesn't fire a burst of toasts.
            if not self.first_poll:
                for f, l in dict.fromkeys((n["first"], n["last"]) for n in new):
                    self.icon.notify(f'Processing new documents for "{f} {l}"', "Incoming Fax")
        self.first_poll = False

    def toggle(self):
        """ Toggles the visibility of the main window, either through click-away action or clicking tray icon """
        if self.root.winfo_viewable():
            self.hide()
        # Clicking the tray icon first steals focus (hiding the flyout); don't reopen it on that same click.
        elif time.monotonic() - self.hidden_at > 0.5:
            self.show()

    def show(self):
        """ Displays the main window and positions it above the system tray """

        # Get the work area of the primary display (excluding taskbar)
        work = wintypes.RECT()  
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(work), 0)  # SPI_GETWORKAREA, windows API 
        self.root.update_idletasks()
        w, h = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
        self.root.geometry(f"+{work.right - w - 12}+{work.bottom - h - 12}") # distance from bottom right of screen


        self.root.deiconify() # show the window

        # fine grain styling bs
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())

        # sets border/thin outline DWMWA attributes 33/34
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(ctypes.c_int(0xE1D5CB)), 4)

        self.root.lift()
        self.root.focus_force()

        # opens notifications if one is unread
        if any(not n["read"] for n in self.notes):
            self.tabs.select(1)
        elif self.tabs.index("current") == 0:
            self.first.focus_set()

    def hide(self):
        """ Hides the main window and records the timestamp """
        self.root.withdraw()
        self.hidden_at = time.monotonic()

    def hide_if_unfocused(self):
        """ ...it's the name of the function """
        if self.root.winfo_viewable() and self.root.focus_get() is None:
            self.hide()

    def set_status(self, text):
        """ Refreshes update status """
        self.root.after(0, lambda: self.status.config(text=text))

    def poll_loop(self):
        """ Continuously polls for recent documents and updates the UI every 5 minutes, per Ashvin documentation guidelines """
        while True:
            try:
                hits = {(d["id"], f, l, d.get("created_at") or "") for d in fetch_recent_docs(self.api_key, self.org_id)
                        for f, l in matches(d, list(self.names))}
                self.root.after(0, lambda: self.on_hits(hits))
                self.set_status(f"Last checked {datetime.now():%I:%M %p}")
            except Exception as e:  # keep polling through network/API errors
                self.set_status(f"Check failed: {e}"[:120])
            time.sleep(POLL_SECONDS)

    def quit(self):
        """ Stops the tray icon and destroys the main window """
        self.icon.stop()
        self.root.destroy()

    def run(self):
        """ Runs the tray icon and starts the main event loop """
        self.icon.run_detached()
        threading.Thread(target=self.poll_loop, daemon=True).start()
        self.root.mainloop()


if __name__ == "__main__":
    try:
        if not FROZEN or setup_credentials():
            App().run()
    except (OSError, KeyError, ValueError) as exc:
        messagebox.showerror("Ashvin Notifier could not start", str(exc))
