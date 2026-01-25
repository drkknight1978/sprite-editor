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
        self.loaded_sprite_position = None  # Track (row_idx, sprite_idx) of loaded sprite for updating

        # Drawing state
        self.is_drawing = False
        self.eraser_mode = False

        # Animation state
        self.selected_sprites = set()  # Set of (row_idx, sprite_idx) tuples
        self.selection_mode = False  # Toggle between edit and selection mode

        # Use fixed pixel scale
        self.pixel_scale = self.FIXED_PIXEL_SCALE

        self.setup_ui()
        self.update_window_size()
        self.new_sprite()

    def update_window_size(self):
        """Update window size to fit the fixed-size grid"""
        # Paint canvas width
        paint_canvas_width = self.sprite_size * self.pixel_scale  # e.g., 32 * 16 = 512px

        # Sprite sheet width calculation:
        # For 32x32 sprites, preview_scale = 2, so each sprite = 64px
        # 10 sprites * 64px = 640px
        # 9 gaps * 4px spacing = 36px
        # Margins and frame borders = ~100px
        # Total sprite sheet content = ~776px
        sprite_sheet_width = 800  # Actual content width needed

        # Additional UI elements
        scrollbar_width = 20
        spacing_between_sections = 10
        window_padding = 20  # 10px each side

        # Total window width = paint_canvas + sprite_sheet + scrollbar + spacing + padding
        window_width = paint_canvas_width + sprite_sheet_width + scrollbar_width + spacing_between_sections + window_padding

        controls_height = 200
        window_height = paint_canvas_width + controls_height + 120

        self.root.geometry(f"{window_width}x{window_height}")
        self.root.update_idletasks()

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
        ttk.Button(controls_frame, text="Update Sprite", command=self.update_sprite).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="Delete Sprite", command=self.delete_sprite).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="New Row", command=self.new_row).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="Clear", command=self.clear_current_sprite).pack(side=tk.LEFT, padx=2)

        # Animation buttons
        ttk.Separator(controls_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        self.select_mode_button = ttk.Button(controls_frame, text="Select Mode", command=self.toggle_selection_mode)
        self.select_mode_button.pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="Animate", command=self.open_animation_window).pack(side=tk.LEFT, padx=2)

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
            width=800,  # Match sprite sheet content width
            yscrollcommand=preview_scroll_y.set,
            xscrollcommand=preview_scroll_x.set,
            highlightthickness=0
        )
        self.preview_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Create a frame inside the canvas to hold sprite frames
        self.preview_frame = ttk.Frame(self.preview_canvas)
        self.preview_canvas.create_window((0, 0), window=self.preview_frame, anchor="nw")

        preview_scroll_y.config(command=self.preview_canvas.yview)
        preview_scroll_x.config(command=self.preview_canvas.xview)

        # Track sprite frames for selection
        self.sprite_frames = {}  # Dict of (row_idx, sprite_idx): frame widget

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
        self.loaded_sprite_position = None  # Clear loaded sprite tracking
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

    def update_sprite(self):
        """Update a previously loaded sprite with current changes"""
        if self.loaded_sprite_position is None:
            messagebox.showinfo("No Sprite Loaded", "Please load a sprite from the sheet first by clicking on it in the preview.")
            return

        if not self.current_sprite_data:
            messagebox.showwarning("Empty Sprite", "Current sprite is empty. Use 'Delete Sprite' to remove it instead.")
            return

        row_idx, sprite_idx = self.loaded_sprite_position

        # Verify the position still exists
        if row_idx >= len(self.sprites) or sprite_idx >= len(self.sprites[row_idx]):
            messagebox.showerror("Error", "The loaded sprite position no longer exists.")
            self.loaded_sprite_position = None
            return

        # Update the sprite in place
        self.sprites[row_idx][sprite_idx] = self.current_sprite_data.copy()
        self.update_preview()
        self.status_var.set(f"Updated sprite at row {row_idx + 1}, position {sprite_idx + 1}")

    def delete_sprite(self):
        """Delete a sprite and reorder the row to fill the gap"""
        if self.loaded_sprite_position is None:
            messagebox.showinfo("No Sprite Loaded", "Please load a sprite from the sheet first by clicking on it in the preview.")
            return

        row_idx, sprite_idx = self.loaded_sprite_position

        # Verify the position still exists
        if row_idx >= len(self.sprites) or sprite_idx >= len(self.sprites[row_idx]):
            messagebox.showerror("Error", "The loaded sprite position no longer exists.")
            self.loaded_sprite_position = None
            return

        # Confirm deletion
        if not messagebox.askyesno("Delete Sprite", f"Delete sprite at row {row_idx + 1}, position {sprite_idx + 1}?"):
            return

        # Remove the sprite
        del self.sprites[row_idx][sprite_idx]

        # If row is now empty, remove it
        if not self.sprites[row_idx]:
            del self.sprites[row_idx]
            # Adjust current_row if needed
            if self.current_row >= len(self.sprites):
                self.current_row = max(0, len(self.sprites) - 1)
                if not self.sprites:
                    self.sprites = [[]]
                    self.current_row = 0

        # Clear the loaded position and current sprite
        self.loaded_sprite_position = None
        self.current_sprite_data = {}
        self.draw_paint_area()
        self.update_preview()
        self.status_var.set(f"Deleted sprite - row reordered")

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
        """Update the sprite sheet preview using individual frames for each sprite"""
        # Clear existing sprite frames
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        self.sprite_frames.clear()

        if not any(self.sprites):
            return

        # Calculate preview scale based on canvas width
        available_width = 800  # Match preview canvas width
        sprite_spacing = 4
        margins = 10
        preview_scale = max(1, int((available_width - margins - (self.MAX_SPRITES_PER_ROW - 1) * sprite_spacing) / (self.MAX_SPRITES_PER_ROW * self.sprite_size)))

        row_frame_idx = 0
        for row_idx, row in enumerate(self.sprites):
            if not row:
                continue

            # Create a frame for this row
            row_frame = ttk.Frame(self.preview_frame)
            row_frame.grid(row=row_frame_idx, column=0, sticky="w", padx=5, pady=2)
            row_frame_idx += 1

            for sprite_idx, sprite_data in enumerate(row):
                sprite_key = (row_idx, sprite_idx)

                # Create outer frame for border effect
                outer_frame = tk.Frame(row_frame, relief=tk.RAISED, borderwidth=1)
                outer_frame.grid(row=0, column=sprite_idx, padx=2, pady=2)

                # Create canvas for sprite
                sprite_size_px = self.sprite_size * preview_scale
                sprite_canvas = tk.Canvas(outer_frame, width=sprite_size_px, height=sprite_size_px,
                                         bg="#000000", highlightthickness=0)
                sprite_canvas.pack()

                # Draw sprite pixels
                for (x, y), color in sprite_data.items():
                    if x < self.sprite_size and y < self.sprite_size:
                        sprite_canvas.create_rectangle(
                            x * preview_scale,
                            y * preview_scale,
                            (x + 1) * preview_scale,
                            (y + 1) * preview_scale,
                            fill=color,
                            outline=""
                        )

                # Update border based on selection
                if sprite_key in self.selected_sprites:
                    outer_frame.config(relief=tk.SUNKEN, borderwidth=3, bg="#FF0000", highlightbackground="#FF0000", highlightthickness=2)
                else:
                    outer_frame.config(relief=tk.RAISED, borderwidth=1, bg="#666666", highlightthickness=0)

                # Bind click events
                def make_click_handler(r_idx, s_idx, frame):
                    def handler(event=None):
                        if self.selection_mode:
                            self.toggle_sprite_for_animation(r_idx, s_idx)
                        else:
                            self.load_sprite_from_sheet(r_idx, s_idx)
                    return handler

                click_handler = make_click_handler(row_idx, sprite_idx, outer_frame)
                sprite_canvas.bind("<Button-1>", click_handler)
                outer_frame.bind("<Button-1>", click_handler)

                # Store reference
                self.sprite_frames[sprite_key] = outer_frame

        # Update scroll region
        self.preview_frame.update_idletasks()
        self.preview_canvas.config(scrollregion=self.preview_canvas.bbox("all"))

    def select_or_toggle_sprite(self, event):
        """Select or toggle sprite - uses selection mode flag"""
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

                        if self.selection_mode:
                            # Toggle selection for animation
                            sprite_key = (row_idx, sprite_idx)
                            if sprite_key in self.selected_sprites:
                                self.selected_sprites.remove(sprite_key)
                                self.status_var.set(f"Sprite deselected - {len(self.selected_sprites)} sprites selected")
                            else:
                                self.selected_sprites.add(sprite_key)
                                self.status_var.set(f"Sprite selected - {len(self.selected_sprites)} sprites selected")
                            self.update_preview()
                        else:
                            # Normal click - load sprite into editor
                            self.load_sprite_from_sheet(row_idx, sprite_idx)
                        return

    def toggle_selection_mode(self):
        """Toggle between edit mode and selection mode for animation"""
        self.selection_mode = not self.selection_mode
        if self.selection_mode:
            self.select_mode_button.config(text="Edit Mode", style="Accent.TButton")
            self.status_var.set(f"Selection mode active - Click sprites to select for animation ({len(self.selected_sprites)} selected)")
        else:
            self.select_mode_button.config(text="Select Mode")
            self.status_var.set(f"Edit mode active - {len(self.selected_sprites)} sprites selected for animation")

    def toggle_sprite_for_animation(self, row_idx, sprite_idx):
        """Toggle a sprite's selection state for animation"""
        sprite_key = (row_idx, sprite_idx)

        # Toggle selection
        if sprite_key in self.selected_sprites:
            self.selected_sprites.remove(sprite_key)
        else:
            self.selected_sprites.add(sprite_key)

        # Update the visual state of the frame
        if sprite_key in self.sprite_frames:
            frame = self.sprite_frames[sprite_key]
            if sprite_key in self.selected_sprites:
                frame.config(relief=tk.SUNKEN, borderwidth=3, bg="#FF0000", highlightbackground="#FF0000", highlightthickness=2)
            else:
                frame.config(relief=tk.RAISED, borderwidth=1, bg="#666666", highlightthickness=0)

        # Update status bar
        if self.selection_mode:
            self.status_var.set(f"Selection mode active - Click sprites to select for animation ({len(self.selected_sprites)} selected)")
        else:
            self.status_var.set(f"Edit mode active - {len(self.selected_sprites)} sprites selected for animation")

    def toggle_sprite_selection(self, event):
        """Toggle sprite selection for animation - shift+click"""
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

                        # Toggle selection for animation
                        sprite_key = (row_idx, sprite_idx)
                        if sprite_key in self.selected_sprites:
                            self.selected_sprites.remove(sprite_key)
                            self.status_var.set(f"Sprite deselected - {len(self.selected_sprites)} sprites selected for animation")
                        else:
                            self.selected_sprites.add(sprite_key)
                            self.status_var.set(f"Sprite selected - {len(self.selected_sprites)} sprites selected for animation")
                        self.update_preview()  # Redraw to show selection
                        return

    def load_sprite_from_sheet(self, row_idx, sprite_idx):
        """Load a sprite from the sheet into the paint area"""
        if row_idx < len(self.sprites) and sprite_idx < len(self.sprites[row_idx]):
            sprite_data = self.sprites[row_idx][sprite_idx]
            self.current_sprite_data = sprite_data.copy()
            self.loaded_sprite_position = (row_idx, sprite_idx)  # Track which sprite is loaded
            self.draw_paint_area()
            self.status_var.set(f"Loaded sprite from row {row_idx + 1}, position {sprite_idx + 1} (use 'Update Sprite' to save changes)")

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

    def open_animation_window(self):
        """Open the animation window"""
        if not self.selected_sprites:
            messagebox.showinfo("No Sprites Selected", "Please shift+click on sprites in the preview to select them for animation.")
            return

        # Create animation window
        anim_window = tk.Toplevel(self.root)
        anim_window.title("Sprite Animation")
        anim_window.geometry("600x500")

        # Main frame
        main_frame = ttk.Frame(anim_window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Animation canvas
        canvas_frame = ttk.Frame(main_frame, relief=tk.SUNKEN, borderwidth=2)
        canvas_frame.pack(pady=(0, 10))

        # Make canvas show sprites at 4x scale
        display_scale = 4
        canvas_size = self.sprite_size * display_scale
        anim_canvas = tk.Canvas(canvas_frame, width=canvas_size, height=canvas_size, bg="#000000", highlightthickness=0)
        anim_canvas.pack()

        # FPS control frame
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(control_frame, text="Animation Speed (FPS):").pack(side=tk.LEFT, padx=5)

        fps_var = tk.IntVar(value=25)
        fps_label = ttk.Label(control_frame, text="25 FPS")
        fps_label.pack(side=tk.RIGHT, padx=5)

        def update_fps_label(value):
            fps_label.config(text=f"{value} FPS")

        fps_slider = ttk.Scale(control_frame, from_=1, to=60, variable=fps_var, orient=tk.HORIZONTAL, command=lambda v: update_fps_label(int(float(v))))
        fps_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Animation state
        current_frame = [0]  # Use list to make it mutable in closure
        animation_id = [None]

        # Get selected sprites in order (sorted by row, then by sprite index)
        sorted_sprites = sorted(self.selected_sprites)
        sprite_frames = []
        for row_idx, sprite_idx in sorted_sprites:
            if row_idx < len(self.sprites) and sprite_idx < len(self.sprites[row_idx]):
                sprite_frames.append(self.sprites[row_idx][sprite_idx])

        def draw_frame():
            """Draw the current animation frame"""
            if not sprite_frames:
                return

            anim_canvas.delete("all")
            sprite_data = sprite_frames[current_frame[0]]

            # Draw sprite pixels
            for (x, y), color in sprite_data.items():
                if x < self.sprite_size and y < self.sprite_size:
                    anim_canvas.create_rectangle(
                        x * display_scale,
                        y * display_scale,
                        (x + 1) * display_scale,
                        (y + 1) * display_scale,
                        fill=color,
                        outline=""
                    )

        def animate():
            """Animation loop"""
            if not sprite_frames:
                return

            draw_frame()

            # Move to next frame
            current_frame[0] = (current_frame[0] + 1) % len(sprite_frames)

            # Schedule next frame
            delay = int(1000 / fps_var.get())  # Convert FPS to milliseconds
            animation_id[0] = anim_window.after(delay, animate)

        def stop_animation():
            """Stop animation when window closes"""
            if animation_id[0]:
                anim_window.after_cancel(animation_id[0])

        # Start animation
        animate()

        # Stop animation when window is closed
        anim_window.protocol("WM_DELETE_WINDOW", lambda: (stop_animation(), anim_window.destroy()))


def main():
    root = tk.Tk()
    app = SpriteEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
