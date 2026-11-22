import sys
import os
import tkinter as tk
from os import remove
from tkinter import ttk, messagebox, simpledialog, BOTH, LEFT
import sv_ttk
from functools import partial
from pathlib import Path

rootdir = Path(os.path.dirname(os.path.abspath(__file__)))
root = tk.Tk()
root.title("FileMate")
root.geometry("1000x680")
root.minsize(1000, 680)
sv_ttk.set_theme("light")

main_frame = ttk.Frame(root, padding=20)
main_frame.pack(expand=True, fill="both")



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

subframe_left = ttk.Frame(main_frame)
file_listbox = tk.Listbox(subframe_left, font=("Segoe UI", 11))
file_listbox.pack(side="left", expand=True, fill="both")
file_listbox.bind("<Double-Button-1>", lambda: print("Test"))
# file_listbox.bind("<Button-3>", show_context_menu)  # Right-click menu
subframe_left.pack(expand=True, fill=BOTH, side=LEFT)

subframe_center = ttk.Frame(main_frame)
button_frame = ttk.Frame(subframe_center)
button_frame.place(relx=0.5, rely=0.5, anchor="center")

add_button = ttk.Button(
    button_frame, text="Add", command=lambda: transfer_file(file_listbox, selected_listbox)
)
add_button.pack(pady=10)

remove_button = ttk.Button(
    button_frame, text="Remove", command=lambda: remove_selected_item(selected_listbox)
)
remove_button.pack(pady=10)

subframe_center.pack(expand=True, fill=BOTH, side=LEFT)
subframe_left = ttk.Frame(main_frame)
selected_listbox = tk.Listbox(subframe_left, font=("Segoe UI", 11))
selected_listbox.pack(side="left", expand=True, fill="both")
subframe_left.pack(expand=True, fill=BOTH, side=LEFT)

for el in rootdir.iterdir():
    file_listbox.insert(tk.END, el)



# =========================
# Run App
# =========================
root.mainloop()
