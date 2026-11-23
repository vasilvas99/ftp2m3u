import tkinter as tk
from tkinter import BOTH, LEFT, TOP, TclError, filedialog, messagebox, ttk
from urllib.parse import quote

import fsspec
import sv_ttk
from fsspec.implementations.ftp import FTPFileSystem
from pymediainfo import MediaInfo

root = tk.Tk()
root.title("ftp2m3u")
root.geometry("1920x1080")
root.minsize(1000, 680)
sv_ttk.set_theme("light")

main_frame = ttk.Frame(root, padding=20)
main_frame.pack(expand=True, fill="both")

windowing_system = root.tk.call("tk", "windowingsystem")
RIGHT_CLICK_BUTTON = "<Button-2>" if windowing_system == "aqua" else "<Button-3>"
CURRENT_DIR = "/"
FTP: FTPFileSystem | None = None
FTP_HOST: str | None = None
FTP_PORT: int | None = None
FTP_USER: str | None = None
FTP_PASS: str | None = None


def transfer_file(source_listbox: tk.Listbox, target_listbox: tk.Listbox):
    try:
        current_selected = source_listbox.selection_get()
    except tk.TclError:
        messagebox.showinfo("Info", "No item selected to add.")
        return

    selected_cleaned = current_selected[2:]
    if not FTP.isfile(selected_cleaned):
        messagebox.showerror("Error", "Only files can be added to playlist")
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


def update_listbox_from_dir(listbox: tk.Listbox, path: str):
    global CURRENT_DIR

    if FTP is None:
        messagebox.showerror("Error", "FTP not connected")
        return

    if not FTP.isdir(path):
        return

    clear_listbox(listbox)
    CURRENT_DIR = path
    for dir_entry in FTP.listdir(path):
        p = dir_entry["name"]
        path_type = "📁" if FTP.isdir(p) else "📄"
        listbox.insert(tk.END, f"{path_type} {p}")


def open_current_folder(listbox: tk.Listbox):
    try:
        current_selected = listbox.selection_get()[2:]
    except TclError:
        messagebox.showinfo("Info", "No item selected to add.")
        return

    if not FTP.isdir(current_selected):
        return

    update_listbox_from_dir(listbox, current_selected)

def open_current_folder_or_add_file(listbox: tk.Listbox, other_listbox: tk.Listbox):
    if FTP is None:
        messagebox.showerror("Error", "FTP not connected")

    current_selected = listbox.selection_get()[2:]
    if FTP.isdir(current_selected):
        open_current_folder(listbox)
    else:
        transfer_file(listbox, other_listbox)

def go_up_dir(listbox: tk.Listbox):
    update_listbox_from_dir(listbox, FTP._parent(CURRENT_DIR))


def delete_selected_item(listbox: tk.Listbox):
    selected_indices = listbox.curselection()
    if not selected_indices:
        return
    for index in reversed(selected_indices):
        listbox.delete(index)


def connect_ftp(listbox, host, port, user, password):
    global FTP
    global FTP_USER
    global FTP_PASS
    global FTP_HOST
    global FTP_PORT
    FTP_HOST = host
    FTP_PORT = port
    FTP_USER = user
    FTP_PASS = password

    try:
        port = int(port)
    except ValueError:
        messagebox.showerror("Error", "Port must be an integer")
        return

    try:
        FTP = fsspec.filesystem(
            "ftp", host=host, port=port, username=user, password=password
        )
    except Exception as e: # noqa BLE001
        messagebox.showerror("Error", f"FTP failed to connect: {e}")
        return
    update_listbox_from_dir(listbox, CURRENT_DIR)

def prep_listbox_entry_for_m3u(entry: str) -> str:
    if FTP is None:
        messagebox.showerror("Error", "FTP not connected")

    entry = entry.removeprefix("/")
    entry = quote(entry)
    url = f"ftp://{FTP_USER}:{FTP_PASS}@{FTP_HOST}:{FTP_PORT}/{entry}"
    return url

def get_metadata_line(path: str) -> str:
    with FTP.open(path, "rb") as f:
        parsed = MediaInfo.parse(f)
        general_track = parsed.general_tracks[0]

        fetched = f.cache.total_requested_bytes

        print(f"File size: {f.size:,} bytes")
        print(f"Fetched: {fetched:,} bytes")
        print(f"Percentage: {fetched / f.size:.2%}")
        print(f"Cache misses: {f.cache.miss_count}")

        return general_track.title or ""

def make_m3u_list(listbox: tk.Listbox):
    raw_paths = []
    for item in listbox.get(0, tk.END):
        raw_paths.append(item[2:])

    file_urls = []
    for item in raw_paths:
        file_urls.append(prep_listbox_entry_for_m3u(item))

    if not file_urls:
        messagebox.showerror("Error", "No URLs to add to a playlist")
        return

    f = filedialog.asksaveasfile(
        mode="w",
        defaultextension=".m3u",
        filetypes=[("M3U Playlist", "*.m3u")],
        title="Save the playlist as",
    )
    if f is None:
        return
    try:
        f.write("#EXTM3U")
        for (raw_path, url) in zip(raw_paths, file_urls):
            # get_metadata_line(raw_path)
            if raw_path.endswith("/"):
                stripped_path = raw_path[:len(raw_path) - 1]
            else:
                stripped_path = raw_path
            split = stripped_path.rsplit("/", 1)
            file_name = split[1]
            f.write(f"#EXTINF:-1,{file_name}\n")
            f.write(url + "\n")
    finally:
        f.close()


# the ftp connection header
top_frame = ttk.Frame(main_frame)
top_frame.pack(side=TOP, fill="x", padx=10, pady=10)

ttk.Label(top_frame, text="Host:").pack(side=LEFT, padx=5)
host_entry = ttk.Entry(top_frame)
host_entry.pack(side=LEFT, padx=5)

tk.Label(top_frame, text="Port:").pack(side=LEFT, padx=5)
port_entry = ttk.Entry(top_frame)
port_entry.pack(side=LEFT, padx=5)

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
        file_listbox,
        host_entry.get(),
        port_entry.get(),
        username_entry.get(),
        password_entry.get(),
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
file_listbox.bind("<Double-Button-1>", lambda e: open_current_folder_or_add_file(file_listbox, selected_listbox))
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


# =========================
# Run App
# =========================
root.mainloop()
