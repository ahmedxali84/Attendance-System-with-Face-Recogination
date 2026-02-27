import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import cv2
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading
import shutil
from pathlib import Path
import time
import sys
import winsound

class ProfessionalAttendanceSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("AcademiaFace - Institute Attendance Management System")
        self.root.geometry("1600x900")
        self.root.configure(bg='#f8f9fa')
        
        # Professional color palette
        self.colors = {
            'primary': '#2c3e50',
            'secondary': '#34495e',
            'accent': '#3498db',
            'success': '#27ae60',
            'warning': '#f39c12',
            'danger': '#e74c3c',
            'info': '#17a2b8',
            'light': '#ecf0f1',
            'lighter': '#f8f9fa',
            'white': '#ffffff',
            'dark': '#2c3e50',
            'gray': '#95a5a6'
        }
        
        # Fonts
        self.fonts = {
            'title': ('Segoe UI', 24, 'bold'),
            'subtitle': ('Segoe UI', 14),
            'heading': ('Segoe UI', 12, 'bold'),
            'body': ('Segoe UI', 10),
            'small': ('Segoe UI', 9),
            'mono': ('Consolas', 10)
        }
        
        # File paths
        self.students_file = "students.csv"
        self.attendance_file = "attendance_2026.csv"  # Main attendance file
        self.uploads_folder = "uploads/student_images"
        self.training_folder = "TrainingImages"
        self.attendance_folder = "AttendanceRecords"  # Daily CSV files folder
        self.unknown_folder = "UnknownFaces"
        
        # Create necessary folders
        for folder in [self.uploads_folder, self.training_folder, 
                      self.attendance_folder, self.unknown_folder]:
            os.makedirs(folder, exist_ok=True)
        
        # Initialize CSV files
        self.init_csv_files()
        
        # Load data
        self.students_data = self.load_csv(self.students_file)
        self.attendance_data = self.load_csv(self.attendance_file)
        
        # Settings
        self.attendance_with_confirmation = True
        self.current_student_id = None
        
        # Setup GUI
        self.setup_styles()
        self.create_modern_layout()
        self.load_all_data()
        
        # Auto-refresh every 30 seconds
        self.auto_refresh()
        
        # Bind window events
        self.root.bind('<Control-r>', lambda e: self.load_all_data())
        self.root.bind('<F5>', lambda e: self.load_all_data())
        
    def init_csv_files(self):
        """Initialize CSV files with headers"""
        # students.csv
        if not os.path.exists(self.students_file):
            students_columns = ['student_id', 'name', 'class', 'section', 'registration_date', 'image_path']
            pd.DataFrame(columns=students_columns).to_csv(self.students_file, index=False)
        
        # attendance_2026.csv - This is our MAIN attendance file
        if not os.path.exists(self.attendance_file):
            attendance_columns = ['student_id', 'name', 'date', 'time', 'status', 'confidence']
            pd.DataFrame(columns=attendance_columns).to_csv(self.attendance_file, index=False)
    
    def load_csv(self, file_path):
        """Load data from CSV file"""
        try:
            if os.path.exists(file_path):
                df = pd.read_csv(file_path)
                # Ensure column names are lowercase
                df.columns = df.columns.str.lower()
                return df
            return pd.DataFrame()
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return pd.DataFrame()
    
    def save_attendance_to_main_csv(self, student_id, name, status, confidence=100):
        """Save attendance to the MAIN attendance_2026.csv file"""
        try:
            current_time = datetime.now()
            date_str = current_time.strftime("%Y-%m-%d")
            time_str = current_time.strftime("%H:%M:%S")
            
            # Create attendance record
            record = {
                'student_id': student_id,
                'name': name,
                'date': date_str,
                'time': time_str,
                'status': status,
                'confidence': confidence
            }
            
            # Save to MAIN attendance file
            if os.path.exists(self.attendance_file):
                existing_data = pd.read_csv(self.attendance_file)
                updated_data = pd.concat([existing_data, pd.DataFrame([record])], ignore_index=True)
                updated_data.to_csv(self.attendance_file, index=False)
            else:
                pd.DataFrame([record]).to_csv(self.attendance_file, index=False)
            
            print(f"✅ Attendance saved to MAIN file for: {name} ({student_id})")
            return True
            
        except Exception as e:
            print(f"❌ Error saving to main attendance file: {e}")
            return False
    
    def save_attendance_to_daily_csv(self, student_id, name, status, confidence=100):
        """Save attendance to daily CSV file (for backup)"""
        try:
            current_time = datetime.now()
            date_str = current_time.strftime("%Y-%m-%d")
            time_str = current_time.strftime("%H:%M:%S")
            
            # Create attendance record
            record = {
                'Student ID': student_id,
                'Name': name,
                'Date': date_str,
                'Time': time_str,
                'Status': status,
                'Confidence': confidence
            }
            
            # Save to daily CSV file
            daily_csv = f"{self.attendance_folder}/attendance_{date_str}.csv"
            
            if os.path.exists(daily_csv):
                daily_data = pd.read_csv(daily_csv)
                updated_data = pd.concat([daily_data, pd.DataFrame([record])], ignore_index=True)
            else:
                updated_data = pd.DataFrame([record])
            
            updated_data.to_csv(daily_csv, index=False)
            print(f"📅 Attendance saved to daily file: {daily_csv}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving to daily attendance file: {e}")
            return False
    
    def sync_all_daily_to_main(self):
        """Sync ALL daily CSV files to the main attendance_2026.csv"""
        try:
            if not os.path.exists(self.attendance_folder):
                print("No attendance folder found")
                return False
            
            # Get all daily CSV files
            daily_files = [f for f in os.listdir(self.attendance_folder) if f.startswith('attendance_') and f.endswith('.csv')]
            
            if not daily_files:
                print("No daily CSV files found")
                return False
            
            # Read existing main attendance data
            if os.path.exists(self.attendance_file):
                main_data = pd.read_csv(self.attendance_file)
            else:
                main_data = pd.DataFrame(columns=['student_id', 'name', 'date', 'time', 'status', 'confidence'])
            
            new_records_added = 0
            
            for daily_file in daily_files:
                daily_path = os.path.join(self.attendance_folder, daily_file)
                try:
                    daily_data = pd.read_csv(daily_path)
                    
                    # Standardize column names
                    daily_data.columns = [col.strip().lower() for col in daily_data.columns]
                    
                    # Map column names if different
                    column_mapping = {
                        'student id': 'student_id',
                        'name': 'name',
                        'date': 'date',
                        'time': 'time',
                        'status': 'status',
                        'confidence': 'confidence'
                    }
                    
                    for old_col, new_col in column_mapping.items():
                        if old_col in daily_data.columns and new_col not in daily_data.columns:
                            daily_data[new_col] = daily_data[old_col]
                    
                    # Ensure required columns exist
                    required_cols = ['student_id', 'name', 'date', 'time', 'status']
                    for col in required_cols:
                        if col not in daily_data.columns:
                            print(f"Missing column {col} in {daily_file}")
                            continue
                    
                    # Filter only required columns
                    daily_data = daily_data[required_cols + ['confidence'] if 'confidence' in daily_data.columns else required_cols]
                    
                    # Add confidence if missing
                    if 'confidence' not in daily_data.columns:
                        daily_data['confidence'] = 100
                    
                    # Check for duplicates and add new records
                    for _, row in daily_data.iterrows():
                        # Check if record already exists in main data
                        exists = False
                        if not main_data.empty:
                            exists = ((main_data['student_id'] == row['student_id']) & 
                                     (main_data['date'] == row['date'])).any()
                        
                        if not exists:
                            main_data = pd.concat([main_data, pd.DataFrame([row])], ignore_index=True)
                            new_records_added += 1
                            
                except Exception as e:
                    print(f"Error processing {daily_file}: {e}")
                    continue
            
            # Save updated main data
            if new_records_added > 0:
                main_data.to_csv(self.attendance_file, index=False)
                print(f"✅ Synced {new_records_added} new records to main attendance file")
                return True
            else:
                print("No new records to sync")
                return False
                
        except Exception as e:
            print(f"❌ Error syncing daily files: {e}")
            return False
    
    def setup_styles(self):
        """Setup modern ttk styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure button styles
        style.configure('Primary.TButton',
                       background=self.colors['accent'],
                       foreground='white',
                       font=self.fonts['body'],
                       padding=(15, 10),
                       borderwidth=0,
                       focuscolor='none')
        
        style.map('Primary.TButton',
                 background=[('active', self.colors['secondary'])])
        
        style.configure('Success.TButton',
                       background=self.colors['success'],
                       foreground='white',
                       font=self.fonts['body'],
                       padding=(15, 10))
        
        style.configure('Warning.TButton',
                       background=self.colors['warning'],
                       foreground='white',
                       font=self.fonts['body'],
                       padding=(15, 10))
        
        style.configure('Danger.TButton',
                       background=self.colors['danger'],
                       foreground='white',
                       font=self.fonts['body'],
                       padding=(15, 10))
        
        style.configure('Info.TButton',
                       background=self.colors['info'],
                       foreground='white',
                       font=self.fonts['body'],
                       padding=(15, 10))
        
        # Configure treeview
        style.configure('Treeview',
                       background=self.colors['white'],
                       foreground=self.colors['dark'],
                       rowheight=30,
                       fieldbackground=self.colors['white'],
                       font=self.fonts['body'])
        
        style.configure('Treeview.Heading',
                       background=self.colors['primary'],
                       foreground='white',
                       font=self.fonts['heading'],
                       relief='flat')
        
        style.map('Treeview.Heading',
                 background=[('active', self.colors['secondary'])])
        
        # Configure notebook
        style.configure('TNotebook', background=self.colors['lighter'])
        style.configure('TNotebook.Tab',
                       background=self.colors['light'],
                       foreground=self.colors['dark'],
                       padding=(20, 8),
                       font=self.fonts['body'])
        
        style.map('TNotebook.Tab',
                 background=[('selected', self.colors['white']),
                           ('active', self.colors['lighter'])])
    
    def create_modern_layout(self):
        """Create modern professional layout"""
        # Header
        self.create_header()
        
        # Main content area
        main_container = tk.Frame(self.root, bg=self.colors['lighter'])
        main_container.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Create notebook with modern styling
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill='both', expand=True)
        
        # Create tabs
        self.tab_dashboard = tk.Frame(self.notebook, bg=self.colors['white'])
        self.tab_students = tk.Frame(self.notebook, bg=self.colors['white'])
        self.tab_attendance = tk.Frame(self.notebook, bg=self.colors['white'])
        self.tab_analytics = tk.Frame(self.notebook, bg=self.colors['white'])
        self.tab_register = tk.Frame(self.notebook, bg=self.colors['white'])
        
        self.notebook.add(self.tab_dashboard, text=' 📊 Dashboard')
        self.notebook.add(self.tab_students, text=' 👥 Students')
        self.notebook.add(self.tab_attendance, text=' 📋 Attendance')
        self.notebook.add(self.tab_analytics, text=' 📈 Analytics')
        self.notebook.add(self.tab_register, text=' ➕ Register')
        
        # Build each tab
        self.build_dashboard_tab()
        self.build_students_tab()
        self.build_attendance_tab()
        self.build_analytics_tab()
        self.build_register_tab()
        
        # Status bar
        self.create_status_bar()
    
    def create_header(self):
        """Create modern header"""
        header = tk.Frame(self.root, bg=self.colors['primary'], height=80)
        header.pack(fill='x', side='top')
        header.pack_propagate(False)
        
        # Left side - Logo and title
        left_frame = tk.Frame(header, bg=self.colors['primary'])
        left_frame.pack(side='left', padx=30)
        
        # Logo/Icon
        logo_frame = tk.Frame(left_frame, bg=self.colors['primary'])
        logo_frame.pack(side='left', padx=(0, 15))
        
        logo_icon = tk.Label(logo_frame, text="🎓", 
                           font=('Segoe UI', 24),
                           bg=self.colors['primary'],
                           fg='white')
        logo_icon.pack()
        
        # Title
        title_frame = tk.Frame(left_frame, bg=self.colors['primary'])
        title_frame.pack(side='left')
        
        tk.Label(title_frame, text="ACADEMIAFACE INSTITUTE", 
                font=('Segoe UI', 18, 'bold'),
                bg=self.colors['primary'],
                fg='white').pack(anchor='w')
        
        tk.Label(title_frame, text="Face Recognition Attendance System", 
                font=('Segoe UI', 10),
                bg=self.colors['primary'],
                fg=self.colors['light']).pack(anchor='w')
        
        # Right side - Controls
        right_frame = tk.Frame(header, bg=self.colors['primary'])
        right_frame.pack(side='right', padx=30)
        
        # Mode toggle
        self.mode_button = tk.Button(right_frame, 
                                    text="🔒 Confirm Mode",
                                    font=self.fonts['small'],
                                    bg=self.colors['accent'],
                                    fg='white',
                                    relief='flat',
                                    padx=15,
                                    pady=6,
                                    command=self.toggle_attendance_mode)
        self.mode_button.pack(side='right', padx=5)
        
        # Sync button
        self.sync_button = tk.Button(right_frame,
                                    text="🔄 Sync All Data",
                                    font=self.fonts['small'],
                                    bg=self.colors['info'],
                                    fg='white',
                                    relief='flat',
                                    padx=15,
                                    pady=6,
                                    command=self.sync_all_daily_to_main_gui)
        self.sync_button.pack(side='right', padx=5)
        
        # Time display
        self.time_label = tk.Label(right_frame,
                                  font=self.fonts['body'],
                                  bg=self.colors['primary'],
                                  fg=self.colors['light'])
        self.time_label.pack(side='right', padx=20)
        self.update_datetime()
    
    def create_status_bar(self):
        """Create status bar"""
        status_bar = tk.Frame(self.root, bg=self.colors['primary'], height=35)
        status_bar.pack(fill='x', side='bottom')
        status_bar.pack_propagate(False)
        
        # Status message
        self.status_label = tk.Label(status_bar,
                                    text="System Ready | Main File: attendance_2026.csv",
                                    font=self.fonts['small'],
                                    bg=self.colors['primary'],
                                    fg=self.colors['light'])
        self.status_label.pack(side='left', padx=20)
        
        # Statistics
        self.stats_label = tk.Label(status_bar,
                                   text="Students: 0 | Attendance Records: 0",
                                   font=self.fonts['small'],
                                   bg=self.colors['primary'],
                                   fg=self.colors['light'])
        self.stats_label.pack(side='right', padx=20)
    
    def build_dashboard_tab(self):
        """Build modern dashboard"""
        # Main container with scroll
        main_frame = tk.Frame(self.tab_dashboard, bg=self.colors['white'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Top section - Welcome and quick actions
        welcome_frame = tk.Frame(main_frame, bg=self.colors['white'])
        welcome_frame.pack(fill='x', pady=(0, 30))
        
        # Welcome message
        welcome_text = tk.Label(welcome_frame,
                               text=f"Welcome to AcademiaFace Institute",
                               font=self.fonts['title'],
                               bg=self.colors['white'],
                               fg=self.colors['primary'])
        welcome_text.pack(anchor='w')
        
        date_str = datetime.now().strftime("%A, %d %B %Y")
        date_label = tk.Label(welcome_frame,
                             text=f"{date_str}",
                             font=self.fonts['subtitle'],
                             bg=self.colors['white'],
                             fg=self.colors['gray'])
        date_label.pack(anchor='w', pady=(5, 0))
        
        # Quick action buttons
        actions_frame = tk.Frame(welcome_frame, bg=self.colors['white'])
        actions_frame.pack(anchor='w', pady=(20, 0))
        
        quick_actions = [
            ("📷 Mark Attendance", self.mark_attendance, self.colors['accent']),
            ("👤 Register Student", lambda: self.notebook.select(self.tab_register), self.colors['success']),
            ("📊 View Reports", lambda: self.notebook.select(self.tab_analytics), self.colors['info']),
            ("⚙️ Train Model", self.train_model, self.colors['warning']),
            ("🔄 Sync Data", self.sync_all_daily_to_main_gui, self.colors['info'])
        ]
        
        for text, command, color in quick_actions:
            btn = tk.Button(actions_frame,
                          text=text,
                          font=self.fonts['body'],
                          bg=color,
                          fg='white',
                          relief='flat',
                          padx=15,
                          pady=8,
                          command=command)
            btn.pack(side='left', padx=5)
        
        # Stats cards in grid layout
        stats_container = tk.Frame(main_frame, bg=self.colors['white'])
        stats_container.pack(fill='x', pady=(0, 30))
        
        stats_data = [
            ("Total Students", "0", "👥", self.colors['accent']),
            ("Present Today", "0", "✅", self.colors['success']),
            ("Attendance Rate", "0%", "📈", self.colors['info']),
            ("This Month", "0", "📅", self.colors['warning'])
        ]
        
        self.stat_cards = {}
        for i, (title, value, icon, color) in enumerate(stats_data):
            card = self.create_modern_stat_card(stats_container, title, value, icon, color)
            card.pack(side='left', fill='both', expand=True, padx=5)
            self.stat_cards[title] = card
        
        # Recent activity section
        recent_frame = tk.LabelFrame(main_frame,
                                    text="📝 Recent Attendance (from attendance_2026.csv)",
                                    font=self.fonts['heading'],
                                    bg=self.colors['white'],
                                    fg=self.colors['primary'],
                                    padx=20,
                                    pady=20)
        recent_frame.pack(fill='both', expand=True)
        
        # Recent activity table
        columns = ("Time", "Student", "Status", "Confidence")
        self.recent_table = ttk.Treeview(recent_frame, columns=columns, show="headings", height=8)
        
        col_configs = {
            "Time": {"width": 150, "anchor": "center"},
            "Student": {"width": 200, "anchor": "w"},
            "Status": {"width": 100, "anchor": "center"},
            "Confidence": {"width": 100, "anchor": "center"}
        }
        
        for col in columns:
            self.recent_table.heading(col, text=col)
            config = col_configs.get(col, {})
            self.recent_table.column(col, **config)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(recent_frame, orient="vertical", command=self.recent_table.yview)
        self.recent_table.configure(yscrollcommand=scrollbar.set)
        
        self.recent_table.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
    
    def create_modern_stat_card(self, parent, title, value, icon, color):
        """Create modern stat card"""
        card = tk.Frame(parent, bg=self.colors['white'], relief='solid', borderwidth=1)
        
        # Top accent bar
        accent = tk.Frame(card, bg=color, height=4)
        accent.pack(fill='x')
        
        # Content
        content = tk.Frame(card, bg=self.colors['white'], padx=20, pady=15)
        content.pack(fill='both', expand=True)
        
        # Icon and value
        top_frame = tk.Frame(content, bg=self.colors['white'])
        top_frame.pack(fill='x')
        
        tk.Label(top_frame, text=icon, font=('Segoe UI', 24),
                bg=self.colors['white'], fg=color).pack(side='left', padx=(0, 15))
        
        value_label = tk.Label(top_frame, text=value, font=('Segoe UI', 28, 'bold'),
                              bg=self.colors['white'], fg=self.colors['dark'])
        value_label.pack(side='left')
        
        # Title
        tk.Label(content, text=title, font=self.fonts['small'],
                bg=self.colors['white'], fg=self.colors['gray']).pack(anchor='w', pady=(10, 0))
        
        # Store references for updating
        card.value_label = value_label
        
        return card
    
    def build_students_tab(self):
        """Build students management tab"""
        main_frame = tk.Frame(self.tab_students, bg=self.colors['white'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header with search and controls
        header_frame = tk.Frame(main_frame, bg=self.colors['white'])
        header_frame.pack(fill='x', pady=(0, 20))
        
        # Title
        tk.Label(header_frame, text="Student Management",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(side='left', anchor='w')
        
        # Search frame
        search_frame = tk.Frame(header_frame, bg=self.colors['white'])
        search_frame.pack(side='right')
        
        # Search icon and entry
        search_container = tk.Frame(search_frame, bg=self.colors['light'], relief='solid', borderwidth=1)
        search_container.pack(side='left', padx=(0, 10))
        
        tk.Label(search_container, text="🔍", font=('Segoe UI', 12),
                bg=self.colors['light'], fg=self.colors['gray']).pack(side='left', padx=10)
        
        self.student_search_var = tk.StringVar()
        self.student_search_var.trace('w', self.search_students)
        search_entry = ttk.Entry(search_container,
                                textvariable=self.student_search_var,
                                width=30,
                                font=self.fonts['body'])
        search_entry.pack(side='left', padx=(0, 10), pady=5)
        
        # Action buttons
        action_frame = tk.Frame(search_frame, bg=self.colors['white'])
        action_frame.pack(side='left')
        
        actions = [
            ("🔄 Refresh", self.load_all_data, 'Primary.TButton'),
            ("📄 Export", self.export_students, 'Primary.TButton')
        ]
        
        for text, command, style in actions:
            ttk.Button(action_frame, text=text, command=command,
                      style=style).pack(side='left', padx=2)
        
        # Students table
        table_container = tk.Frame(main_frame, bg=self.colors['white'])
        table_container.pack(fill='both', expand=True)
        
        # Create treeview
        columns = ("ID", "Name", "Class", "Section", "Registration Date")
        self.students_table = ttk.Treeview(table_container, columns=columns, show="headings", height=20)
        
        # Configure columns
        col_configs = {
            "ID": {"width": 120, "anchor": "center"},
            "Name": {"width": 200, "anchor": "w"},
            "Class": {"width": 100, "anchor": "center"},
            "Section": {"width": 100, "anchor": "center"},
            "Registration Date": {"width": 150, "anchor": "center"}
        }
        
        for col in columns:
            self.students_table.heading(col, text=col)
            config = col_configs.get(col, {})
            self.students_table.column(col, **config)
        
        # Add scrollbars
        vsb = ttk.Scrollbar(table_container, orient="vertical", command=self.students_table.yview)
        hsb = ttk.Scrollbar(table_container, orient="horizontal", command=self.students_table.xview)
        self.students_table.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.students_table.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        # Bind double click for student details
        self.students_table.bind('<Double-1>', self.show_student_profile)
    
    def build_attendance_tab(self):
        """Build attendance management tab - Shows data from attendance_2026.csv"""
        main_frame = tk.Frame(self.tab_attendance, bg=self.colors['white'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg=self.colors['white'])
        header_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(header_frame, text="Attendance Records",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(side='left', anchor='w')
        
        tk.Label(header_frame, text="Data from attendance_2026.csv",
                font=self.fonts['small'],
                bg=self.colors['white'],
                fg=self.colors['gray']).pack(side='left', anchor='w', padx=(10, 0))
        
        # Controls panel
        controls_frame = tk.Frame(main_frame, bg=self.colors['light'], padx=20, pady=15)
        controls_frame.pack(fill='x', pady=(0, 20))
        
        # Date controls
        date_frame = tk.Frame(controls_frame, bg=self.colors['light'])
        date_frame.pack(side='left', padx=(0, 30))
        
        tk.Label(date_frame, text="Date Filter:", 
                font=self.fonts['heading'],
                bg=self.colors['light']).pack(anchor='w')
        
        date_container = tk.Frame(date_frame, bg=self.colors['light'])
        date_container.pack(pady=5)
        
        self.date_filter_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        date_entry = ttk.Entry(date_container,
                              textvariable=self.date_filter_var,
                              width=12,
                              font=self.fonts['body'])
        date_entry.pack(side='left', padx=(0, 10))
        
        ttk.Button(date_container, text="Apply",
                  command=self.filter_by_date,
                  style='Primary.TButton').pack(side='left')
        
        # Quick date buttons
        quick_dates = tk.Frame(date_frame, bg=self.colors['light'])
        quick_dates.pack(pady=5)
        
        for days, label in [(0, "Today"), (-1, "Yesterday"), (-7, "Last Week"), (None, "All")]:
            btn = ttk.Button(quick_dates, text=label,
                           command=lambda d=days: self.set_quick_date(d),
                           style='Light.TButton')
            btn.pack(side='left', padx=2)
        
        # Search
        search_frame = tk.Frame(controls_frame, bg=self.colors['light'])
        search_frame.pack(side='left', padx=30)
        
        tk.Label(search_frame, text="Search:", 
                font=self.fonts['heading'],
                bg=self.colors['light']).pack(anchor='w')
        
        self.attendance_search_var = tk.StringVar()
        self.attendance_search_var.trace('w', self.search_attendance)
        ttk.Entry(search_frame,
                 textvariable=self.attendance_search_var,
                 width=25,
                 font=self.fonts['body']).pack(pady=5)
        
        # Action buttons
        action_frame = tk.Frame(controls_frame, bg=self.colors['light'])
        action_frame.pack(side='right')
        
        actions = [
            ("✅ Mark Attendance", self.mark_attendance, 'Success.TButton'),
            ("✏️ Manual Entry", self.manual_attendance_entry, 'Primary.TButton'),
            ("📄 Export CSV", self.export_attendance_csv, 'Light.TButton'),
            ("🔄 Sync Data", self.sync_all_daily_to_main_gui, 'Info.TButton')
        ]
        
        for text, command, style in actions:
            ttk.Button(action_frame, text=text, command=command,
                      style=style).pack(pady=2, fill='x')
        
        # Attendance table - Shows data from attendance_2026.csv
        table_container = tk.Frame(main_frame, bg=self.colors['white'])
        table_container.pack(fill='both', expand=True)
        
        columns = ("ID", "Name", "Date", "Time", "Status", "Confidence")
        self.attendance_table = ttk.Treeview(table_container, columns=columns, show="headings", height=20)
        
        col_configs = {
            "ID": {"width": 100, "anchor": "center"},
            "Name": {"width": 180, "anchor": "w"},
            "Date": {"width": 120, "anchor": "center"},
            "Time": {"width": 100, "anchor": "center"},
            "Status": {"width": 100, "anchor": "center"},
            "Confidence": {"width": 100, "anchor": "center"}
        }
        
        for col in columns:
            self.attendance_table.heading(col, text=col)
            config = col_configs.get(col, {})
            self.attendance_table.column(col, **config)
        
        # Add scrollbars
        vsb = ttk.Scrollbar(table_container, orient="vertical", command=self.attendance_table.yview)
        hsb = ttk.Scrollbar(table_container, orient="horizontal", command=self.attendance_table.xview)
        self.attendance_table.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.attendance_table.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        # Bind double click
        self.attendance_table.bind('<Double-1>', self.show_attendance_details)
    
    def build_analytics_tab(self):
        """Build analytics tab"""
        main_frame = tk.Frame(self.tab_analytics, bg=self.colors['white'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg=self.colors['white'])
        header_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(header_frame, text="Analytics & Reports",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(side='left', anchor='w')
        
        # Filters
        filter_frame = tk.Frame(header_frame, bg=self.colors['white'])
        filter_frame.pack(side='right')
        
        tk.Label(filter_frame, text="Time Period:", 
                font=self.fonts['small'],
                bg=self.colors['white']).pack(side='left', padx=5)
        
        self.period_var = tk.StringVar(value="This Month")
        period_combo = ttk.Combobox(filter_frame,
                                   textvariable=self.period_var,
                                   values=["Today", "This Week", "This Month", "This Year", "All Time"],
                                   width=12,
                                   state='readonly')
        period_combo.pack(side='left', padx=5)
        period_combo.bind('<<ComboboxSelected>>', lambda e: self.update_analytics())
        
        # Analytics container
        analytics_container = tk.Frame(main_frame, bg=self.colors['white'])
        analytics_container.pack(fill='both', expand=True)
        
        # Left panel - Student selection and stats
        left_panel = tk.Frame(analytics_container, bg=self.colors['white'])
        left_panel.pack(side='left', fill='both', padx=(0, 10))
        
        # Student selection card
        selection_card = tk.Frame(left_panel, bg=self.colors['light'], relief='solid', borderwidth=1, padx=20, pady=20)
        selection_card.pack(fill='x', pady=(0, 20))
        
        tk.Label(selection_card, text="Select Student",
                font=self.fonts['heading'],
                bg=self.colors['light']).pack(anchor='w', pady=(0, 10))
        
        self.student_combo = ttk.Combobox(selection_card,
                                         font=self.fonts['body'],
                                         state='readonly',
                                         width=30)
        self.student_combo.pack(fill='x', pady=(0, 15))
        self.student_combo.bind('<<ComboboxSelected>>', self.on_student_select)
        
        ttk.Button(selection_card, text="📊 Generate Report",
                  command=self.generate_student_report,
                  style='Primary.TButton').pack(fill='x')
        
        # Stats card
        stats_card = tk.Frame(left_panel, bg=self.colors['light'], relief='solid', borderwidth=1, padx=20, pady=20)
        stats_card.pack(fill='both', expand=True)
        
        tk.Label(stats_card, text="Attendance Statistics",
                font=self.fonts['heading'],
                bg=self.colors['light']).pack(anchor='w', pady=(0, 15))
        
        self.analytics_text = tk.Text(stats_card,
                                     height=20,
                                     width=40,
                                     font=self.fonts['mono'],
                                     bg=self.colors['light'],
                                     relief='flat',
                                     wrap='word')
        self.analytics_text.pack(fill='both', expand=True)
        
        # Right panel - Charts
        right_panel = tk.Frame(analytics_container, bg=self.colors['white'])
        right_panel.pack(side='right', fill='both', expand=True)
        
        # Charts notebook
        charts_notebook = ttk.Notebook(right_panel)
        charts_notebook.pack(fill='both', expand=True)
        
        # Trend chart
        trend_tab = tk.Frame(charts_notebook, bg=self.colors['white'])
        charts_notebook.add(trend_tab, text='📈 Trends')
        
        self.trend_frame = tk.Frame(trend_tab, bg='white')
        self.trend_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Distribution chart
        distribution_tab = tk.Frame(charts_notebook, bg=self.colors['white'])
        charts_notebook.add(distribution_tab, text='📊 Distribution')
        
        self.distribution_frame = tk.Frame(distribution_tab, bg='white')
        self.distribution_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Monthly chart
        monthly_tab = tk.Frame(charts_notebook, bg=self.colors['white'])
        charts_notebook.add(monthly_tab, text='📅 Monthly')
        
        self.monthly_frame = tk.Frame(monthly_tab, bg='white')
        self.monthly_frame.pack(fill='both', expand=True, padx=10, pady=10)
    
    def build_register_tab(self):
        """Build student registration tab"""
        main_frame = tk.Frame(self.tab_register, bg=self.colors['white'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg=self.colors['white'])
        header_frame.pack(fill='x', pady=(0, 30))
        
        tk.Label(header_frame, text="Student Registration",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(side='left', anchor='w')
        
        tk.Label(header_frame, text="Register new students for face recognition",
                font=self.fonts['subtitle'],
                bg=self.colors['white'],
                fg=self.colors['gray']).pack(side='left', anchor='w', padx=(10, 0))
        
        # Main content
        content_frame = tk.Frame(main_frame, bg=self.colors['white'])
        content_frame.pack(fill='both', expand=True)
        
        # Left panel - Form
        left_panel = tk.LabelFrame(content_frame,
                                  text="Student Information",
                                  font=self.fonts['heading'],
                                  bg=self.colors['white'],
                                  fg=self.colors['primary'],
                                  padx=30,
                                  pady=30)
        left_panel.pack(side='left', fill='both', expand=True, padx=(0, 20))
        
        # Form fields
        form_frame = tk.Frame(left_panel, bg=self.colors['white'])
        form_frame.pack(fill='both', expand=True)
        
        # Student ID
        tk.Label(form_frame, text="Student ID *", 
                font=self.fonts['body'],
                bg=self.colors['white']).grid(row=0, column=0, sticky='w', pady=(0, 5))
        self.reg_id = ttk.Entry(form_frame, width=30, font=self.fonts['body'])
        self.reg_id.grid(row=1, column=0, sticky='ew', pady=(0, 15))
        
        # Student Name
        tk.Label(form_frame, text="Full Name *", 
                font=self.fonts['body'],
                bg=self.colors['white']).grid(row=2, column=0, sticky='w', pady=(0, 5))
        self.reg_name = ttk.Entry(form_frame, width=30, font=self.fonts['body'])
        self.reg_name.grid(row=3, column=0, sticky='ew', pady=(0, 15))
        
        # Class
        tk.Label(form_frame, text="Class", 
                font=self.fonts['body'],
                bg=self.colors['white']).grid(row=4, column=0, sticky='w', pady=(0, 5))
        self.reg_class = ttk.Entry(form_frame, width=30, font=self.fonts['body'])
        self.reg_class.grid(row=5, column=0, sticky='ew', pady=(0, 15))
        
        # Section
        tk.Label(form_frame, text="Section", 
                font=self.fonts['body'],
                bg=self.colors['white']).grid(row=6, column=0, sticky='w', pady=(0, 5))
        self.reg_section = ttk.Entry(form_frame, width=30, font=self.fonts['body'])
        self.reg_section.grid(row=7, column=0, sticky='ew', pady=(0, 20))
        
        # Buttons
        button_frame = tk.Frame(left_panel, bg=self.colors['white'])
        button_frame.pack(fill='x', pady=(20, 0))
        
        actions = [
            ("📷 Capture Face", self.capture_face, 'Primary.TButton'),
            ("💾 Save Student", self.save_student, 'Success.TButton'),
            ("⚙️ Train Model", self.train_model, 'Warning.TButton'),
            ("🗑️ Clear Form", self.clear_registration_form, 'Light.TButton')
        ]
        
        for text, command, style in actions:
            ttk.Button(button_frame, text=text, command=command,
                      style=style).pack(side='left', padx=5)
        
        # Progress
        progress_frame = tk.Frame(left_panel, bg=self.colors['white'])
        progress_frame.pack(fill='x', pady=(20, 0))
        
        self.progress_bar = ttk.Progressbar(progress_frame,
                                           orient='horizontal',
                                           length=400,
                                           mode='determinate')
        self.progress_bar.pack(fill='x')
        
        self.progress_label = tk.Label(progress_frame,
                                      text="Ready to capture images",
                                      font=self.fonts['small'],
                                      bg=self.colors['white'],
                                      fg=self.colors['gray'])
        self.progress_label.pack(pady=(5, 0))
        
        # Right panel - Camera
        right_panel = tk.LabelFrame(content_frame,
                                   text="Face Capture",
                                   font=self.fonts['heading'],
                                   bg=self.colors['white'],
                                   fg=self.colors['primary'],
                                   padx=20,
                                   pady=20)
        right_panel.pack(side='right', fill='both', expand=True)
        
        # Camera preview
        preview_frame = tk.Frame(right_panel, bg='black', relief='solid', borderwidth=2)
        preview_frame.pack(fill='both', expand=True, pady=(0, 20))
        
        self.camera_label = tk.Label(preview_frame, bg='black')
        self.camera_label.pack(fill='both', expand=True)
        
        # Capture info
        info_frame = tk.Frame(right_panel, bg=self.colors['white'])
        info_frame.pack(fill='x')
        
        self.capture_info = tk.Label(info_frame,
                                    text="Camera ready - Position face in frame",
                                    font=self.fonts['small'],
                                    bg=self.colors['white'],
                                    fg=self.colors['gray'])
        self.capture_info.pack()
        
        self.capture_count = tk.Label(info_frame,
                                     text="Images captured: 0/50",
                                     font=self.fonts['small'],
                                     bg=self.colors['white'],
                                     fg=self.colors['dark'])
        self.capture_count.pack(pady=(5, 0))
    
    def update_datetime(self):
        """Update date and time display"""
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        date_str = now.strftime("%d %b %Y")
        self.time_label.config(text=f"{time_str} • {date_str}")
        self.root.after(1000, self.update_datetime)
    
    def toggle_attendance_mode(self):
        """Toggle attendance mode"""
        self.attendance_with_confirmation = not self.attendance_with_confirmation
        if self.attendance_with_confirmation:
            self.mode_button.config(text="🔒 Confirm Mode", bg=self.colors['success'])
            self.update_status("Mode: Confirmation Required")
        else:
            self.mode_button.config(text="⚡ Auto Mode", bg=self.colors['warning'])
            self.update_status("Mode: Automatic Marking")
    
    def sync_all_daily_to_main_gui(self):
        """Sync all daily CSV files to main attendance_2026.csv (GUI version)"""
        self.update_status("Syncing all daily files to attendance_2026.csv...")
        
        def sync_thread():
            try:
                result = self.sync_all_daily_to_main()
                self.root.after(0, lambda: self.load_all_data())
                if result:
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Sync Complete", 
                        "All daily attendance files have been synced to attendance_2026.csv!"
                    ))
                    self.root.after(0, lambda: self.update_status("Sync complete"))
                else:
                    self.root.after(0, lambda: messagebox.showinfo(
                        "No New Data", 
                        "No new attendance records found to sync."
                    ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Sync Error", str(e)))
        
        thread = threading.Thread(target=sync_thread)
        thread.daemon = True
        thread.start()
    
    def set_quick_date(self, days_offset):
        """Set quick date filter"""
        if days_offset is None:
            self.date_filter_var.set("")
            self.load_attendance_table()
        else:
            target_date = datetime.now() + timedelta(days=days_offset)
            self.date_filter_var.set(target_date.strftime("%Y-%m-%d"))
            self.filter_by_date()
    
    def update_status(self, message):
        """Update status bar message"""
        self.status_label.config(text=f"{message} | Main File: attendance_2026.csv")
    
    def auto_refresh(self):
        """Auto-refresh data every 30 seconds"""
        self.load_all_data()
        self.root.after(30000, self.auto_refresh)
    
    def load_all_data(self):
        """Load all data from CSV files and update UI"""
        # Reload data from CSV files
        self.students_data = self.load_csv(self.students_file)
        self.attendance_data = self.load_csv(self.attendance_file)
        
        # Update tables
        self.load_students_table()
        self.load_attendance_table()
        self.update_recent_table()
        self.update_dashboard_stats()
        self.update_student_combo()
        
        # Update status
        self.update_status("Data loaded successfully")
        
        # Update footer info
        if hasattr(self, 'attendance_table'):
            total_records = len(self.attendance_data)
            self.stats_label.config(text=f"Students: {len(self.students_data)} | Attendance Records: {total_records}")
    
    def load_students_table(self):
        """Load students data into table"""
        # Clear table
        for item in self.students_table.get_children():
            self.students_table.delete(item)
        
        # Check if data exists
        if self.students_data.empty:
            return
        
        # Add data to table
        for _, row in self.students_data.iterrows():
            self.students_table.insert("", "end", values=(
                row['student_id'],
                row['name'],
                row.get('class', ''),
                row.get('section', ''),
                row.get('registration_date', '')
            ))
    
    def load_attendance_table(self):
        """Load attendance data from attendance_2026.csv into table"""
        # Clear table
        for item in self.attendance_table.get_children():
            self.attendance_table.delete(item)
        
        # Check if data exists
        if self.attendance_data.empty:
            return
        
        # Add data to table - sorted by date and time (newest first)
        sorted_data = self.attendance_data.sort_values(['date', 'time'], ascending=[False, False])
        
        for _, row in sorted_data.iterrows():
            confidence = row.get('confidence', 'N/A')
            if isinstance(confidence, (int, float)):
                confidence = f"{confidence:.1f}%"
            
            self.attendance_table.insert("", "end", values=(
                row['student_id'],
                row['name'],
                row['date'],
                row['time'],
                row['status'],
                confidence
            ))
    
    def update_recent_table(self):
        """Update recent attendance table"""
        # Clear table
        for item in self.recent_table.get_children():
            self.recent_table.delete(item)
        
        # Check if data exists
        if self.attendance_data.empty:
            return
        
        # Get recent records (last 8, newest first)
        recent_data = self.attendance_data.tail(8).iloc[::-1]
        
        for _, row in recent_data.iterrows():
            confidence = row.get('confidence', 'N/A')
            if isinstance(confidence, (int, float)):
                confidence = f"{confidence:.1f}%"
            
            self.recent_table.insert("", "end", values=(
                row['time'],
                row['name'],
                row['status'],
                confidence
            ))
    
    def update_dashboard_stats(self):
        """Update dashboard statistics"""
        # Total students
        total_students = len(self.students_data)
        
        # Today's attendance
        today = datetime.now().strftime("%Y-%m-%d")
        today_data = self.attendance_data[self.attendance_data['date'] == today]
        present_today = len(today_data[today_data['status'] == 'Present'])
        
        # Attendance rate
        if total_students > 0:
            attendance_rate = f"{(present_today/total_students*100):.1f}%"
        else:
            attendance_rate = "0%"
        
        # This month's attendance
        current_month = datetime.now().strftime("%Y-%m")
        month_data = self.attendance_data[self.attendance_data['date'].str.startswith(current_month)]
        month_present = len(month_data[month_data['status'] == 'Present'])
        
        # Update cards
        for title, card in self.stat_cards.items():
            if title == "Total Students":
                card.value_label.config(text=str(total_students))
            elif title == "Present Today":
                card.value_label.config(text=str(present_today))
            elif title == "Attendance Rate":
                card.value_label.config(text=attendance_rate)
            elif title == "This Month":
                card.value_label.config(text=str(month_present))
    
    def search_students(self, *args):
        """Search students"""
        search_term = self.student_search_var.get().lower()
        
        if not search_term:
            self.load_students_table()
            return
        
        # Filter data
        filtered = self.students_data[
            (self.students_data['student_id'].astype(str).str.contains(search_term, case=False)) |
            (self.students_data['name'].str.lower().str.contains(search_term, case=False))
        ]
        
        # Update table
        for item in self.students_table.get_children():
            self.students_table.delete(item)
        
        for _, row in filtered.iterrows():
            self.students_table.insert("", "end", values=(
                row['student_id'],
                row['name'],
                row.get('class', ''),
                row.get('section', ''),
                row.get('registration_date', '')
            ))
    
    def search_attendance(self, *args):
        """Search attendance"""
        search_term = self.attendance_search_var.get().lower()
        
        if not search_term:
            self.load_attendance_table()
            return
        
        # Filter data
        filtered = self.attendance_data[
            (self.attendance_data['student_id'].astype(str).str.contains(search_term, case=False)) |
            (self.attendance_data['name'].str.lower().str.contains(search_term, case=False)) |
            (self.attendance_data['date'].astype(str).str.contains(search_term, case=False)) |
            (self.attendance_data['status'].str.lower().str.contains(search_term, case=False))
        ]
        
        # Update table
        for item in self.attendance_table.get_children():
            self.attendance_table.delete(item)
        
        for _, row in filtered.iterrows():
            confidence = row.get('confidence', 'N/A')
            if isinstance(confidence, (int, float)):
                confidence = f"{confidence:.1f}%"
            
            self.attendance_table.insert("", "end", values=(
                row['student_id'],
                row['name'],
                row['date'],
                row['time'],
                row['status'],
                confidence
            ))
    
    def filter_by_date(self):
        """Filter attendance by date"""
        date_str = self.date_filter_var.get()
        
        if not date_str:
            self.load_attendance_table()
            return
        
        try:
            # Ensure date column exists
            if 'date' not in self.attendance_data.columns:
                messagebox.showerror("Error", "No date column in attendance data!")
                return
            
            filtered = self.attendance_data[self.attendance_data['date'] == date_str]
            
            # Update table
            for item in self.attendance_table.get_children():
                self.attendance_table.delete(item)
            
            for _, row in filtered.iterrows():
                confidence = row.get('confidence', 'N/A')
                if isinstance(confidence, (int, float)):
                    confidence = f"{confidence:.1f}%"
                
                self.attendance_table.insert("", "end", values=(
                    row['student_id'],
                    row['name'],
                    row['date'],
                    row['time'],
                    row['status'],
                    confidence
                ))
            
            self.update_status(f"Showing attendance for {date_str} - {len(filtered)} records")
            
        except Exception as e:
            messagebox.showerror("Error", f"Invalid filter: {str(e)}")
    
    def capture_face(self):
        """Capture face images for registration"""
        student_id = self.reg_id.get().strip()
        name = self.reg_name.get().strip()
        
        if not student_id or not name:
            messagebox.showwarning("Input Required", 
                                 "Please enter Student ID and Name!")
            return
        
        # Check if student already exists
        if not self.students_data.empty:
            existing = self.students_data[self.students_data['student_id'] == student_id]
            if not existing.empty:
                messagebox.showwarning("Duplicate", 
                                     "Student ID already exists!")
                return
        
        # Disable button during capture
        self.update_status("Starting face capture...")
        
        # Start capture thread
        thread = threading.Thread(target=self._capture_face_thread, 
                                 args=(student_id, name))
        thread.daemon = True
        thread.start()
    
    def _capture_face_thread(self, student_id, name):
        """Thread for face capture"""
        try:
            # Create folder for training images
            training_folder = f"{self.training_folder}/{name}_{student_id}"
            os.makedirs(training_folder, exist_ok=True)
            
            # Initialize camera
            cam = cv2.VideoCapture(0)
            if not cam.isOpened():
                self.root.after(0, lambda: messagebox.showerror("Camera Error", 
                                                              "Cannot access webcam!"))
                return
            
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            )
            
            count = 0
            self.root.after(0, lambda: self.progress_bar.config(value=0))
            self.root.after(0, lambda: self.progress_label.config(
                text="Starting face capture..."
            ))
            self.root.after(0, lambda: self.capture_count.config(
                text="Images captured: 0/50"
            ))
            
            # Store first image path
            first_image_path = None
            
            while count < 50:
                ret, frame = cam.read()
                if not ret:
                    break
                
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.3, 5)
                
                for (x, y, w, h) in faces:
                    count += 1
                    face_img = gray[y:y+h, x:x+w]
                    
                    # Resize image to standard size
                    face_img = cv2.resize(face_img, (200, 200))
                    
                    # Save image
                    img_path = f"{training_folder}/{count}.jpg"
                    cv2.imwrite(img_path, face_img)
                    
                    # Store first image path for uploads folder
                    if count == 1:
                        first_image_path = img_path
                    
                    # Draw rectangle
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(frame, f"Captured: {count}/50", (10, 30),
                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # Display in GUI (update every 5 frames for performance)
                if count % 5 == 0 or count == 50:
                    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(img)
                    img.thumbnail((400, 300))
                    imgtk = ImageTk.PhotoImage(image=img)
                    
                    self.root.after(0, lambda i=imgtk: self.update_camera_preview(i))
                
                # Update progress
                progress = int((count / 50) * 100)
                self.root.after(0, lambda p=progress: self.progress_bar.config(value=p))
                self.root.after(0, lambda c=count: self.progress_label.config(
                    text=f"Captured {c}/50 images"
                ))
                self.root.after(0, lambda c=count: self.capture_count.config(
                    text=f"Images captured: {c}/50"
                ))
                
                # Small delay
                cv2.waitKey(100)
            
            cam.release()
            
            # Save one image to uploads folder
            if first_image_path and os.path.exists(first_image_path):
                uploads_path = f"{self.uploads_folder}/{name}_{student_id}.jpg"
                shutil.copy2(first_image_path, uploads_path)
            
            # Final update
            self.root.after(0, lambda: self.progress_bar.config(value=100))
            self.root.after(0, lambda: self.progress_label.config(
                text="Capture complete! Save student info."
            ))
            
            # Store first image path for CSV
            self.first_image_path = f"{self.uploads_folder}/{name}_{student_id}.jpg"
            
            self.root.after(0, lambda: messagebox.showinfo(
                "Success", 
                f"✅ Captured 50 images for {name}\n📁 1 image saved to uploads folder"
            ))
            self.root.after(0, lambda: self.update_status(
                f"Face capture complete for {name}"
            ))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
    
    def update_camera_preview(self, image):
        """Update camera preview"""
        self.camera_label.imgtk = image
        self.camera_label.config(image=image)
    
    def save_student(self):
        """Save student information to CSV files"""
        student_id = self.reg_id.get().strip()
        name = self.reg_name.get().strip()
        student_class = self.reg_class.get().strip()
        section = self.reg_section.get().strip()
        
        if not student_id or not name:
            messagebox.showwarning("Input Required", 
                                 "Student ID and Name are required!")
            return
        
        # Check if student already exists
        if not self.students_data.empty:
            existing = self.students_data[self.students_data['student_id'] == student_id]
            if not existing.empty:
                messagebox.showwarning("Duplicate", 
                                     "Student ID already exists!")
                return
        
        # Prepare student data
        student_data = {
            'student_id': student_id,
            'name': name,
            'class': student_class,
            'section': section,
            'registration_date': datetime.now().strftime("%Y-%m-%d"),
            'image_path': getattr(self, 'first_image_path', 
                                f"{self.uploads_folder}/{name}_{student_id}.jpg")
        }
        
        # Append to students.csv
        try:
            if os.path.exists(self.students_file):
                existing_data = pd.read_csv(self.students_file)
                updated_data = pd.concat([existing_data, pd.DataFrame([student_data])], ignore_index=True)
                updated_data.to_csv(self.students_file, index=False)
            else:
                pd.DataFrame([student_data]).to_csv(self.students_file, index=False)
            
            # Reload data
            self.load_all_data()
            
            messagebox.showinfo("Success", 
                              f"✅ Student {name} registered successfully!")
            
            # Clear form
            self.clear_registration_form()
            
            self.update_status(f"Student {name} registered successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save student data: {str(e)}")
    
    def clear_registration_form(self):
        """Clear registration form"""
        self.reg_id.delete(0, tk.END)
        self.reg_name.delete(0, tk.END)
        self.reg_class.delete(0, tk.END)
        self.reg_section.delete(0, tk.END)
        self.progress_bar.config(value=0)
        self.progress_label.config(text="Ready to capture images")
        self.capture_count.config(text="Images captured: 0/50")
        self.camera_label.config(image='')
        self.capture_info.config(text="Camera ready - Position face in frame")
    
    def train_model(self):
        """Train face recognition model"""
        try:
            # Check if training folder exists and has images
            if not os.path.exists(self.training_folder) or len(os.listdir(self.training_folder)) == 0:
                messagebox.showwarning("No Data", 
                                     "No training images found. Please register students first.")
                return
            
            self.update_status("Training model... Please wait...")
            
            # Run training in a thread
            def train_thread():
                try:
                    # Import your train_model module
                    import train_model
                    
                    # Show progress
                    for i in range(1, 101):
                        time.sleep(0.03)  # Simulate progress
                        self.root.after(0, lambda v=i: self.progress_bar.config(value=v))
                    
                    # Call your train_model function
                    user_labels = train_model.train_model()
                    
                    if user_labels:
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success", "Face recognition model trained successfully!"
                        ))
                        self.root.after(0, lambda: self.update_status("Model training complete"))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning(
                            "Warning", "Model trained but no user labels found!"
                        ))
                    
                except ImportError as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Cannot import train_model module: {str(e)}"
                    ))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Training failed: {str(e)}"
                    ))
            
            # Start training in separate thread
            thread = threading.Thread(target=train_thread)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Training setup failed: {str(e)}")
    
    def mark_attendance(self):
        """Mark attendance using the updated mark_attendance.py"""
        try:
            # Check if model exists
            model_path = "TrainedModel/face_model.yml"
            if not os.path.exists(model_path):
                messagebox.showwarning("Model Not Found", 
                                     "Please train the model first using 'Train Model' button")
                return
            
            if self.attendance_with_confirmation:
                self.update_status("Starting face recognition with confirmation...")
            else:
                self.update_status("Starting face recognition (auto mode)...")
            
            # Run attendance marking in a separate thread
            def attendance_thread():
                try:
                    # Import your mark_attendance module
                    import mark_attendance
                    
                    if self.attendance_with_confirmation:
                        # Use confirmation mode
                        recognized_name = mark_attendance.mark_attendance_with_confirmation()
                        if recognized_name:
                            # Find student ID for the recognized name
                            student_info = self.students_data[self.students_data['name'] == recognized_name]
                            if not student_info.empty:
                                student_id = student_info.iloc[0]['student_id']
                                # Save to BOTH files
                                self.save_attendance_to_main_csv(student_id, recognized_name, "Present", 95)
                                self.save_attendance_to_daily_csv(student_id, recognized_name, "Present", 95)
                                print(f"✅ Face recognition attendance saved for: {recognized_name}")
                    else:
                        # Use auto mode (original)
                        mark_attendance.mark_attendance()
                        # Auto mode saves to daily CSV, so we need to sync it
                        self.sync_all_daily_to_main()
                    
                    # Update UI
                    self.root.after(0, lambda: self.load_all_data())
                    
                    if recognized_name:
                        self.root.after(0, lambda: self.update_status(
                            f"Attendance marked for {recognized_name}"
                        ))
                    else:
                        self.root.after(0, lambda: self.update_status(
                            "Attendance marked in auto mode"
                        ))
                    
                except ImportError as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Cannot import mark_attendance module: {str(e)}"
                    ))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Attendance marking failed: {str(e)}"
                    ))
            
            # Start attendance marking in separate thread
            thread = threading.Thread(target=attendance_thread)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Attendance marking failed: {str(e)}")
    
    def manual_attendance_entry(self):
        """Manual attendance entry window - Saves to BOTH files"""
        manual_window = tk.Toplevel(self.root)
        manual_window.title("Manual Attendance Entry")
        manual_window.geometry("500x500")
        manual_window.configure(bg=self.colors['white'])
        manual_window.transient(self.root)
        manual_window.grab_set()
        
        # Title
        tk.Label(manual_window, text="📝 Manual Attendance Entry",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(pady=20)
        
        # Student selection
        frame = tk.Frame(manual_window, bg=self.colors['white'])
        frame.pack(pady=10, padx=20, fill='x')
        
        tk.Label(frame, text="Select Student:", 
                font=self.fonts['heading'],
                bg=self.colors['white']).pack(anchor='w', pady=(0, 5))
        
        # Create combo with students
        student_names = [f"{row['student_id']} - {row['name']}" 
                        for _, row in self.students_data.iterrows()]
        
        student_combo = ttk.Combobox(frame, 
                                    values=student_names,
                                    font=self.fonts['body'],
                                    state='readonly',
                                    width=40)
        student_combo.pack(fill='x', pady=(0, 10))
        
        # Status selection
        status_frame = tk.Frame(manual_window, bg=self.colors['white'])
        status_frame.pack(pady=10, padx=20, fill='x')
        
        tk.Label(status_frame, text="Status:", 
                font=self.fonts['heading'],
                bg=self.colors['white']).pack(anchor='w', pady=(0, 5))
        
        status_var = tk.StringVar(value="Present")
        status_radio_frame = tk.Frame(status_frame, bg=self.colors['white'])
        status_radio_frame.pack(fill='x', pady=5)
        
        ttk.Radiobutton(status_radio_frame, text="Present", variable=status_var, 
                       value="Present").pack(side='left', padx=10)
        ttk.Radiobutton(status_radio_frame, text="Absent", variable=status_var, 
                       value="Absent").pack(side='left', padx=10)
        ttk.Radiobutton(status_radio_frame, text="Late", variable=status_var, 
                       value="Late").pack(side='left', padx=10)
        
        # Date and time
        datetime_frame = tk.Frame(manual_window, bg=self.colors['white'])
        datetime_frame.pack(pady=10, padx=20, fill='x')
        
        # Date
        date_frame = tk.Frame(datetime_frame, bg=self.colors['white'])
        date_frame.pack(fill='x', pady=(0, 10))
        
        tk.Label(date_frame, text="Date (YYYY-MM-DD):", 
                font=self.fonts['heading'],
                bg=self.colors['white']).pack(anchor='w', pady=(0, 5))
        
        date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(date_frame, textvariable=date_var, 
                 font=self.fonts['body']).pack(fill='x', pady=(0, 5))
        
        # Time
        time_frame = tk.Frame(datetime_frame, bg=self.colors['white'])
        time_frame.pack(fill='x')
        
        tk.Label(time_frame, text="Time (HH:MM:SS):", 
                font=self.fonts['heading'],
                bg=self.colors['white']).pack(anchor='w', pady=(0, 5))
        
        time_var = tk.StringVar(value=datetime.now().strftime("%H:%M:%S"))
        ttk.Entry(time_frame, textvariable=time_var, 
                 font=self.fonts['body']).pack(fill='x', pady=(0, 5))
        
        # Confidence (optional)
        confidence_frame = tk.Frame(manual_window, bg=self.colors['white'])
        confidence_frame.pack(pady=10, padx=20, fill='x')
        
        tk.Label(confidence_frame, text="Confidence (%):", 
                font=self.fonts['heading'],
                bg=self.colors['white']).pack(anchor='w', pady=(0, 5))
        
        confidence_var = tk.StringVar(value="100")
        ttk.Entry(confidence_frame, textvariable=confidence_var, 
                 font=self.fonts['body']).pack(fill='x')
        
        # Buttons
        button_frame = tk.Frame(manual_window, bg=self.colors['white'])
        button_frame.pack(pady=30, padx=20, fill='x')
        
        def save_manual_attendance():
            """Save manual attendance entry"""
            if not student_combo.get():
                messagebox.showwarning("Select Student", "Please select a student!")
                return
            
            try:
                # Parse selection
                student_id, student_name = student_combo.get().split(" - ", 1)
                status = status_var.get()
                date = date_var.get()
                time = time_var.get()
                confidence = confidence_var.get()
                
                # Validate date and time
                datetime.strptime(date, "%Y-%m-%d")
                datetime.strptime(time, "%H:%M:%S")
                
                # Validate confidence
                try:
                    conf_float = float(confidence)
                    if conf_float < 0 or conf_float > 100:
                        raise ValueError
                except:
                    messagebox.showerror("Invalid Confidence", "Confidence must be between 0 and 100!")
                    return
                
                # Save to BOTH files
                success1 = self.save_attendance_to_main_csv(student_id, student_name, status, conf_float)
                success2 = self.save_attendance_to_daily_csv(student_id, student_name, status, conf_float)
                
                if success1 and success2:
                    messagebox.showinfo("Success", 
                                      f"✅ Attendance saved for {student_name}\nStatus: {status}\nDate: {date}\n\nSaved to:\n- attendance_2026.csv\n- Daily CSV file")
                    
                    # Reload data
                    self.load_all_data()
                    
                    # Close window
                    manual_window.destroy()
                else:
                    messagebox.showerror("Error", "Failed to save attendance!")
                    
            except ValueError as ve:
                if "time data" in str(ve):
                    messagebox.showerror("Invalid Time", "Please enter time in HH:MM:SS format!")
                else:
                    messagebox.showerror("Invalid Date", "Please enter date in YYYY-MM-DD format!")
        
        ttk.Button(button_frame, text="✅ Save Attendance", 
                  command=save_manual_attendance,
                  style='Success.TButton').pack(side='left', padx=5, fill='x', expand=True)
        
        ttk.Button(button_frame, text="❌ Cancel", 
                  command=manual_window.destroy,
                  style='Danger.TButton').pack(side='left', padx=5, fill='x', expand=True)
    
    def export_attendance_csv(self):
        """Export attendance data to CSV file"""
        try:
            if self.attendance_data.empty:
                messagebox.showwarning("No Data", "No attendance data to export!")
                return
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"attendance_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if filename:
                self.attendance_data.to_csv(filename, index=False)
                messagebox.showinfo("Export Successful", 
                                  f"Attendance data exported to:\n{filename}")
                self.update_status(f"Attendance data exported to {os.path.basename(filename)}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Error exporting data: {str(e)}")
    
    def export_students(self):
        """Export students data to CSV file"""
        try:
            if self.students_data.empty:
                messagebox.showwarning("No Data", "No student data to export!")
                return
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"students_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if filename:
                self.students_data.to_csv(filename, index=False)
                messagebox.showinfo("Export Successful", 
                                  f"Student data exported to:\n{filename}")
                self.update_status(f"Student data exported to {os.path.basename(filename)}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Error exporting data: {str(e)}")
    
    def update_student_combo(self):
        """Update student combo box with data from CSV"""
        if self.students_data.empty:
            self.student_combo['values'] = []
            return
        
        student_list = [f"{row['student_id']} - {row['name']}" 
                       for _, row in self.students_data.iterrows()]
        self.student_combo['values'] = student_list
        
        if student_list:
            self.student_combo.current(0)
            self.current_student_id = student_list[0].split(" - ")[0]
    
    def on_student_select(self, event):
        """Handle student selection for analytics"""
        selection = self.student_combo.get()
        if selection:
            student_id = selection.split(" - ")[0]
            self.current_student_id = student_id
            self.update_analytics()
    
    def update_analytics(self, event=None):
        """Update analytics for selected student"""
        if not self.current_student_id:
            return
        
        # Get student attendance data
        student_attendance = self.attendance_data[
            self.attendance_data['student_id'] == self.current_student_id
        ]
        
        if student_attendance.empty:
            self.analytics_text.delete(1.0, tk.END)
            self.analytics_text.insert(1.0, "No attendance data found for this student.")
            return
        
        # Get student info
        student_info = self.students_data[
            self.students_data['student_id'] == self.current_student_id
        ]
        student_name = student_info.iloc[0]['name'] if not student_info.empty else "Unknown"
        
        # Calculate statistics
        total_days = len(student_attendance)
        present_days = len(student_attendance[student_attendance['status'] == 'Present'])
        absent_days = len(student_attendance[student_attendance['status'] == 'Absent'])
        late_days = len(student_attendance[student_attendance['status'] == 'Late'])
        attendance_rate = (present_days / total_days * 100) if total_days > 0 else 0
        
        # Create analytics text
        analytics_text = f"""
        STUDENT ANALYTICS REPORT
        {'='*40}
        
        Student ID: {self.current_student_id}
        Name: {student_name}
        
        Attendance Summary:
        {'-'*40}
        Total Days Recorded: {total_days}
        Present Days: {present_days}
        Absent Days: {absent_days}
        Late Days: {late_days}
        Attendance Rate: {attendance_rate:.1f}%
        
        Recent Attendance:
        {'-'*40}
        """
        
        # Add recent records
        recent = student_attendance.tail(5).iloc[::-1]
        for _, row in recent.iterrows():
            confidence = row.get('confidence', 'N/A')
            if isinstance(confidence, (int, float)):
                confidence = f"{confidence:.1f}%"
            analytics_text += f"{row['date']} {row['time']}: {row['status']} ({confidence})\n"
        
        # Update text widget
        self.analytics_text.delete(1.0, tk.END)
        self.analytics_text.insert(1.0, analytics_text)
        
        # Update graphs
        self.update_student_graphs(student_attendance)
    
    def update_student_graphs(self, student_attendance):
        """Update graphs for student analytics"""
        # Clear previous graphs
        for widget in self.trend_frame.winfo_children():
            widget.destroy()
        for widget in self.distribution_frame.winfo_children():
            widget.destroy()
        for widget in self.monthly_frame.winfo_children():
            widget.destroy()
        
        # Create graphs
        self.create_attendance_trend(student_attendance)
        self.create_attendance_distribution(student_attendance)
        self.create_monthly_attendance(student_attendance)
    
    def create_attendance_trend(self, student_attendance):
        """Create attendance trend graph"""
        try:
            fig, ax = plt.subplots(figsize=(6, 4))
            
            # Convert date column to datetime
            student_attendance = student_attendance.copy()
            student_attendance['date'] = pd.to_datetime(student_attendance['date'])
            
            # Group by date and status
            daily_attendance = student_attendance.groupby(['date', 'status']).size().unstack(fill_value=0)
            
            colors = {'Present': self.colors['success'], 
                     'Absent': self.colors['danger'],
                     'Late': self.colors['warning']}
            
            for status, color in colors.items():
                if status in daily_attendance.columns:
                    ax.plot(daily_attendance.index, daily_attendance[status], 
                           marker='o', color=color, linewidth=2, label=status)
            
            ax.set_title('Attendance Trend', fontweight='bold')
            ax.set_xlabel('Date')
            ax.set_ylabel('Count')
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            # Embed in Tkinter
            canvas = FigureCanvasTkAgg(fig, self.trend_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill='both', expand=True)
        except Exception as e:
            print(f"Error creating trend graph: {e}")
    
    def create_attendance_distribution(self, student_attendance):
        """Create attendance distribution pie chart"""
        try:
            fig, ax = plt.subplots(figsize=(6, 4))
            
            # Count status
            status_counts = student_attendance['status'].value_counts()
            
            colors = [self.colors['success'], self.colors['danger'], self.colors['warning']]
            ax.pie(status_counts.values, labels=status_counts.index,
                  autopct='%1.1f%%', colors=colors[:len(status_counts)])
            ax.set_title('Attendance Distribution', fontweight='bold')
            
            # Embed in Tkinter
            canvas = FigureCanvasTkAgg(fig, self.distribution_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill='both', expand=True)
        except Exception as e:
            print(f"Error creating distribution graph: {e}")
    
    def create_monthly_attendance(self, student_attendance):
        """Create monthly attendance bar chart"""
        try:
            fig, ax = plt.subplots(figsize=(6, 4))
            
            # Convert date column to datetime
            student_attendance = student_attendance.copy()
            student_attendance['date'] = pd.to_datetime(student_attendance['date'])
            
            # Extract month-year
            student_attendance['month'] = student_attendance['date'].dt.to_period('M')
            
            # Group by month and status
            monthly_attendance = student_attendance.groupby(['month', 'status']).size().unstack(fill_value=0)
            
            # Create stacked bar chart
            bottom = None
            colors = {'Present': self.colors['success'], 
                     'Absent': self.colors['danger'],
                     'Late': self.colors['warning']}
            
            for status, color in colors.items():
                if status in monthly_attendance.columns:
                    if bottom is None:
                        ax.bar(monthly_attendance.index.astype(str), monthly_attendance[status], 
                              color=color, label=status)
                        bottom = monthly_attendance[status]
                    else:
                        ax.bar(monthly_attendance.index.astype(str), monthly_attendance[status], 
                              bottom=bottom, color=color, label=status)
                        bottom = bottom + monthly_attendance[status]
            
            ax.set_title('Monthly Attendance', fontweight='bold')
            ax.set_xlabel('Month')
            ax.set_ylabel('Count')
            ax.legend()
            ax.grid(True, alpha=0.3, axis='y')
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            # Embed in Tkinter
            canvas = FigureCanvasTkAgg(fig, self.monthly_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill='both', expand=True)
        except Exception as e:
            print(f"Error creating monthly graph: {e}")
    
    def show_student_profile(self, event):
        """Show student profile in dialog"""
        selection = self.students_table.selection()
        if selection:
            item = self.students_table.item(selection[0])
            student_id = item['values'][0]
            self.show_student_details_by_id(student_id)
    
    def show_attendance_details(self, event):
        """Show detailed attendance for selected record"""
        selection = self.attendance_table.selection()
        if selection:
            item = self.attendance_table.item(selection[0])
            student_id = item['values'][0]
            self.show_student_details_by_id(student_id)
    
    def show_student_details_by_id(self, student_id):
        """Show student details by ID"""
        # Create details window
        details_window = tk.Toplevel(self.root)
        details_window.title(f"Student Details - {student_id}")
        details_window.geometry("800x600")
        details_window.configure(bg=self.colors['white'])
        details_window.transient(self.root)
        
        # Get student data
        student_info = self.students_data[self.students_data['student_id'] == student_id]
        if student_info.empty:
            tk.Label(details_window, text="Student not found!", 
                    font=self.fonts['heading'],
                    bg=self.colors['white']).pack(pady=50)
            return
        
        student = student_info.iloc[0]
        
        # Header
        header_frame = tk.Frame(details_window, bg=self.colors['primary'], height=120)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="🎓", font=('Segoe UI', 36),
                bg=self.colors['primary'], fg='white').pack(side='left', padx=30)
        
        info_frame = tk.Frame(header_frame, bg=self.colors['primary'])
        info_frame.pack(side='left', fill='y', pady=20)
        
        tk.Label(info_frame, text=student['name'], 
                font=('Segoe UI', 20, 'bold'),
                bg=self.colors['primary'], fg='white').pack(anchor='w')
        
        details = f"ID: {student_id} • Class: {student.get('class', 'N/A')} • Section: {student.get('section', 'N/A')}"
        tk.Label(info_frame, text=details,
                font=self.fonts['body'],
                bg=self.colors['primary'], fg=self.colors['light']).pack(anchor='w', pady=(5, 0))
        
        # Content
        content_frame = tk.Frame(details_window, bg=self.colors['white'], padx=30, pady=30)
        content_frame.pack(fill='both', expand=True)
        
        # Attendance statistics
        attendance_data = self.attendance_data[self.attendance_data['student_id'] == student_id]
        
        if not attendance_data.empty:
            total = len(attendance_data)
            present = len(attendance_data[attendance_data['status'] == 'Present'])
            absent = len(attendance_data[attendance_data['status'] == 'Absent'])
            late = len(attendance_data[attendance_data['status'] == 'Late'])
            rate = (present / total * 100) if total > 0 else 0
            
            stats_text = f"""
            Attendance Summary:
            Total Records: {total}
            Present: {present}
            Absent: {absent}
            Late: {late}
            Attendance Rate: {rate:.1f}%
            
            Last Attendance: {attendance_data.iloc[-1]['date'] if len(attendance_data) > 0 else 'N/A'}
            """
            
            tk.Label(content_frame, text=stats_text,
                    font=self.fonts['mono'],
                    bg=self.colors['white'],
                    justify='left').pack(anchor='w', pady=(0, 20))
            
            # Recent attendance table
            table_frame = tk.Frame(content_frame, bg=self.colors['white'])
            table_frame.pack(fill='both', expand=True)
            
            columns = ("Date", "Time", "Status", "Confidence")
            tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)
            
            for col in columns:
                tree.heading(col, text=col)
                tree.column(col, width=100, anchor='center')
            
            # Add data (newest first)
            for _, row in attendance_data.tail(10).iloc[::-1].iterrows():
                confidence = row.get('confidence', 'N/A')
                if isinstance(confidence, (int, float)):
                    confidence = f"{confidence:.1f}%"
                tree.insert("", "end", values=(
                    row['date'], 
                    row['time'], 
                    row['status'],
                    confidence
                ))
            
            scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
        else:
            tk.Label(content_frame, text="No attendance records found for this student.",
                    font=self.fonts['body'],
                    bg=self.colors['white']).pack(pady=50)
    
    def generate_student_report(self):
        """Generate student report"""
        if not self.current_student_id:
            messagebox.showwarning("No Selection", "Please select a student first!")
            return
        
        # Get student info
        student_info = self.students_data[self.students_data['student_id'] == self.current_student_id]
        if student_info.empty:
            messagebox.showwarning("Student Not Found", "Selected student not found!")
            return
        
        student = student_info.iloc[0]
        
        # Create report window
        report_window = tk.Toplevel(self.root)
        report_window.title(f"Student Report - {student['name']}")
        report_window.geometry("600x400")
        report_window.configure(bg=self.colors['white'])
        
        # Header
        tk.Label(report_window, text=f"Student Report: {student['name']}",
                font=self.fonts['title'],
                bg=self.colors['white'],
                fg=self.colors['primary']).pack(pady=20)
        
        # Report content
        report_frame = tk.Frame(report_window, bg=self.colors['white'], padx=30)
        report_frame.pack(fill='both', expand=True)
        
        # Get attendance data
        attendance_data = self.attendance_data[self.attendance_data['student_id'] == self.current_student_id]
        
        if not attendance_data.empty:
            total = len(attendance_data)
            present = len(attendance_data[attendance_data['status'] == 'Present'])
            absent = len(attendance_data[attendance_data['status'] == 'Absent'])
            late = len(attendance_data[attendance_data['status'] == 'Late'])
            rate = (present / total * 100) if total > 0 else 0
            
            report_text = f"""
            Student Information:
            --------------------
            ID: {self.current_student_id}
            Name: {student['name']}
            Class: {student.get('class', 'N/A')}
            Section: {student.get('section', 'N/A')}
            Registration Date: {student.get('registration_date', 'N/A')}
            
            Attendance Statistics:
            ----------------------
            Total Attendance Records: {total}
            Present: {present}
            Absent: {absent}
            Late: {late}
            Attendance Rate: {rate:.1f}%
            
            Period: All Time
            Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        else:
            report_text = f"""
            Student Information:
            --------------------
            ID: {self.current_student_id}
            Name: {student['name']}
            Class: {student.get('class', 'N/A')}
            Section: {student.get('section', 'N/A')}
            Registration Date: {student.get('registration_date', 'N/A')}
            
            Attendance Statistics:
            ----------------------
            No attendance records found.
            
            Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        
        report_text_widget = tk.Text(report_frame,
                                    font=self.fonts['mono'],
                                    bg=self.colors['white'],
                                    relief='flat',
                                    wrap='word')
        report_text_widget.insert(1.0, report_text)
        report_text_widget.config(state='disabled')
        report_text_widget.pack(fill='both', expand=True)
        
        # Export button
        button_frame = tk.Frame(report_window, bg=self.colors['white'])
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="📄 Export Report",
                  command=lambda: self.export_report(student, attendance_data),
                  style='Primary.TButton').pack(side='left', padx=5)
        
        ttk.Button(button_frame, text="Close",
                  command=report_window.destroy,
                  style='Light.TButton').pack(side='left', padx=5)
    
    def export_report(self, student, attendance_data):
        """Export student report to CSV"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"report_{student['name']}_{datetime.now().strftime('%Y%m%d')}.csv"
            )
            
            if filename:
                # Create report DataFrame
                if not attendance_data.empty:
                    report_df = attendance_data.copy()
                else:
                    report_df = pd.DataFrame(columns=['date', 'time', 'status', 'confidence'])
                
                # Add student info as first row
                student_info = pd.DataFrame([{
                    'Student ID': student['student_id'],
                    'Name': student['name'],
                    'Class': student.get('class', ''),
                    'Section': student.get('section', ''),
                    'Total Records': len(attendance_data),
                    'Present': len(attendance_data[attendance_data['status'] == 'Present']),
                    'Absent': len(attendance_data[attendance_data['status'] == 'Absent']),
                    'Late': len(attendance_data[attendance_data['status'] == 'Late']),
                    'Attendance Rate': f"{(len(attendance_data[attendance_data['status'] == 'Present']) / len(attendance_data) * 100) if len(attendance_data) > 0 else 0:.1f}%"
                }])
                
                # Save to CSV
                student_info.to_csv(filename, index=False, mode='w')
                report_df.to_csv(filename, index=False, mode='a', header=False)
                
                messagebox.showinfo("Export Successful", 
                                  f"Report exported to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Error exporting report: {str(e)}")

def main():
    root = tk.Tk()
    
    # Set window properties
    root.title("AcademiaFace - Institute Attendance Management System")
    
    # Center window on screen
    window_width = 1600
    window_height = 900
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    center_x = int(screen_width/2 - window_width/2)
    center_y = int(screen_height/2 - window_height/2)
    
    root.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
    
    # Create application
    app = ProfessionalAttendanceSystem(root)
    
    # Run main loop
    root.mainloop()

if __name__ == "__main__":
    main()