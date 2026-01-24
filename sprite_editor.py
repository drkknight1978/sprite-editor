#!/usr/bin/env python3
"""
Sprite Sheet Editor
A tool for creating and editing sprite sheets with retro ZX Spectrum-style colors
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageDraw, ImageTk
import json
import os


class SpriteEditor:
    """Main sprite sheet editor application"""

    # ZX Spectrum color palette (8 colors)
    COLORS = [
        "#000000",  # Black
        "#0000FF",  # Blue
        "#FF0000",  # Red
        "#FF00FF",  # Magenta
        "#00FF00",  # Green
        "#00FFFF",  # Cyan
        "#FFFF00",  # Yellow
        "#FFFFFF",  # White
    ]

    SPRITE_SIZES = [16, 32, 64]
    MAX_SPRITES_PER_ROW = 10
    FIXED_PIXEL_SCALE = 16  # Fixed scale - pixels stay this size

    def __init__(self, root):
        self.root = root
        self.root.title("Sprite Sheet Editor")

        # State variables
        self.sprite_size = 32
        self.current_color = self.COLORS[7]  # White
        self.sprites = [[]]  # List of rows, each row is a list of sprites
        self.current_row = 0
        self.current_sprite_data = {}  # Dict of (x, y): color
        self.filename = None

        # Drawing state
        self.is_drawing = False
        self.eraser_mode = False

        # Use fixed pixel scale
        self.pixel_scale = self.FIXED_PIXEL_SCALE

        self.setup_ui()
        self.update_window_size()
        self.new_sprite()

    def update_window_size(self):
        """Update window size to fit the fixed-size grid"""
        # Calculate based on fixed grid size
        canvas_size = self.sprite_size * self.pixel_scale
        preview_width = 700  # 675 + some padding for scrollbars
        controls_height = 200
        padding = 100

        window_width = canvas_size + preview_width + padding
        window_height = canvas_size + controls_height + padding

        self.root.geometry(f"{window_width}x{window_height}")

    def setup_ui(self):
        """Set up the user interface"""
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New", command=self.new_file)
        file_menu.add_command(label="Open...", command=self.open_file)
        file_menu.add_separator()
        file_menu.add_command(label="Save", command=self.save_file)
        file_menu.add_command(label="Save As...", command=self.save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)

        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Top section - Paint area and sprite sheet preview
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.BOTH, expand=True)

        # Left side - Paint area with controls
        left_frame = ttk.Frame(top_frame)
        left_frame.pack(side=tk.LEFT, padx=(0, 0))

        # Paint area controls
        controls_frame = ttk.Frame(left_frame)
        controls_frame.pack(fill=tk.X, pady=(0, 0))

        # Sprite size selection
        ttk.Label(controls_frame, text="Sprite Size:").pack(side=tk.LEFT, padx=5)
        self.size_var = tk.IntVar(value=32)
        for size in self.SPRITE_SIZES:
            ttk.Radiobutton(
                controls_frame,
                text=f"{size}x{size}",
                variable=self.size_var,
                value=size,
                command=self.change_sprite_size
            ).pack(side=tk.LEFT, padx=2)

        # Sprite management buttons
        ttk.Separator(controls_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        ttk.Button(controls_frame, text="New Sprite", command=self.new_sprite_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="New Row", command=self.new_row).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="Clear", command=self.clear_current_sprite).pack(side=tk.LEFT, padx=2)

        # Paint canvas
        self.paint_frame = ttk.Frame(left_frame, relief=tk.SUNKEN, borderwidth=2)
        self.paint_frame.pack()

        self.paint_canvas = tk.Canvas(
            self.paint_frame,
            bg="#000000",
            highlightthickness=0
        )
        self.paint_canvas.pack()
        self.paint_canvas.bind("<Button-1>", self.start_paint)
        self.paint_canvas.bind("<B1-Motion>", self.paint_pixel)
        self.paint_canvas.bind("<ButtonRelease-1>", self.stop_paint)

        # Right side - Sprite sheet preview
        right_frame = ttk.Frame(top_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 0))

        ttk.Label(right_frame, text="Sprite Sheet Preview", font=("Arial", 10, "bold")).pack(pady=5)

        preview_container = ttk.Frame(right_frame)
        preview_container.pack(fill=tk.BOTH, expand=True)

        # Add scrollbars
        preview_scroll_y = ttk.Scrollbar(preview_container, orient=tk.VERTICAL)
        preview_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        preview_scroll_x = ttk.Scrollbar(preview_container, orient=tk.HORIZONTAL)
        preview_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        self.preview_canvas = tk.Canvas(
            preview_container,
            bg="#CCCCCC",
            width=675,  # 1.5x the original 450
            yscrollcommand=preview_scroll_y.set,
            xscrollcommand=preview_scroll_x.set,
            highlightthickness=0
        )
        self.preview_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.preview_canvas.bind("<Button-1>", self.select_sprite_from_sheet)

        preview_scroll_y.config(command=self.preview_canvas.yview)
        preview_scroll_x.config(command=self.preview_canvas.xview)

        # Bottom - Color palette
        color_frame = ttk.Frame(main_frame)
        color_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Label(color_frame, text="Colors:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)

        self.color_buttons = []
        for i, color in enumerate(self.COLORS):
            # Create a frame to hold the canvas (color swatch)
            btn_frame = tk.Frame(color_frame, relief=tk.RAISED, borderwidth=3)
            btn_frame.pack(side=tk.LEFT, padx=3, pady=5)

            # Create canvas for color display
            canvas = tk.Canvas(btn_frame, width=60, height=40, highlightthickness=0, bg=color)
            canvas.pack()
            canvas.bind("<Button-1>", lambda e, c=color, idx=i: self.select_color(c, idx))

            self.color_buttons.append(btn_frame)

        # Highlight default color (white)
        self.color_buttons[7].config(relief=tk.SUNKEN, borderwidth=4)
        self.selected_color_index = 7

        # Add eraser button
        ttk.Separator(color_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        eraser_frame = tk.Frame(color_frame, relief=tk.RAISED, borderwidth=3)
        eraser_frame.pack(side=tk.LEFT, padx=3, pady=5)
        eraser_canvas = tk.Canvas(eraser_frame, width=60, height=40, highlightthickness=0, bg="#FFFFFF")
        eraser_canvas.pack()
        # Draw an X to indicate eraser
        eraser_canvas.create_line(10, 10, 50, 30, fill="#FF0000", width=2)
        eraser_canvas.create_line(50, 10, 10, 30, fill="#FF0000", width=2)
        eraser_canvas.bind("<Button-1>", lambda e: self.select_eraser())
        self.eraser_button = eraser_frame

        # Add custom color display and picker button
        self.custom_color_frame = tk.Frame(color_frame, relief=tk.RAISED, borderwidth=3)
        self.custom_color_frame.pack(side=tk.LEFT, padx=3, pady=5)
        self.custom_color_canvas = tk.Canvas(self.custom_color_frame, width=60, height=40, highlightthickness=0, bg="#808080")
        self.custom_color_canvas.pack()
        self.custom_color_canvas.create_text(30, 20, text="?", fill="#FFFFFF", font=("Arial", 20, "bold"))
        self.custom_color_canvas.bind("<Button-1>", lambda e: self.pick_custom_color())

        ttk.Button(color_frame, text="Pick Color...", command=self.pick_custom_color).pack(side=tk.LEFT, padx=5)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def change_sprite_size(self):
        """Handle sprite size change"""
        new_size = self.size_var.get()
        if new_size != self.sprite_size:
            if self.current_sprite_data:
                if not messagebox.askyesno(
                    "Change Size",
                    "Changing sprite size will clear the current sprite. Continue?"
                ):
                    self.size_var.set(self.sprite_size)
                    return
            self.sprite_size = new_size
            self.current_sprite_data = {}
            self.update_window_size()
            self.draw_paint_area()
            self.update_preview()

    def select_color(self, color, index):
        """Select a color from the palette"""
        self.current_color = color
        self.eraser_mode = False
        # Update button states
        for i, btn in enumerate(self.color_buttons):
            if i == index:
                btn.config(relief=tk.SUNKEN, borderwidth=4)
            else:
                btn.config(relief=tk.RAISED, borderwidth=3)
        self.eraser_button.config(relief=tk.RAISED, borderwidth=3)
        self.custom_color_frame.config(relief=tk.RAISED, borderwidth=3)
        self.selected_color_index = index

    def select_eraser(self):
        """Activate eraser mode"""
        self.eraser_mode = True
        # Update button states
        for btn in self.color_buttons:
            btn.config(relief=tk.RAISED, borderwidth=3)
        self.eraser_button.config(relief=tk.SUNKEN, borderwidth=4)
        self.custom_color_frame.config(relief=tk.RAISED, borderwidth=3)
        self.status_var.set("Eraser mode active")

    def pick_custom_color(self):
        """Open color picker dialog"""
        color = colorchooser.askcolor(title="Choose a color")
        if color[1]:  # color[1] is the hex string
            self.current_color = color[1]
            self.eraser_mode = False
            # Deselect all preset colors and eraser
            for btn in self.color_buttons:
                btn.config(relief=tk.RAISED, borderwidth=3)
            self.eraser_button.config(relief=tk.RAISED, borderwidth=3)
            # Update custom color display
            self.custom_color_canvas.delete("all")
            self.custom_color_canvas.config(bg=color[1])
            self.custom_color_frame.config(relief=tk.SUNKEN, borderwidth=4)
            self.status_var.set(f"Custom color selected: {color[1]}")

    def draw_paint_area(self):
        """Draw the paint area grid"""
        self.paint_canvas.delete("all")

        canvas_size = self.sprite_size * self.pixel_scale
        self.paint_canvas.config(width=canvas_size, height=canvas_size)
        # Make the frame match the canvas size exactly
        self.paint_frame.config(width=canvas_size + 4, height=canvas_size + 4)  # +4 for border (2px each side)
        # Match preview canvas height to paint frame height
        self.preview_canvas.config(height=canvas_size + 4)

        # Draw grid
        for x in range(self.sprite_size + 1):
            x_pos = x * self.pixel_scale
            self.paint_canvas.create_line(
                x_pos, 0, x_pos, canvas_size,
                fill="#333333", width=1
            )

        for y in range(self.sprite_size + 1):
            y_pos = y * self.pixel_scale
            self.paint_canvas.create_line(
                0, y_pos, canvas_size, y_pos,
                fill="#333333", width=1
            )

        # Draw existing pixels
        for (x, y), color in self.current_sprite_data.items():
            if x < self.sprite_size and y < self.sprite_size:
                self.paint_canvas.create_rectangle(
                    x * self.pixel_scale + 1,
                    y * self.pixel_scale + 1,
                    (x + 1) * self.pixel_scale,
                    (y + 1) * self.pixel_scale,
                    fill=color,
                    outline=""
                )

    def start_paint(self, event):
        """Start painting"""
        self.is_drawing = True
        self.paint_pixel(event)

    def stop_paint(self, event):
        """Stop painting"""
        self.is_drawing = False

    def paint_pixel(self, event):
        """Paint a pixel at the cursor position"""
        if not self.is_drawing:
            return

        x = event.x // self.pixel_scale
        y = event.y // self.pixel_scale

        if 0 <= x < self.sprite_size and 0 <= y < self.sprite_size:
            if self.eraser_mode:
                # Delete pixel if in eraser mode
                if (x, y) in self.current_sprite_data:
                    del self.current_sprite_data[(x, y)]
                    # Redraw entire area to show deletion
                    self.draw_paint_area()
            else:
                # Paint pixel with current color
                self.current_sprite_data[(x, y)] = self.current_color

                # Redraw just this pixel
                self.paint_canvas.create_rectangle(
                    x * self.pixel_scale + 1,
                    y * self.pixel_scale + 1,
                    (x + 1) * self.pixel_scale,
                    (y + 1) * self.pixel_scale,
                    fill=self.current_color,
                    outline=""
                )

    def new_sprite(self):
        """Start a new sprite without dialog"""
        self.current_sprite_data = {}
        self.draw_paint_area()
        self.status_var.set(f"New sprite - Row {self.current_row + 1}, Sprite {len(self.sprites[self.current_row]) + 1}")

    def new_sprite_dialog(self):
        """Handle new sprite creation with options"""
        if not self.current_sprite_data:
            self.new_sprite()
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("New Sprite")
        dialog.geometry("350x200")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="What would you like to do?", font=("Arial", 10)).pack(pady=10)

        def save_and_new():
            self.save_current_sprite()
            self.new_sprite()
            dialog.destroy()

        def discard_and_new():
            self.new_sprite()
            dialog.destroy()

        def copy_and_new():
            self.save_current_sprite()
            # Keep a copy of current sprite data as template
            template = self.current_sprite_data.copy()
            self.current_sprite_data = template
            self.draw_paint_area()
            dialog.destroy()
            self.status_var.set(f"New sprite from template - Row {self.current_row + 1}, Sprite {len(self.sprites[self.current_row]) + 1}")

        ttk.Button(dialog, text="Save current and create new blank", command=save_and_new).pack(pady=3, padx=20, fill=tk.X)
        ttk.Button(dialog, text="Save current and copy as template", command=copy_and_new).pack(pady=3, padx=20, fill=tk.X)
        ttk.Button(dialog, text="Discard current and create new", command=discard_and_new).pack(pady=3, padx=20, fill=tk.X)
        ttk.Button(dialog, text="Cancel", command=dialog.destroy).pack(pady=3, padx=20, fill=tk.X)

    def save_current_sprite(self):
        """Save the current sprite to the sprite sheet"""
        if self.current_row >= len(self.sprites):
            self.sprites.append([])

        # Check if we need to wrap to new row
        if len(self.sprites[self.current_row]) >= self.MAX_SPRITES_PER_ROW:
            self.current_row += 1
            if self.current_row >= len(self.sprites):
                self.sprites.append([])

        # Save sprite data
        sprite_copy = self.current_sprite_data.copy()
        self.sprites[self.current_row].append(sprite_copy)

        self.update_preview()
        self.status_var.set(f"Sprite saved to row {self.current_row + 1}")

    def new_row(self):
        """Start a new row of sprites"""
        # Save current sprite if it has data
        if self.current_sprite_data:
            self.save_current_sprite()

        # Fill current row with empty sprites if needed
        if self.sprites[self.current_row]:
            max_row_length = max(len(row) for row in self.sprites if row)
            current_length = len(self.sprites[self.current_row])

            if current_length < max_row_length:
                for _ in range(max_row_length - current_length):
                    self.sprites[self.current_row].append({})

        # Move to new row
        self.current_row += 1
        if self.current_row >= len(self.sprites):
            self.sprites.append([])

        self.new_sprite()
        self.update_preview()
        self.status_var.set(f"Started new row {self.current_row + 1}")

    def clear_current_sprite(self):
        """Clear the current sprite"""
        if self.current_sprite_data:
            if messagebox.askyesno("Clear Sprite", "Clear the current sprite?"):
                self.current_sprite_data = {}
                self.draw_paint_area()

    def update_preview(self):
        """Update the sprite sheet preview"""
        self.preview_canvas.delete("all")

        if not any(self.sprites):
            return

        # Calculate preview scale to fit 10 sprites nicely (with spacing)
        # Available width: ~430 pixels (450 - margins)
        # For 10 sprites: (430 - margins - spacing) / (10 * sprite_size)
        available_width = 430
        sprite_spacing = 2
        margins = 20
        preview_scale = max(1, int((available_width - margins - (self.MAX_SPRITES_PER_ROW - 1) * sprite_spacing) / (self.MAX_SPRITES_PER_ROW * self.sprite_size)))

        y_offset = 10
        max_width = 0

        for row_idx, row in enumerate(self.sprites):
            if not row:
                continue

            x_offset = 10

            for sprite_idx, sprite_data in enumerate(row):
                # Draw sprite
                for (x, y), color in sprite_data.items():
                    if x < self.sprite_size and y < self.sprite_size:
                        self.preview_canvas.create_rectangle(
                            x_offset + x * preview_scale,
                            y_offset + y * preview_scale,
                            x_offset + (x + 1) * preview_scale,
                            y_offset + (y + 1) * preview_scale,
                            fill=color,
                            outline="",
                            tags=f"sprite_{row_idx}_{sprite_idx}"
                        )

                # Draw border around sprite
                self.preview_canvas.create_rectangle(
                    x_offset - 1,
                    y_offset - 1,
                    x_offset + self.sprite_size * preview_scale + 1,
                    y_offset + self.sprite_size * preview_scale + 1,
                    outline="#666666",
                    tags=f"sprite_{row_idx}_{sprite_idx}"
                )

                x_offset += self.sprite_size * preview_scale + sprite_spacing

            max_width = max(max_width, x_offset)
            y_offset += self.sprite_size * preview_scale + sprite_spacing

        # Update scroll region
        self.preview_canvas.config(scrollregion=(0, 0, max_width + 10, y_offset + 10))

    def select_sprite_from_sheet(self, event):
        """Select a sprite from the sheet preview"""
        canvas_x = self.preview_canvas.canvasx(event.x)
        canvas_y = self.preview_canvas.canvasy(event.y)

        items = self.preview_canvas.find_overlapping(canvas_x, canvas_y, canvas_x, canvas_y)
        for item in items:
            tags = self.preview_canvas.gettags(item)
            for tag in tags:
                if tag.startswith("sprite_"):
                    parts = tag.split("_")
                    if len(parts) == 3:
                        row_idx = int(parts[1])
                        sprite_idx = int(parts[2])
                        self.load_sprite_from_sheet(row_idx, sprite_idx)
                        return

    def load_sprite_from_sheet(self, row_idx, sprite_idx):
        """Load a sprite from the sheet into the paint area"""
        if row_idx < len(self.sprites) and sprite_idx < len(self.sprites[row_idx]):
            sprite_data = self.sprites[row_idx][sprite_idx]
            self.current_sprite_data = sprite_data.copy()
            self.draw_paint_area()
            self.status_var.set(f"Loaded sprite from row {row_idx + 1}, position {sprite_idx + 1}")

    def new_file(self):
        """Create a new file"""
        if self.sprites and any(row for row in self.sprites if row):
            if not messagebox.askyesno("New File", "Discard current sprite sheet?"):
                return

        self.sprites = [[]]
        self.current_row = 0
        self.current_sprite_data = {}
        self.filename = None
        self.draw_paint_area()
        self.update_preview()
        self.root.title("Sprite Sheet Editor")
        self.status_var.set("New file created")

    def save_file(self):
        """Save the file"""
        if self.filename:
            self._save_to_file(self.filename)
        else:
            self.save_file_as()

    def save_file_as(self):
        """Save the file with a new name"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("All files", "*.*")
            ]
        )

        if filename:
            self._save_to_file(filename)

    def _save_to_file(self, filename):
        """Internal save method"""
        # Save current sprite if it has data
        if self.current_sprite_data:
            self.save_current_sprite()

        if not any(row for row in self.sprites if row):
            messagebox.showwarning("Save", "No sprites to save!")
            return

        # Calculate dimensions
        max_row_length = max(len(row) for row in self.sprites if row)
        num_rows = len([row for row in self.sprites if row])

        img_width = max_row_length * self.sprite_size
        img_height = num_rows * self.sprite_size

        # Create image
        img = Image.new("RGBA", (img_width, img_height), (255, 255, 255, 0))

        for row_idx, row in enumerate(self.sprites):
            if not row:
                continue

            for sprite_idx, sprite_data in enumerate(row):
                sprite_x = sprite_idx * self.sprite_size
                sprite_y = row_idx * self.sprite_size

                for (x, y), color in sprite_data.items():
                    if x < self.sprite_size and y < self.sprite_size:
                        # Convert hex color to RGB
                        r = int(color[1:3], 16)
                        g = int(color[3:5], 16)
                        b = int(color[5:7], 16)
                        img.putpixel((sprite_x + x, sprite_y + y), (r, g, b, 255))

        # Save as PNG (lossless)
        img.save(filename, "PNG")

        # Also save metadata
        meta_filename = filename.rsplit(".", 1)[0] + ".json"
        with open(meta_filename, "w") as f:
            json.dump({
                "sprite_size": self.sprite_size,
                "sprites": [
                    [
                        {f"{x},{y}": color for (x, y), color in sprite.items()}
                        for sprite in row
                    ]
                    for row in self.sprites
                ]
            }, f, indent=2)

        self.filename = filename
        self.root.title(f"Sprite Sheet Editor - {os.path.basename(filename)}")
        self.status_var.set(f"Saved to {filename}")

    def open_file(self):
        """Open a file"""
        filename = filedialog.askopenfilename(
            filetypes=[
                ("JSON files", "*.json"),
                ("PNG files", "*.png"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        if filename.endswith(".json"):
            self._load_from_json(filename)
        elif filename.endswith(".png"):
            # Look for corresponding JSON
            json_filename = filename.rsplit(".", 1)[0] + ".json"
            if os.path.exists(json_filename):
                self._load_from_json(json_filename)
            else:
                messagebox.showinfo("Open", "PNG import without metadata not yet implemented. Please use the .json file.")

    def _load_from_json(self, filename):
        """Load from JSON metadata file"""
        try:
            with open(filename, "r") as f:
                data = json.load(f)

            self.sprite_size = data["sprite_size"]
            self.size_var.set(self.sprite_size)

            # Convert back to coordinate tuples
            self.sprites = []
            for row in data["sprites"]:
                sprite_row = []
                for sprite in row:
                    sprite_data = {}
                    for coord_str, color in sprite.items():
                        x, y = map(int, coord_str.split(","))
                        sprite_data[(x, y)] = color
                    sprite_row.append(sprite_data)
                self.sprites.append(sprite_row)

            if not self.sprites:
                self.sprites = [[]]

            self.current_row = len(self.sprites) - 1
            self.current_sprite_data = {}
            self.filename = filename.rsplit(".", 1)[0] + ".png"

            self.draw_paint_area()
            self.update_preview()
            self.root.title(f"Sprite Sheet Editor - {os.path.basename(self.filename)}")
            self.status_var.set(f"Loaded from {filename}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")


def main():
    root = tk.Tk()
    app = SpriteEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
