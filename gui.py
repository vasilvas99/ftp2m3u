import sys
import os
import tkinter as tk
from os import remove
from tkinter import ttk, messagebox, simpledialog, BOTH, TOP, LEFT, filedialog
import sv_ttk
from functools import partial
from pathlib import Path

rootdir = Path(os.path.dirname(os.path.abspath(__file__)))
root = tk.Tk()
root.title("ftp2m3u")
root.geometry("1920x1080")
root.minsize(1000, 680)
sv_ttk.set_theme("light")

main_frame = ttk.Frame(root, padding=20)
main_frame.pack(expand=True, fill="both")

windowing_system = root.tk.call("tk", "windowingsystem")
RIGHT_CLICK_BUTTON = "<Button-2>" if windowing_system == "aqua" else "<Button-3>"
CURRENT_DIR = rootdir


def transfer_file(source_listbox: tk.Listbox, target_listbox: tk.Listbox):
    try:
        current_selected = source_listbox.selection_get()
    except tk.TclError:
        messagebox.showinfo("Info", "No item selected to add.")
        return

    target_listbox.insert(tk.END, current_selected)


def remove_selected_item(listbox: tk.Listbox):
    selected_indices = listbox.curselection()
    if not selected_indices:
        messagebox.showinfo("Info", "No item selected to remove.")
        return

    for index in reversed(selected_indices):
        listbox.delete(index)


def clear_listbox(listbox: tk.Listbox):
    listbox.delete(0, tk.END)


def update_listbox_from_dir(listbox: tk.Listbox, path: Path):
    global CURRENT_DIR
    if not path.is_dir():
        return

    clear_listbox(listbox)
    CURRENT_DIR = path
    for path in path.iterdir():
        path_type = "📁" if path.is_dir() else "📄"
        listbox.insert(tk.END, f"{path_type} {path}")


def open_current_folder(listbox: tk.Listbox):
    current_selected = Path(listbox.selection_get()[2:])

    if not current_selected.is_dir():
        return

    update_listbox_from_dir(listbox, current_selected)


def go_up_dir(listbox: tk.Listbox):
    update_listbox_from_dir(listbox, CURRENT_DIR.parent)


def delete_selected_item(listbox: tk.Listbox):
    selected_indices = listbox.curselection()
    if not selected_indices:
        return
    for index in reversed(selected_indices):
        listbox.delete(index)


def connect_ftp(*args, **kwargs):
    pass


def make_m3u_list(listbox: tk.Listbox):
    f = filedialog.asksaveasfile(
        mode="w",
        defaultextension=".m3u",
        filetypes=[("M3U Playlist", "*.m3u")],
        title="Save the playlist as",
    )
    if f is None:
        return
    try:
        f.write("Kur")
    finally:
        f.close()

# the ftp connection header
top_frame = ttk.Frame(main_frame)
top_frame.pack(side=TOP, fill="x", padx=10, pady=10)

ttk.Label(top_frame, text="Host:").pack(side=LEFT, padx=5)
host_entry = ttk.Entry(top_frame)
host_entry.pack(side=LEFT, padx=5)

ttk.Label(top_frame, text="Username:").pack(side=LEFT, padx=5)
username_entry = ttk.Entry(top_frame)
username_entry.pack(side=LEFT, padx=5)

ttk.Label(top_frame, text="Password:").pack(side=LEFT, padx=5)
password_entry = ttk.Entry(top_frame, show="*")
password_entry.pack(side=LEFT, padx=5)

connect_button = ttk.Button(
    top_frame,
    text="Connect",
    command=lambda: connect_ftp(
        host_entry.get(), username_entry.get(), password_entry.get()
    ),
)
connect_button.pack(side=LEFT, padx=10)

# this is the fancy selector frame
content_frame = ttk.Frame(main_frame)
content_frame.pack(side=TOP, expand=True, fill=BOTH)
subframe_left = ttk.Frame(content_frame)
go_up_dir_button = ttk.Button(
    subframe_left, text="Go up a directory", command=lambda: go_up_dir(file_listbox)
)
go_up_dir_button.pack(pady=10, fill=BOTH)
file_listbox = tk.Listbox(subframe_left, font=("Segoe UI", 11))
file_listbox.pack(side="left", expand=True, fill="both")
file_listbox.bind("<Double-Button-1>", lambda e: open_current_folder(file_listbox))
file_listbox.bind(RIGHT_CLICK_BUTTON, lambda e: go_up_dir(file_listbox))
subframe_left.pack(expand=True, fill=BOTH, side=LEFT)

subframe_center = ttk.Frame(content_frame)
button_frame = ttk.Frame(subframe_center)
button_frame.place(relx=0.5, rely=0.5, relwidth=0.8, relheight=0.2, anchor="center")
add_button = ttk.Button(
    button_frame,
    text="Add",
    command=lambda: transfer_file(file_listbox, selected_listbox),
)
add_button.pack(pady=10, expand=True, fill=BOTH)
remove_button = ttk.Button(
    button_frame, text="Remove", command=lambda: remove_selected_item(selected_listbox)
)
remove_button.pack(pady=10, expand=True, fill=BOTH)
make_m3u_button = ttk.Button(
    button_frame,
    text="Make m3u playlist",
    command=lambda: make_m3u_list(selected_listbox),
)
make_m3u_button.pack(pady=10, expand=True, fill=BOTH)
subframe_center.pack(expand=True, fill=BOTH, side=LEFT)


subframe_right = ttk.Frame(content_frame)
selected_listbox = tk.Listbox(subframe_right, font=("Segoe UI", 11))
offset = go_up_dir_button.winfo_reqheight() + 20
selected_listbox.pack(side=LEFT, expand=True, fill=BOTH, pady=(offset, 0))
subframe_right.pack(expand=True, fill=BOTH, side=LEFT)

# keyboard shortcuts
file_listbox.bind("<space>", lambda e: transfer_file(file_listbox, selected_listbox))
file_listbox.bind("<Return>", lambda e: open_current_folder(file_listbox))
file_listbox.bind("<Escape>", lambda e: go_up_dir(file_listbox))
selected_listbox.bind("<BackSpace>", lambda e: delete_selected_item(selected_listbox))

update_listbox_from_dir(file_listbox, CURRENT_DIR)


# =========================
# Run App
# =========================
root.mainloop()
