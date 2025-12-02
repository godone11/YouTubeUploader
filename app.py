import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
from datetime import datetime
import threading
from youtube_api import YouTubeAPI
from PIL import Image, ImageTk
import cv2
import time

class YouTubeUploader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Uploader")
        self.root.geometry("1400x800")
        self.root.minsize(1200, 600)
        
        # Load config
        self.config_file = "config.json"
        self.load_config()
        
        # Initialize YouTube API
        self.youtube_api = YouTubeAPI(self.config)
        
        # Dark/Light mode colors
        self.themes = {
            "dark": {
                "bg": "#1e1e1e",
                "fg": "#ffffff",
                "secondary_bg": "#2d2d2d",
                "accent": "#007acc",
                "button_bg": "#0e639c",
                "button_fg": "#ffffff",
                "entry_bg": "#3c3c3c",
                "entry_fg": "#ffffff"
            },
            "light": {
                "bg": "#f0f0f0",
                "fg": "#000000",
                "secondary_bg": "#ffffff",
                "accent": "#0078d4",
                "button_bg": "#0078d4",
                "button_fg": "#ffffff",
                "entry_bg": "#ffffff",
                "entry_fg": "#000000"
            }
        }
        
        self.current_theme = self.config.get("theme", "dark")
        
        # Video player state
        self.video_cap = None
        self.video_playing = False
        self.current_video_path = None
        self.video_fps = 30
        self.total_frames = 0
        self.current_frame = 0
        
        # Migrate existing account if needed
        self.migrate_existing_account()
        
        self.create_ui()
        self.apply_theme()
        
    def load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            self.config = {
                "client_id": "",
                "client_secret": "",
                "accounts": [],
                "theme": "dark",
                "upload_history": []
            }
            self.save_config()
    
    def save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)
    
    def migrate_existing_account(self):
        """Migrate existing single account to multi-account system"""
        # Check if old token.pickle exists and no accounts in config
        if os.path.exists('token.pickle') and not self.config.get("accounts"):
            try:
                # Test if the old token works
                temp_api = YouTubeAPI(self.config)
                channel_name = temp_api.test_connection()
                
                if channel_name:
                    # Migrate to new system
                    self.config["accounts"] = [{
                        "name": "Main Account",
                        "channel_name": channel_name
                    }]
                    
                    # Rename token file
                    os.rename('token.pickle', 'token_Main Account.pickle')
                    self.save_config()
                    print(f"Migrated existing account: {channel_name}")
            except:
                pass
    
    def create_ui(self):
        """Create the user interface"""
        # Header
        self.header_frame = tk.Frame(self.root)
        self.header_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.title_label = tk.Label(
            self.header_frame,
            text="🎥 YouTube Uploader",
            font=("Segoe UI", 18, "bold")
        )
        self.title_label.pack(side=tk.LEFT)
        
        self.theme_btn = tk.Button(
            self.header_frame,
            text="☀️" if self.current_theme == "dark" else "🌙",
            font=("Segoe UI", 12),
            command=self.toggle_theme,
            relief=tk.FLAT,
            cursor="hand2"
        )
        self.theme_btn.pack(side=tk.RIGHT, padx=5)
        
        # Main content area - two column layout
        self.content_frame = tk.Frame(self.root)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # Left panel with scrollbar
        self.main_canvas = tk.Canvas(self.content_frame, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.content_frame, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        
        # Right panel - Preview with scrollbar
        preview_container = tk.Frame(self.content_frame, width=500)
        preview_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        preview_canvas = tk.Canvas(preview_container, highlightthickness=0)
        preview_scrollbar = ttk.Scrollbar(preview_container, orient="vertical", command=preview_canvas.yview)
        self.preview_frame = tk.Frame(preview_canvas)
        
        self.preview_frame.bind(
            "<Configure>",
            lambda e: preview_canvas.configure(scrollregion=preview_canvas.bbox("all"))
        )
        
        preview_canvas.create_window((0, 0), window=self.preview_frame, anchor="nw")
        preview_canvas.configure(yscrollcommand=preview_scrollbar.set)
        
        preview_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # API Configuration Section
        self.create_api_section()
        
        # Video Upload Section
        self.create_upload_section()
        
        # Upload History Section
        self.create_history_section()
        
        # Preview Section
        self.create_preview_section()
        
        # Status bar
        self.status_frame = tk.Frame(self.root)
        self.status_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.status_label = tk.Label(
            self.status_frame,
            text="Ready",
            font=("Segoe UI", 9),
            anchor=tk.W
        )
        self.status_label.pack(fill=tk.X)
        
        # Mouse wheel scrolling
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # Cleanup on close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def _on_mousewheel(self, event):
        self.main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def create_api_section(self):
        """Create API configuration section"""
        api_frame = tk.LabelFrame(
            self.scrollable_frame,
            text="👥 Account Management",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=15
        )
        api_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Saved accounts
        tk.Label(api_frame, text="Saved Accounts:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))
        
        accounts_list_frame = tk.Frame(api_frame)
        accounts_list_frame.grid(row=1, column=0, columnspan=2, sticky=tk.EW, pady=5)
        
        accounts_scroll = ttk.Scrollbar(accounts_list_frame)
        accounts_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.accounts_listbox = tk.Listbox(
            accounts_list_frame,
            font=("Segoe UI", 10),
            height=4,
            yscrollcommand=accounts_scroll.set,
            selectmode=tk.EXTENDED
        )
        self.accounts_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        accounts_scroll.config(command=self.accounts_listbox.yview)
        
        # Load accounts
        self.refresh_accounts_list()
        
        # Add new account section
        tk.Label(api_frame, text="Add New Account:", font=("Segoe UI", 10, "bold")).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(15, 5))
        
        # Account name
        tk.Label(api_frame, text="Account Name:", font=("Segoe UI", 10)).grid(row=3, column=0, sticky=tk.W, pady=5)
        self.account_name_entry = tk.Entry(api_frame, font=("Segoe UI", 10), width=50)
        self.account_name_entry.grid(row=3, column=1, sticky=tk.EW, pady=5, padx=5)
        
        tk.Label(api_frame, text="(e.g., Main Channel, Gaming, Vlog)", font=("Segoe UI", 8), fg="gray").grid(row=4, column=1, sticky=tk.W)
        
        # API Credentials section
        tk.Label(api_frame, text="API Credentials (one-time setup):", font=("Segoe UI", 10, "bold")).grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=(15, 5))
        
        # Client ID
        tk.Label(api_frame, text="Client ID:", font=("Segoe UI", 10)).grid(row=6, column=0, sticky=tk.W, pady=5)
        self.client_id_entry = tk.Entry(api_frame, font=("Segoe UI", 10), width=50)
        self.client_id_entry.grid(row=6, column=1, sticky=tk.EW, pady=5, padx=5)
        self.client_id_entry.insert(0, self.config.get("client_id", ""))
        
        # Client Secret
        tk.Label(api_frame, text="Client Secret:", font=("Segoe UI", 10)).grid(row=7, column=0, sticky=tk.W, pady=5)
        
        secret_frame = tk.Frame(api_frame)
        secret_frame.grid(row=7, column=1, sticky=tk.EW, pady=5, padx=5)
        
        self.client_secret_entry = tk.Entry(secret_frame, font=("Segoe UI", 10), show="*")
        self.client_secret_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.client_secret_entry.insert(0, self.config.get("client_secret", ""))
        
        self.show_secret_btn = tk.Button(
            secret_frame,
            text="👁",
            font=("Segoe UI", 10),
            command=self.toggle_secret,
            cursor="hand2",
            width=3
        )
        self.show_secret_btn.pack(side=tk.RIGHT)
        
        # Buttons frame
        btn_frame = tk.Frame(api_frame)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=10)
        
        self.save_creds_btn = tk.Button(
            btn_frame,
            text="💾 Save API Credentials",
            font=("Segoe UI", 10),
            command=self.save_api_credentials,
            cursor="hand2"
        )
        self.save_creds_btn.pack(side=tk.LEFT, padx=5)
        
        self.add_account_btn = tk.Button(
            btn_frame,
            text="➕ Add & Authenticate Account",
            font=("Segoe UI", 10),
            command=self.add_account,
            cursor="hand2"
        )
        self.add_account_btn.pack(side=tk.LEFT, padx=5)
        
        self.remove_account_btn = tk.Button(
            btn_frame,
            text="➖ Remove Selected",
            font=("Segoe UI", 10),
            command=self.remove_account,
            cursor="hand2"
        )
        self.remove_account_btn.pack(side=tk.LEFT, padx=5)
        
        self.test_btn = tk.Button(
            btn_frame,
            text="✅ Test Selected",
            font=("Segoe UI", 10),
            command=self.test_connection,
            cursor="hand2"
        )
        self.test_btn.pack(side=tk.LEFT, padx=5)
        
        # Status
        self.auth_status_label = tk.Label(
            api_frame,
            text="Select accounts to upload to",
            font=("Segoe UI", 10)
        )
        self.auth_status_label.grid(row=9, column=0, columnspan=2, pady=5)
        
        api_frame.columnconfigure(1, weight=1)
    
    def create_upload_section(self):
        """Create video upload section"""
        upload_frame = tk.LabelFrame(
            self.scrollable_frame,
            text="📤 Upload Video",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=15
        )
        upload_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Video file
        tk.Label(upload_frame, text="Video File:", font=("Segoe UI", 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        
        file_frame = tk.Frame(upload_frame)
        file_frame.grid(row=0, column=1, sticky=tk.EW, pady=5)
        
        self.video_path_entry = tk.Entry(file_frame, font=("Segoe UI", 10))
        self.video_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.browse_btn = tk.Button(
            file_frame,
            text="Browse",
            font=("Segoe UI", 10),
            command=self.browse_video,
            cursor="hand2"
        )
        self.browse_btn.pack(side=tk.RIGHT)
        
        # Title
        tk.Label(upload_frame, text="Title:", font=("Segoe UI", 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.title_entry = tk.Entry(upload_frame, font=("Segoe UI", 10))
        self.title_entry.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        # Description
        tk.Label(upload_frame, text="Description:", font=("Segoe UI", 10)).grid(row=2, column=0, sticky=tk.NW, pady=5)
        self.description_text = tk.Text(upload_frame, font=("Segoe UI", 10), height=5, width=50)
        self.description_text.grid(row=2, column=1, sticky=tk.EW, pady=5)
        
        # Tags
        tk.Label(upload_frame, text="Tags:", font=("Segoe UI", 10)).grid(row=3, column=0, sticky=tk.W, pady=5)
        self.tags_entry = tk.Entry(upload_frame, font=("Segoe UI", 10))
        self.tags_entry.grid(row=3, column=1, sticky=tk.EW, pady=5)
        tk.Label(upload_frame, text="(comma separated)", font=("Segoe UI", 8), fg="gray").grid(row=4, column=1, sticky=tk.W)
        
        # Privacy
        tk.Label(upload_frame, text="Privacy:", font=("Segoe UI", 10)).grid(row=5, column=0, sticky=tk.W, pady=5)
        self.privacy_var = tk.StringVar(value="private")
        privacy_frame = tk.Frame(upload_frame)
        privacy_frame.grid(row=5, column=1, sticky=tk.W, pady=5)
        
        tk.Radiobutton(privacy_frame, text="Public", variable=self.privacy_var, value="public", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(privacy_frame, text="Unlisted", variable=self.privacy_var, value="unlisted", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(privacy_frame, text="Private", variable=self.privacy_var, value="private", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        
        # Upload button
        self.upload_btn = tk.Button(
            upload_frame,
            text="🚀 UPLOAD TO YOUTUBE",
            font=("Segoe UI", 12, "bold"),
            command=self.upload_video,
            cursor="hand2",
            pady=10
        )
        self.upload_btn.grid(row=6, column=0, columnspan=2, pady=15, sticky=tk.EW)
        
        # Progress
        self.progress_label = tk.Label(upload_frame, text="", font=("Segoe UI", 10))
        self.progress_label.grid(row=7, column=0, columnspan=2, pady=5)
        
        upload_frame.columnconfigure(1, weight=1)
    
    def create_history_section(self):
        """Create upload history section"""
        history_frame = tk.LabelFrame(
            self.scrollable_frame,
            text="📊 Upload History",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=15
        )
        history_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Scrollable text widget
        text_scroll = ttk.Scrollbar(history_frame)
        text_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.history_text = tk.Text(
            history_frame,
            font=("Consolas", 9),
            height=10,
            yscrollcommand=text_scroll.set,
            wrap=tk.WORD
        )
        self.history_text.pack(fill=tk.BOTH, expand=True)
        text_scroll.config(command=self.history_text.yview)
        
        # Load history
        self.refresh_history()
    
    def create_preview_section(self):
        """Create video preview section"""
        preview_label = tk.Label(
            self.preview_frame,
            text="📺 Video Preview",
            font=("Segoe UI", 16, "bold")
        )
        preview_label.pack(pady=(0, 10))
        
        # Video player frame
        self.player_frame = tk.LabelFrame(
            self.preview_frame,
            text="Video Player",
            font=("Segoe UI", 11, "bold"),
            padx=5,
            pady=5
        )
        self.player_frame.pack(fill=tk.X, pady=5)
        
        # Video display
        self.video_canvas = tk.Canvas(
            self.player_frame,
            bg="#000000",
            highlightthickness=0,
            height=280
        )
        self.video_canvas.pack(fill=tk.X)
        
        # Video controls
        controls_frame = tk.Frame(self.player_frame)
        controls_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.play_btn = tk.Button(
            controls_frame,
            text="▶ Play",
            font=("Segoe UI", 10),
            command=self.toggle_play,
            cursor="hand2",
            width=8
        )
        self.play_btn.pack(side=tk.LEFT, padx=5)
        
        self.time_label = tk.Label(
            controls_frame,
            text="0:00 / 0:00",
            font=("Segoe UI", 9)
        )
        self.time_label.pack(side=tk.LEFT, padx=10)
        
        # Speed control
        tk.Label(
            controls_frame,
            text="Speed:",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT, padx=(20, 5))
        
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_slider = tk.Scale(
            controls_frame,
            from_=0.25,
            to=2.0,
            resolution=0.25,
            orient=tk.HORIZONTAL,
            variable=self.speed_var,
            length=100,
            showvalue=True
        )
        self.speed_slider.pack(side=tk.LEFT, padx=5)
        
        # Video info frame
        self.video_info_frame = tk.LabelFrame(
            self.preview_frame,
            text="Video Information",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=15
        )
        self.video_info_frame.pack(fill=tk.X, pady=5)
        
        self.info_text = tk.Text(
            self.video_info_frame,
            font=("Consolas", 9),
            height=6,
            wrap=tk.WORD,
            relief=tk.FLAT
        )
        self.info_text.pack(fill=tk.X)
        self.info_text.insert(tk.END, "No video selected")
        self.info_text.config(state=tk.DISABLED)
        
        # Upload preview frame
        self.upload_preview_frame = tk.LabelFrame(
            self.preview_frame,
            text="Upload Preview",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=15
        )
        self.upload_preview_frame.pack(fill=tk.X, pady=5)
        
        self.preview_text = tk.Text(
            self.upload_preview_frame,
            font=("Segoe UI", 9),
            height=12,
            wrap=tk.WORD,
            relief=tk.FLAT
        )
        self.preview_text.pack(fill=tk.X)
        
        self.preview_text.insert(tk.END, "Select a video and fill in details to see upload preview")
        self.preview_text.config(state=tk.DISABLED)
        
        # Bind events to update preview
        self.root.after(100, self.bind_preview_updates)
    
    def bind_preview_updates(self):
        """Bind events to update preview"""
        self.title_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.description_text.bind("<KeyRelease>", lambda e: self.update_preview())
        self.tags_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.privacy_var.trace_add("write", lambda *args: self.update_preview())
    
    def update_preview(self, *args):
        """Update upload preview"""
        try:
            video_path = self.video_path_entry.get().strip()
            title = self.title_entry.get().strip()
            description = self.description_text.get(1.0, tk.END).strip()
            tags = self.tags_entry.get().strip()
            privacy = self.privacy_var.get()
            
            self.preview_text.config(state=tk.NORMAL)
            self.preview_text.delete(1.0, tk.END)
            
            if not video_path:
                self.preview_text.insert(tk.END, "Select a video and fill in details to see upload preview")
                self.preview_text.config(state=tk.DISABLED)
                return
            
            # Show preview
            self.preview_text.insert(tk.END, "═" * 40 + "\n", "header")
            self.preview_text.insert(tk.END, "YOUTUBE UPLOAD PREVIEW\n", "header")
            self.preview_text.insert(tk.END, "═" * 40 + "\n\n", "header")
            
            self.preview_text.insert(tk.END, "📌 Title:\n", "bold")
            self.preview_text.insert(tk.END, f"{title if title else '[No title]'}\n\n")
            
            self.preview_text.insert(tk.END, "📝 Description:\n", "bold")
            self.preview_text.insert(tk.END, f"{description if description else '[No description]'}\n\n")
            
            self.preview_text.insert(tk.END, "🏷️ Tags:\n", "bold")
            if tags:
                tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
                self.preview_text.insert(tk.END, f"{', '.join(tag_list)}\n\n")
            else:
                self.preview_text.insert(tk.END, "[No tags]\n\n")
            
            self.preview_text.insert(tk.END, "🔒 Privacy:\n", "bold")
            privacy_icons = {"public": "🌍 Public", "unlisted": "🔗 Unlisted", "private": "🔒 Private"}
            self.preview_text.insert(tk.END, f"{privacy_icons.get(privacy, privacy)}\n\n")
            
            self.preview_text.insert(tk.END, "─" * 40 + "\n\n")
            
            # Validation
            self.preview_text.insert(tk.END, "✅ Validation:\n", "bold")
            if not title:
                self.preview_text.insert(tk.END, "⚠️ Title is required\n", "warning")
            else:
                self.preview_text.insert(tk.END, "✓ Title provided\n")
            
            if not os.path.exists(video_path):
                self.preview_text.insert(tk.END, "⚠️ Video file not found\n", "warning")
            else:
                self.preview_text.insert(tk.END, "✓ Video file exists\n")
            
            selected = self.accounts_listbox.curselection()
            if not selected:
                self.preview_text.insert(tk.END, "⚠️ No accounts selected\n", "warning")
            else:
                self.preview_text.insert(tk.END, f"✓ {len(selected)} account(s) selected\n")
            
            # Configure tags
            self.preview_text.tag_config("header", font=("Segoe UI", 11, "bold"))
            self.preview_text.tag_config("bold", font=("Segoe UI", 10, "bold"))
            self.preview_text.tag_config("warning", foreground="orange")
            
            self.preview_text.config(state=tk.DISABLED)
            
        except Exception as e:
            pass
    
    def refresh_history(self):
        """Refresh upload history display"""
        self.history_text.delete(1.0, tk.END)
        history = self.config.get("upload_history", [])
        
        if not history:
            self.history_text.insert(tk.END, "No uploads yet.\n")
        else:
            for item in reversed(history[-10:]):  # Show last 10
                self.history_text.insert(tk.END, f"[{item['timestamp']}]\n")
                if 'account' in item:
                    self.history_text.insert(tk.END, f"Account: {item['account']}\n")
                self.history_text.insert(tk.END, f"Title: {item['title']}\n")
                self.history_text.insert(tk.END, f"Status: {item['status']}\n")
                if item.get('video_id'):
                    self.history_text.insert(tk.END, f"URL: https://youtube.com/watch?v={item['video_id']}\n")
                self.history_text.insert(tk.END, "-" * 50 + "\n\n")
    
    def toggle_theme(self):
        """Toggle between dark and light mode"""
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.config["theme"] = self.current_theme
        self.save_config()
        self.theme_btn.config(text="☀️" if self.current_theme == "dark" else "🌙")
        self.apply_theme()
    
    def apply_theme(self):
        """Apply the current theme to all widgets"""
        theme = self.themes[self.current_theme]
        
        # Root
        self.root.config(bg=theme["bg"])
        
        # Header
        self.header_frame.config(bg=theme["bg"])
        self.title_label.config(bg=theme["bg"], fg=theme["fg"])
        self.theme_btn.config(bg=theme["button_bg"], fg=theme["button_fg"])
        
        # Canvas and scrollable frame
        self.content_frame.config(bg=theme["bg"])
        self.main_canvas.config(bg=theme["bg"])
        self.scrollable_frame.config(bg=theme["bg"])
        
        # Status
        self.status_frame.config(bg=theme["bg"])
        self.status_label.config(bg=theme["bg"], fg=theme["fg"])
        
        # Update all frames and widgets
        for widget in self.scrollable_frame.winfo_children():
            self.apply_theme_to_widget(widget, theme)
        
        # Update preview frame and its children
        self.preview_frame.config(bg=theme["bg"])
        for widget in self.preview_frame.winfo_children():
            self.apply_theme_to_widget(widget, theme)
    
    def apply_theme_to_widget(self, widget, theme):
        """Recursively apply theme to a widget and its children"""
        widget_type = widget.winfo_class()
        
        try:
            if widget_type in ["Frame", "Labelframe"]:
                widget.config(bg=theme["secondary_bg"])
                if widget_type == "Labelframe":
                    widget.config(fg=theme["fg"])
            elif widget_type == "Label":
                widget.config(bg=theme["secondary_bg"], fg=theme["fg"])
            elif widget_type == "Button":
                widget.config(bg=theme["button_bg"], fg=theme["button_fg"])
            elif widget_type in ["Entry", "Text"]:
                widget.config(bg=theme["entry_bg"], fg=theme["entry_fg"], insertbackground=theme["fg"])
            elif widget_type == "Radiobutton":
                widget.config(bg=theme["secondary_bg"], fg=theme["fg"], selectcolor=theme["entry_bg"])
            elif widget_type == "Canvas":
                if widget != self.video_canvas:  # Don't change video canvas
                    widget.config(bg=theme["bg"])
        except:
            pass
        
        # Recursively apply to children
        for child in widget.winfo_children():
            self.apply_theme_to_widget(child, theme)
    
    def refresh_accounts_list(self):
        """Refresh the accounts listbox"""
        self.accounts_listbox.delete(0, tk.END)
        accounts = self.config.get("accounts", [])
        for account in accounts:
            self.accounts_listbox.insert(tk.END, account['name'])
    
    def save_api_credentials(self):
        """Save API credentials"""
        self.config["client_id"] = self.client_id_entry.get().strip()
        self.config["client_secret"] = self.client_secret_entry.get().strip()
        self.save_config()
        self.update_status("API credentials saved!")
        messagebox.showinfo("Success", "API credentials saved successfully!")
    
    def add_account(self):
        """Add and authenticate new account"""
        account_name = self.account_name_entry.get().strip()
        
        if not account_name:
            messagebox.showerror("Error", "Please enter an account name!")
            return
        
        if not self.config.get("client_id") or not self.config.get("client_secret"):
            messagebox.showerror("Error", "Please save API credentials first!")
            return
        
        # Check if account already exists
        accounts = self.config.get("accounts", [])
        for account in accounts:
            if account['name'] == account_name:
                messagebox.showerror("Error", f"Account '{account_name}' already exists!")
                return
        
        self.update_status(f"Authenticating {account_name}...")
        threading.Thread(target=self._add_account_thread, args=(account_name,), daemon=True).start()
    
    def _add_account_thread(self, account_name):
        """Background thread for adding account"""
        try:
            # Create API instance for this account
            temp_api = YouTubeAPI(self.config, account_name)
            success = temp_api.authenticate()
            
            if success:
                # Get channel name
                channel_name = temp_api.test_connection()
                
                # Add to accounts list
                accounts = self.config.get("accounts", [])
                accounts.append({
                    "name": account_name,
                    "channel_name": channel_name or "Unknown"
                })
                self.config["accounts"] = accounts
                self.save_config()
                
                self.root.after(0, lambda: self.account_name_entry.delete(0, tk.END))
                self.root.after(0, self.refresh_accounts_list)
                self.root.after(0, lambda: self.update_status(f"Account {account_name} added!"))
                self.root.after(0, lambda: messagebox.showinfo("Success", f"Account '{account_name}' authenticated successfully!"))
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", "Authentication failed!"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Error: {str(e)}"))
    
    def remove_account(self):
        """Remove selected account(s)"""
        selected = self.accounts_listbox.curselection()
        if not selected:
            messagebox.showerror("Error", "Please select account(s) to remove!")
            return
        
        accounts = self.config.get("accounts", [])
        
        # Remove token files and accounts
        for index in reversed(selected):
            account = accounts[index]
            
            # Delete token file
            token_file = f"token_{account['name']}.pickle"
            if os.path.exists(token_file):
                os.remove(token_file)
            
            accounts.pop(index)
            self.update_status(f"Removed {account['name']}")
        
        self.config["accounts"] = accounts
        self.save_config()
        
        self.refresh_accounts_list()
        messagebox.showinfo("Success", f"Removed {len(selected)} account(s)!")
    
    def test_connection(self):
        """Test YouTube connection for selected account(s)"""
        selected = self.accounts_listbox.curselection()
        if not selected:
            messagebox.showerror("Error", "Please select account(s) to test!")
            return
        
        self.update_status("Testing connection...")
        threading.Thread(target=self._test_connection_thread, args=(selected,), daemon=True).start()
    
    def _test_connection_thread(self, selected_indices):
        """Background thread for testing connection"""
        try:
            accounts = self.config.get("accounts", [])
            results = []
            
            for index in selected_indices:
                account = accounts[index]
                temp_api = YouTubeAPI(self.config, account['name'])
                
                result = temp_api.test_connection()
                if result:
                    results.append(f"✅ {account['name']}: {result}")
                else:
                    results.append(f"❌ {account['name']}: Not authenticated")
            
            result_text = "\n".join(results)
            working = len([r for r in results if '✅' in r])
            
            self.root.after(0, lambda: self.auth_status_label.config(text=f"{working}/{len(results)} accounts working"))
            self.root.after(0, lambda: self.update_status("Connection test completed"))
            self.root.after(0, lambda: messagebox.showinfo("Connection Test Results", result_text))
            
        except Exception as e:
            self.root.after(0, lambda: self.update_status(f"Error: {str(e)}"))
            self.root.after(0, lambda: messagebox.showerror("Error", f"Connection error: {str(e)}"))
    
    def toggle_secret(self):
        """Toggle client secret visibility"""
        if self.client_secret_entry.cget("show") == "*":
            self.client_secret_entry.config(show="")
            self.show_secret_btn.config(text="🙈")
        else:
            self.client_secret_entry.config(show="*")
            self.show_secret_btn.config(text="👁")
    
    def browse_video(self):
        """Browse for video file"""
        filename = filedialog.askopenfilename(
            title="Select Video",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.video_path_entry.delete(0, tk.END)
            self.video_path_entry.insert(0, filename)
            self.update_video_info(filename)
            self.update_preview()
    
    def update_video_info(self, video_path):
        """Update video information display"""
        try:
            from datetime import timedelta
            
            # Stop any playing video
            if self.video_playing:
                self.video_playing = False
                self.play_btn.config(text="▶ Play")
            
            # Get file info
            file_size = os.path.getsize(video_path)
            file_size_mb = file_size / (1024 * 1024)
            file_name = os.path.basename(video_path)
            file_ext = os.path.splitext(file_name)[1]
            
            # Load video
            duration_str = "N/A"
            resolution = "N/A"
            fps_str = "N/A"
            
            try:
                # Release old video if any
                if self.video_cap:
                    self.video_cap.release()
                
                # Open new video
                self.video_cap = cv2.VideoCapture(video_path)
                self.current_video_path = video_path
                
                # Get video properties
                self.video_fps = self.video_cap.get(cv2.CAP_PROP_FPS)
                self.total_frames = int(self.video_cap.get(cv2.CAP_PROP_FRAME_COUNT))
                width = int(self.video_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(self.video_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                self.current_frame = 0
                
                if self.video_fps > 0:
                    duration = int(self.total_frames / self.video_fps)
                    duration_str = str(timedelta(seconds=duration))
                    fps_str = f"{self.video_fps:.2f} FPS"
                
                resolution = f"{width}x{height}"
                
                # Show first frame
                self.show_frame()
                
            except Exception as e:
                print(f"Error loading video: {str(e)}")
            
            # Update info display
            self.info_text.config(state=tk.NORMAL)
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, f"📁 {file_name}\n\n")
            self.info_text.insert(tk.END, f"📦 Size: {file_size_mb:.2f} MB\n")
            self.info_text.insert(tk.END, f"🎬 Format: {file_ext.upper()}\n")
            self.info_text.insert(tk.END, f"📐 Resolution: {resolution}\n")
            self.info_text.insert(tk.END, f"⏱️ Duration: {duration_str}\n")
            self.info_text.insert(tk.END, f"🎞️ FPS: {fps_str}")
            self.info_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.info_text.config(state=tk.NORMAL)
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, f"Error: {str(e)}")
            self.info_text.config(state=tk.DISABLED)
    
    def toggle_play(self):
        """Toggle video playback"""
        if not self.video_cap or not self.current_video_path:
            messagebox.showinfo("Info", "Please select a video first")
            return
        
        self.video_playing = not self.video_playing
        
        if self.video_playing:
            self.play_btn.config(text="⏸ Pause")
            self._last_frame_time = time.time()
            self.play_video()
        else:
            self.play_btn.config(text="▶ Play")
    
    def play_video(self):
        """Play video frames"""
        if not self.video_playing or not self.video_cap:
            return
        
        # Track frame timing for smooth playback
        if not hasattr(self, '_last_frame_time'):
            self._last_frame_time = time.time()
        
        ret, frame = self.video_cap.read()
        
        if ret:
            self.current_frame += 1
            self.show_frame(frame)
            
            # Update time label
            from datetime import timedelta
            current_time = int(self.current_frame / self.video_fps) if self.video_fps > 0 else 0
            total_time = int(self.total_frames / self.video_fps) if self.video_fps > 0 else 0
            self.time_label.config(text=f"{timedelta(seconds=current_time)} / {timedelta(seconds=total_time)}")
            
            # Calculate delay based on speed setting
            speed = self.speed_var.get()
            target_frame_time = (1000 / self.video_fps) / speed if self.video_fps > 0 else 33
            actual_delay = max(1, int(target_frame_time))
            
            # Schedule next frame
            self.root.after(actual_delay, self.play_video)
        else:
            # Video ended, loop back
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.current_frame = 0
            self._last_frame_time = time.time()
            self.play_video()
    
    def show_frame(self, frame=None):
        """Display a video frame"""
        try:
            if frame is None and self.video_cap:
                ret, frame = self.video_cap.read()
                if not ret:
                    return
            
            if frame is not None:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Get canvas size - use actual canvas dimensions
                self.video_canvas.update_idletasks()
                canvas_width = self.video_canvas.winfo_width()
                canvas_height = 280
                
                if canvas_width <= 1:
                    canvas_width = 450
                
                # Resize frame to fit canvas (maintain aspect ratio)
                frame_height, frame_width = frame_rgb.shape[:2]
                aspect_ratio = frame_width / frame_height
                
                if canvas_width / canvas_height > aspect_ratio:
                    # Canvas is wider
                    new_height = canvas_height
                    new_width = int(canvas_height * aspect_ratio)
                else:
                    # Canvas is taller
                    new_width = canvas_width
                    new_height = int(canvas_width / aspect_ratio)
                
                frame_resized = cv2.resize(frame_rgb, (new_width, new_height))
                
                # Convert to PIL Image
                img = Image.fromarray(frame_resized)
                
                # Convert to PhotoImage
                photo = ImageTk.PhotoImage(img)
                
                # Clear canvas and display
                self.video_canvas.delete("all")
                x = (canvas_width - new_width) // 2
                y = (canvas_height - new_height) // 2
                self.video_canvas.create_image(x, y, anchor=tk.NW, image=photo)
                self.video_canvas.image = photo  # Keep reference
                
        except Exception as e:
            print(f"Error displaying frame: {str(e)}")
    
    def upload_video(self):
        """Upload video to YouTube"""
        video_path = self.video_path_entry.get().strip()
        title = self.title_entry.get().strip()
        description = self.description_text.get(1.0, tk.END).strip()
        tags = [tag.strip() for tag in self.tags_entry.get().split(",") if tag.strip()]
        privacy = self.privacy_var.get()
        
        if not video_path or not os.path.exists(video_path):
            messagebox.showerror("Error", "Please select a valid video file!")
            return
        
        if not title:
            messagebox.showerror("Error", "Please enter a video title!")
            return
        
        # Get selected accounts
        selected = self.accounts_listbox.curselection()
        if not selected:
            messagebox.showerror("Error", "Please select account(s) to upload to!")
            return
        
        accounts = self.config.get("accounts", [])
        selected_accounts = [accounts[i] for i in selected]
        
        # Confirm multi-upload
        if len(selected_accounts) > 1:
            response = messagebox.askyesno(
                "Upload to Multiple Channels",
                f"Upload to {len(selected_accounts)} channels?\n\n" + "\n".join([acc['name'] for acc in selected_accounts])
            )
            if not response:
                return
        
        self.upload_btn.config(state=tk.DISABLED)
        self.update_status("Starting upload...")
        self.progress_label.config(text="Uploading...")
        
        threading.Thread(
            target=self._upload_thread,
            args=(video_path, title, description, tags, privacy, selected_accounts),
            daemon=True
        ).start()
    
    def _upload_thread(self, video_path, title, description, tags, privacy, accounts):
        """Background thread for uploading to multiple accounts"""
        results = []
        
        for account in accounts:
            try:
                temp_api = YouTubeAPI(self.config, account['name'])
                
                self.root.after(0, lambda a=account['name']: self.progress_label.config(text=f"Uploading to {a}..."))
                
                video_id = temp_api.upload_video(video_path, title, description, tags, privacy)
                
                if video_id:
                    results.append(f"✅ {account['name']}: https://youtube.com/watch?v={video_id}")
                    
                    # Save to history
                    history_item = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "account": account['name'],
                        "title": title,
                        "video_id": video_id,
                        "status": "Success"
                    }
                    self.config["upload_history"].append(history_item)
                else:
                    results.append(f"❌ {account['name']}: Failed")
                    
                    history_item = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "account": account['name'],
                        "title": title,
                        "status": "Failed"
                    }
                    self.config["upload_history"].append(history_item)
                    
            except Exception as e:
                results.append(f"❌ {account['name']}: {str(e)}")
                
                history_item = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "account": account['name'],
                    "title": title,
                    "status": f"Error: {str(e)}"
                }
                self.config["upload_history"].append(history_item)
        
        # Save config
        self.save_config()
        
        # Show results
        success_count = len([r for r in results if '✅' in r])
        result_text = "\n".join(results)
        
        if success_count == len(accounts):
            self.root.after(0, lambda: self.progress_label.config(text=f"✅ Uploaded to all {len(accounts)} channels!", fg="green"))
        else:
            self.root.after(0, lambda: self.progress_label.config(text=f"⚠️ Uploaded to {success_count}/{len(accounts)} channels", fg="orange"))
        
        self.root.after(0, lambda: self.update_status("Upload completed!"))
        self.root.after(0, lambda: self.refresh_history())
        self.root.after(0, lambda: messagebox.showinfo("Upload Results", result_text))
        self.root.after(0, lambda: self.upload_btn.config(state=tk.NORMAL))
    
    def update_status(self, message):
        """Update status bar"""
        self.status_label.config(text=message)
    
    def on_closing(self):
        """Cleanup when closing the app"""
        self.video_playing = False
        if self.video_cap:
            self.video_cap.release()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeUploader(root)
    root.mainloop()
