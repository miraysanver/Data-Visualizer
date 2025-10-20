from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, QListWidget, QListWidgetItem, QLineEdit, QColorDialog, QComboBox, QInputDialog, QCheckBox
import os 
import json
import re
import itertools
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt 
from matplotlib.figure import Figure 
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.ticker import FuncFormatter


class TelemetryVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Telemetry Data Visualizer")
        self.setGeometry(100,100,450,300)

        self.df = None # DataFrame to hold the loaded telemetry data (initially None)
        self.layout = QVBoxLayout() # Main vertical layout that holds all widgets in this widget

        # Label to show selected file or status messages
        self.label = QLabel("No file selected yet.")
        self.layout.addWidget(self.label)

        # Button to open a file dialog and select a data file
        self.button = QPushButton("Select Data File")
        self.button.clicked.connect(self.select_file)
        self.layout.addWidget(self.button)
       
        # Horizontal layout to contain lists (columns and markers) side-by-side
        lists_layout = QHBoxLayout()
        self.layout.addLayout(lists_layout)

        # Available numeric variables/columns list
        column_layout = QVBoxLayout()
        self.column_label = QLabel("Select variable(s).")
        column_layout.addWidget(self.column_label)
        self.column_list =QListWidget()
        # Allow multiple selection for plotting multiple variables
        self.column_list.setSelectionMode(QListWidget.MultiSelection) 
        column_layout.addWidget(self.column_list) 
        lists_layout.addLayout(column_layout)

        # Marker selection for variables
        self.marker_layout = QVBoxLayout()
        self.marker_label = QLabel("Select marker for each variable.")
        self.marker_layout.addWidget(self.marker_label)

        self.marker_list = QListWidget()
        # Allow multiple selection so user can pick markers for each variable
        self.marker_list.setSelectionMode(QListWidget.MultiSelection)
        self.marker_layout.addWidget(self.marker_list)
        lists_layout.addLayout(self.marker_layout)

        # Predefined marker symbols and human-readable names for the GUI
        self.marker_symbols = ['.','o','v','^','<','>','1','2','3','4','8','s','p','P','*','h','H','+','x','X','D','d']
        self.marker_names = ['Point','Circle','Triangle Down', 'Triangle Up','Triangle Left','Triangle Right', 'Tri Down','Tri Up','Tri Left','Tri Right','Octagon','Square','Pentagon','Plus (filled)','Star','Hexagon1','Hexagon2','Plus','x','x (filled)','Diamond','Thin Diamond']

        for name in self.marker_names:
            self.marker_list.addItem(name)

        # Time selection inputs (start and end) placed horizontally
        time_layout = QHBoxLayout()
        self.time_label = QLabel("Enter start and end time (optional).")
        self.layout.addWidget(self.time_label)

        self.start_time_input = QLineEdit()
        self.start_time_input.setPlaceholderText("Start time")
        time_layout.addWidget(self.start_time_input)

        self.end_time_input = QLineEdit()
        self.end_time_input.setPlaceholderText("End time")
        time_layout.addWidget(self.end_time_input)
        # Add the horizontal time inputs to the main layout
        self.layout.addLayout(time_layout)

        # Legend controls: checkbox and position selection placed horizontally
        legend_layout = QHBoxLayout()
        self.legend_checkbox = QCheckBox("Show Legend")
        self.legend_checkbox.setChecked(True) 
        # When legend checkbox changes, redraw the graph to reflect the change 
        self.legend_checkbox.stateChanged.connect(self.draw_graph)
        legend_layout.addWidget(self.legend_checkbox)

        # Vertical layout for legend label + combo (so label sits above combo)
        legend_label_layout = QVBoxLayout()
        self.legend_position_label = QLabel("Select legend location.")
        legend_label_layout.addWidget(self.legend_position_label)

        # Combo box offering legend placement options
        self.legend_position_combo = QComboBox()
        self.legend_position_combo.addItems(["Inside", "Right Outside","Left Outside", "Below Outside",])
        legend_label_layout.addWidget(self.legend_position_combo)
        # Add the label+combo vertical layout to the main legend horizontal layout
        legend_layout.addLayout(legend_label_layout)
        self.layout.addLayout(legend_layout)

        # Secondary axis selection: defaults to "None" and is filled after file load
        self.secondary_axis_label = QLabel("Select data for secondary axis.")
        self.secondary_axis_combo = QComboBox()
        self.secondary_axis_combo.addItem("None")
        self.layout.addWidget(self.secondary_axis_label)
        self.layout.addWidget(self.secondary_axis_combo)

        # Title and X-axis label inputs placed horizontally
        title_layout = QHBoxLayout()
        self.title_input = QLineEdit(self)
        self.title_input.setPlaceholderText("Enter graph title (optional)")
        title_layout.addWidget(self.title_input)

        self.xlabel_input = QLineEdit(self)
        self.xlabel_input.setPlaceholderText("Enter X-axis label (optional)")
        title_layout.addWidget(self.xlabel_input)
        self.layout.addLayout(title_layout)

        # Font size label explaining behavior (leave empty to use defaults)
        self.fontsize_input_label = QLabel("Set font size (leave empty to use default.)")
        self.layout.addWidget(self.fontsize_input_label)

        # Font size inputs
        size_layout = QHBoxLayout()
        self.label_size_input = QLineEdit()
        self.label_size_input.setPlaceholderText("Font size for title and X-axis label")
        size_layout.addWidget(self.label_size_input)

        self.fontsize_input = QLineEdit()
        self.fontsize_input.setPlaceholderText("Font size for numbers and variables. ")
        size_layout.addWidget(self.fontsize_input)
        self.layout.addLayout(size_layout)

        # Button to choose a specific plot line color via a QColorDialog
        self.line_color_button = QPushButton("Choose Plot Line Color")
        self.line_color_button.clicked.connect(self.choose_plot_line_color)
        self.layout.addWidget(self.line_color_button)
        self.line_color = None

        # Button to trigger plotting of selected columns
        self.plot_button = QPushButton("Plot Selected Column")
        self.plot_button.clicked.connect(self.plot_selected_column) 
        self.layout.addWidget(self.plot_button)

        # Inputs for adding vertical event lines (times + optional labels)
        line_layout = QHBoxLayout()
        self.line_time_label = QLabel("To enter multiple times or labels, separate each with a comma.")
        self.layout.addWidget(self.line_time_label)
        self.input_line = QLineEdit() 
        self.input_line.setPlaceholderText("Enter vertical line time(s), e.g 1, 5, 10")
        line_layout.addWidget(self.input_line)

        self.event_input = QLineEdit() 
        self.event_input.setPlaceholderText("Enter event label") 
        line_layout.addWidget(self.event_input)
        self.layout.addLayout(line_layout)

        # Font size for vertical line labels
        self.vertical_label_font_label = QLabel("Enter font size for vertical line labels (optional)")
        self.layout.addWidget(self.vertical_label_font_label)
        self.vertical_label_font_input = QLineEdit()
        self.vertical_label_font_input.setPlaceholderText("e.g. 12, leave empty for default")
        self.layout.addWidget(self.vertical_label_font_input)

        # Vertical line style + color selection in one horizontal row
        line_style_layout = QHBoxLayout()
        self.line_style_label = QLabel("Select vertical line style.")
        self.layout.addWidget(self.line_style_label)
        self.line_style_combo = QComboBox()
        self.line_style_combo.addItems([
            "Dotted ( : )",
            "Dashed ( -- )",
            "Dash-dot ( -. )",
            "Solid ( - )"  
        ])
        line_style_layout.addWidget(self.line_style_combo)

        self.color_button = QPushButton("Choose Vertical Line Color")
        self.color_button.clicked.connect(self.choose_vertical_line_color)
        line_style_layout.addWidget(self.color_button)
        self.layout.addLayout(line_style_layout)

        self.selected_color = None 

        # Button to add manual vertical lines
        self.manuel_line_button = QPushButton("Add Vertical Line")
        self.manuel_line_button.clicked.connect(self.add_manuel_line) 
        self.layout.addWidget(self.manuel_line_button) 

        # Format selection and save button for exporting the plotted graph
        self.format_combo_label = QLabel("Select format to save the graph.")
        self.layout.addWidget(self.format_combo_label)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "SVG", "PDF", "EPS"])
        self.layout.addWidget(self.format_combo)

        self.save_button = QPushButton("Save graph")
        self.save_button.clicked.connect(self.save_graph)
        self.layout.addWidget(self.save_button)

        # Keep last plotted column(s) so save/export can reference them
        self.last_selected_column = None 

        # Update secondary axis combo when selected columns change
        self.column_list.itemSelectionChanged.connect(self.update_secondary_axis_combo)
        
        # Apply the main layout to the widget
        self.setLayout(self.layout)

    def update_secondary_axis_combo(self):
        """
        Updates the secondary axis dropdown menu based on currently selected columns.
        1. Gets the list of currently selected columns from the primary column list.
        2. Clears all items in the secondary axis combo box.
        3. Adds a default 'None' option to indicate no secondary axis.
        4. Adds all selected column names as options for the secondary axis.
        """
        selected_items = self.column_list.selectedItems()
        self.secondary_axis_combo.clear()
        self.secondary_axis_combo.addItem("None")
        for item in selected_items:
            self.secondary_axis_combo.addItem(item.text())

    def load_json_safely(self, file_path):
        """
        Loads a JSON file safely, attempting to handle common formatting errors.
        1. Tries to load the JSON normally using json.load().
        2. If a JSONDecodeError occurs (e.g., due to trailing commas), reads the file as a string.
        3. Removes trailing commas before closing brackets using regex.
        4. Tries to load the corrected string as JSON again.
        5. Returns the loaded JSON object if successful, or None if all attempts fail.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data
        except json.JSONDecodeError:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            content = re.sub(r",\s*([\]}])", r"\1", content)
        try:
            data = json.loads(content)
            return data
        except Exception as e:
            print(f"Failed to load Json.")
            return None

    def normalize_json_to_df(self,data):
        """
        Converts JSON data into a pandas DataFrame for easier plotting.
        1. Checks if the data is a dictionary:
            - Finds the first key whose value is a list.
            - If such a key exists, normalizes the data under that key.
            - Otherwise, normalizes the entire dictionary.
        2. If the data is a list, normalizes it directly.
        3. Attempts to convert all columns to numeric types where possible.
            - Columns that cannot be converted are left as-is.
        4. Returns the resulting DataFrame.
        """
        df = pd.DataFrame()
        if isinstance(data,dict):
            possible_key = next((k for k, v in data.items() if isinstance(v,list)), None)
            if possible_key:
                df = pd.json_normalize(data[possible_key])
            else:
                 df = pd.json_normalize(data)

        elif isinstance(data,list):
             df = pd.json_normalize(data)
        for col in df.columns:
            try:
                df[col] = pd.to_numeric(df[col])
            except ValueError:
                pass  # Columns that cannot be converted remain unchanged 
        return df

    def select_file(self):
        """
        Opens a file dialog for the user to select a telemetry data file (JSON or CSV),
        loads the selected file into a pandas DataFrame, and updates the GUI elements
        (such as the column list and status label) accordingly.
        """
        # Open a file dialog allowing the user to choose a telemetry data file
        # The dialog filters files to only show CSV and JSON formats        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Data File",
            "",
            "Data Files (*.csv *.json)"
        )
        if not file_path:
            return

        try:
            # If the selected file has a .csv extension, load it into a pandas DataFrame
            if file_path.lower().endswith(".csv"):
                self.df = pd.read_csv(file_path)
                self.label.setText(f"CSV file loaded: {file_path}")

            # If the selected file has a .json extension, safely load and normalize it
            elif file_path.lower().endswith(".json"):
                # Safely load the JSON data and handle any malformed structure
                data = self.load_json_safely(file_path)
                if data is None:
                   raise ValueError("Invalid JSON file format.")
                # Convert nested JSON data into a flat pandas DataFrame
                self.df = self.normalize_json_to_df(data)
                self.label.setText(f"JSON file loaded: {file_path}")

            # If the file is neither CSV nor JSON, raise an error
            else:
                raise ValueError("Unsupported file type.")

            # Select only numeric columns from the DataFrame to make them plottable
            numeric_df = self.df.select_dtypes(include =['number'])
            # Clear any previously displayed column names in the GUI list
            self.column_list.clear()

            # Populate the list widget with names of numeric columns
            for col in numeric_df.columns:
                self.column_list.addItem(col)     
            if numeric_df.empty:
                self.label.setText("No numeric columns found to plot.")
            else:
                self.label.setText("Please select a numeric column to plot.")
          
        except Exception as e:
            self.label.setText(f"Error loading file {e}")

    def plot_selected_column(self):
        """
        Plots the user-selected telemetry data columns from the loaded dataset.
        Handles time range filtering, input validation, and passes the parameters
        to the graph drawing function for visualization.
        """
        if self.df is None:
           self.label.setText("No data loaded.")
           return
 
        # Retrieve the list of items selected by the user from the GUI list
        selected_items = self.column_list.selectedItems()

        if not selected_items: 
            self.label.setText("Please select at least one variable.")
            return

        # --- TIME FILTER VALIDATION ---
        # Convert user input for start and end times into integers
        # If the fields are empty, use default values (start = 0, end = full length of dataset) 
        try: 
            start_time = int(self.start_time_input.text()) if self.start_time_input.text() else 0 
            end_time = int(self.end_time_input.text()) if self.end_time_input.text() else len(self.df)
        except ValueError:
            self.label.setText("Invalid start or end time.")
            return
        
        # Retrieve the custom plot title entered by the user (optional)
        title_text = self.title_input.text()

        # --- GRAPH PLOTTING ---
        # Call the draw_graph() function with the user-selected parameters
        # It will handle data slicing, event marking, and visualization
        self.draw_graph(selected_items=selected_items,
                    start_time=start_time,
                    end_time=end_time,
                    vertical_lines=None,
                    event_labels=None,
                    show=True,
                    title=title_text
                    )

        self.last_selected_column = [item.text() for item in selected_items] 
 
    def draw_graph(self, selected_items=None, start_time=None, end_time=None,
               vertical_lines=None, event_labels=None, markevery=None, show=True, title= None):
        """
        Draws a customizable graph based on the selected telemetry data columns.
        Supports multiple customization options such as line styles, markers, secondary axes,
        vertical event lines, font sizes, legends, and axis labeling.
        """
        # Ensure that a dataset is loaded before attempting to draw a graph
        if self.df is None:
            self.label.setText("No data loaded.")
            return

        if selected_items is None:
            selected_items = self.column_list.selectedItems()

        # Convert a single string input into a list for consistency
        if isinstance(selected_items, str):
            selected_items = [selected_items]

        if not selected_items:
            self.label.setText("Please select at least one variable.")
            return

        # Extract column names (from QListWidgetItems or direct strings)
        columns = []
        for it in selected_items:
            if isinstance(it, str): 
                columns.append(it)
            else:                      
                columns.append(it.text())
        
        # --- TIME RANGE VALIDATION ---
        # Determine start and end indices for plotting, using user inputs or defaults
        try:
            start_time = int(start_time) if start_time is not None else (int(self.start_time_input.text()) if self.start_time_input.text() else 0)
            end_time = int(end_time) if end_time is not None else (int(self.end_time_input.text()) if self.end_time_input.text() else len(self.df))
        except ValueError:
            self.label.setText("Invalid start or end time.")
            return

        # --- STYLE SETTINGS ---
        # Define available line colors and styles for user selection
        colors = ['red','blue','green','purple','orange','cyan','magenta','brown','gray','olive','pink']
        style_map = {
            "Dotted ( : )": ":",
            "Dashed ( -- )": "--",
            "Dash-dot ( -. )": "-.",
            "Solid ( - )": "-"
        }
        # Retrieve user-selected markers
        selected_markers = [itm.text() for itm in self.marker_list.selectedItems()]

        # Create a new figure and the primary axis
        fig, ax1 = plt.subplots()
        ax2 = None  # Will hold the secondary Y-axis if used
        plotted_labels = set() # Track unique labels for legend handling

        # Get the column selected for the secondary Y-axis
        selected_secondary = self.secondary_axis_combo.currentText() if hasattr(self, 'secondary_axis_combo') else "None"

        # --- FONT AND LABEL SETTINGS ---
        # Get font sizes and custom label texts from user inputs
        tick_fontsize = None
        if hasattr(self, 'fontsize_input') and self.fontsize_input.text():
            try:
                tick_fontsize = int(self.fontsize_input.text())
            except ValueError:
                self.label.setText("Invalid font size, using default.")
                tick_fontsize = None

        label_fontsize = self.label_size_input.text().strip() if hasattr(self, 'label_size_input') else ""
        title_text = self.title_input.text().strip() if hasattr(self, 'title_input') else ""
        xlabel_text = self.xlabel_input.text().strip() if hasattr(self, 'xlabel_input') else ""

        # Apply title and X-axis labels with the chosen font size
        if label_fontsize.isdigit():
            fs = int(label_fontsize)
            ax1.set_title(title_text if title_text else "", fontsize=fs)
            ax1.set_xlabel(xlabel_text if xlabel_text else "", fontsize=fs)
        else:
            ax1.set_title(title_text if title_text else "")
            ax1.set_xlabel(xlabel_text if xlabel_text else "")

        # --- PLOTTING EACH SELECTED COLUMN ---
        for idx, column in enumerate(columns):
            if column not in self.df.columns:
                continue
            column_data = self.df[column]
            if not pd.api.types.is_numeric_dtype(column_data):
                continue
            if column_data.dropna().empty:
                continue

            # Slice data based on the selected time window
            data = column_data.values
            filtered_data = data[start_time:end_time + 1]
            x_axis = range(start_time, start_time + len(filtered_data))

            # Assign a marker if selected
            marker = None
            if idx < len(selected_markers):
                try:
                    marker = self.marker_symbols[self.marker_names.index(selected_markers[idx])]
                except ValueError:
                    marker = None

            # Determine marker frequency based on dataset length
            total_markers = 5
            data_length = len(filtered_data)
            marker_freq = max(1, data_length // total_markers)

            # Assign color and axis (primary or secondary)
            plot_color = self.line_color if getattr(self, 'line_color', None) else colors[idx % len(colors)]
            if column == selected_secondary and selected_secondary != "None":
                if ax2 is None:
                    ax2 = ax1.twinx()
                ax_plot = ax2
            else:
                ax_plot = ax1

            # Prevent duplicate labels in the legend
            label_to_use = column if column not in plotted_labels else ""
            if label_to_use:
                plotted_labels.add(column)

            # Plot the data on the selected axis
            ax_plot.plot(x_axis, filtered_data, label=label_to_use, color=plot_color, marker=marker, markevery=marker_freq)

        # --- VERTICAL LINES ---
        vlabel_fs = None
        # Try to read a custom font size for vertical labels if the related input exists
        if hasattr(self, 'vertical_label_font_input') and self.vertical_label_font_input.text():
            try:
                vlabel_fs = int(self.vertical_label_font_input.text())
            except ValueError:
                # If font size input is invalid, notify the user and use the default font size
                self.label.setText("Invalid font size for vertical labels, using default.")
                vlabel_fs = None

        # Base offset for label positioning below the X-axis
        y_offset = -0.02  
        xlabel_shifted = False

        # Retrieve current X-axis tick positions to help with overlap detection
        xticks = ax1.get_xticks()

        if vertical_lines:
            # Determine the selected line style
            selected_style = style_map.get(self.line_style_combo.currentText(), ":") if hasattr(self, 'line_style_combo') else ":"
            for i, x in enumerate(vertical_lines):
                vlabel = event_labels[i] if event_labels and i < len(event_labels) else None # Draw the vertical line on the primary axis
                vcolor = self.selected_color if getattr(self, 'selected_color', None) else colors[i % len(colors)] # Determine the color for each vertical line 
                ax1.axvline(x=x, color=vcolor, linestyle=selected_style, alpha=0.5, label=vlabel) # Draw the vertical line on the primary axis

                # Detect if the label would overlap with nearby X-ticks and shift it lower if necessary
                if vlabel:
                    if any(abs(x - xtick) < (ax1.get_xlim()[1] - ax1.get_xlim()[0])*0.02 for xtick in xticks):
                        y_offset = -0.06 
                        xlabel_shifted = True
                else:
                    y_offset = -0.02 

                # Display event labels below the X-axis 
                ax1.text(x, y_offset, vlabel,
                 rotation=0,
                 horizontalalignment='center',
                 verticalalignment='top',
                 color="black",
                 fontsize=vlabel_fs,
                 transform=ax1.get_xaxis_transform())

            # Add extra space for the X-axis label if event labels were shifted downward
            if xlabel_shifted:
                ax1.xaxis.labelpad += 10

        # --- LEGEND HANDLING ---
        # Combine legend items from both primary and secondary axes if present.
        lines, labels = ax1.get_legend_handles_labels()
        if ax2:
            l2, lab2 = ax2.get_legend_handles_labels()
            lines += l2
            labels += lab2

        # Remove duplicate entries to keep the legend clean and readable
        unique_lines = []
        unique_labels = []
        seen = set()
        for h, l in zip(lines, labels):
            if l and l not in seen:
                seen.add(l)
                unique_lines.append(h)
                unique_labels.append(l)

        # --- SECONDARY AXIS FORMATTING ---
        # Align positive and negative tick labels visually on the secondary axis
        if ax2 is not None:

            def format_ticks(x, pos):
                s = f"{x:,.2f}".replace("-", "−") # Replace minus sign with longer dash for better visibility
                if x >= 0:
                    s = " " + s
                return s

            ax2.yaxis.set_major_formatter(FuncFormatter(format_ticks))

            # Draw the canvas first to get accurate label sizes
            fig = plt.gcf()
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            widths = [
                lbl.get_window_extent(renderer=renderer).width
                for lbl in ax2.get_yticklabels() if lbl.get_text()
            ]
            max_px = max(widths) if widths else 0

            # Set right margin to 0.90 so that labels don't overflow the figure
            plt.subplots_adjust(right=0.90)

            # Keep the secondary axis spine fixed at the right
            ax2.spines['right'].set_position(('axes', 1.0))

            # Pad controls distance from axis; prevents overlap with figure edge
            ax2.tick_params(axis='y', pad=8)

            # Positive and negative numbers get slightly different horizontal positions to improve readability
            def align_labels(event=None):
                for label in ax2.get_yticklabels():
                    label.set_horizontalalignment('left')
                    label.set_transform(ax2.get_yaxis_transform())
                    text = label.get_text() or ""
                    if text.startswith("−"):
                        label.set_x(1.01) # negative numbers slightly left
                    else:
                        label.set_x(1.015) # negative numbers slightly left

            # Apply alignment initially and on resize
            align_labels()
            fig.canvas.mpl_connect("resize_event", align_labels)

            # --- SMART LEFT SHIFT FOR SECONDARY AXIS LABELS ---
            # This block ensures that if the secondary Y-axis labels or the axis label
            # overflow the right side of the figure, the entire plot is shifted left
            # just enough so that everything is visible without touching the left margin.

            # Get the bounding box of the secondary Y-axis including tick labels and label
            bbox = ax2.get_tightbbox(renderer)
            bbox_norm = bbox.transformed(fig.transFigure.inverted())

            # Calculate overflow on the right and left
            overflow_right = bbox_norm.x1 - 1.0 # How much the labels extend beyond the figure
            overflow_left = 0.0 - bbox_norm.x0 # In case labels extend past the left (usually 0)
        
            if overflow_right > 0 or overflow_left > 0:
                pos = ax1.get_position() # Get current position of the primary axis
            
                # Move the plot left only by the overflow amount
                # Ensure that there is always a minimal left margin (0.08)
                move_amount = overflow_right
                new_left = max(0.08, pos.x0 - move_amount)  # min sol boşluk 0.01
                ax1.set_position([new_left, pos.y0, pos.width, pos.height])



        # --- LEGEND POSITIONING OPTIONS ---
        # Place the legend inside or outside the plot area depending on user selection.
        if self.legend_checkbox.isChecked():
            legend_choice = self.legend_position_combo.currentText() if hasattr(self, 'legend_position_combo') else 'Inside'
            if legend_choice == "Inside":
                ax1.legend(unique_lines, unique_labels, loc="best")
            elif legend_choice == "Right Outside":
                plt.subplots_adjust(right=0.75)
                ax1.legend(unique_lines, unique_labels, loc="center left", bbox_to_anchor=(1,0.5))
            elif legend_choice == "Left Outside":
                plt.subplots_adjust(left=0.25)
                ax1.legend(unique_lines, unique_labels, loc="center right", bbox_to_anchor=(-0.1,0.5))
            elif legend_choice == "Below Outside":
                plt.subplots_adjust(bottom=0.25)
                ax1.legend(unique_lines, unique_labels, loc="upper center", bbox_to_anchor=(0.5,-0.15))
            else:
                ax1.legend(unique_lines, unique_labels, loc="best")
        else:
            # Remove legend if the checkbox is unchecked
            if ax1.get_legend():
                ax1.get_legend().remove()

        # --- LABEL CONFIGURATION ---
        # Set axis labels dynamically depending on selected primary and secondary columns.
        # Primary columns appear on the left Y-axis, secondary on the right.
        primary_columns = [col for col in columns if col != selected_secondary]
        if primary_columns:
            max_per_line = 4 # Display up to 4 column names per line to maintain readability
            lines = [", ".join(primary_columns[i:i+max_per_line]) for i in range(0, len(primary_columns), max_per_line)]
            ax1.set_ylabel("\n ".join(lines), fontsize=tick_fontsize if tick_fontsize else None)
        else:
            ax1.set_ylabel()

        # Label for secondary Y-axis 
        if ax2 is not None and selected_secondary != "None":
            ax2.set_ylabel(selected_secondary, fontsize=tick_fontsize if tick_fontsize else None)
        
        # --- GRID AND FONT SETTINGS ---
        # Enable grid lines and apply tick font size settings for better readability
        ax1.grid(True)
        if tick_fontsize:
            ax1.tick_params(axis='both', labelsize=tick_fontsize)
            if ax2:
                ax2.tick_params(axis='both', labelsize=tick_fontsize)
        
        
        # --- DISPLAY THE GRAPH ---
        # Use QtAgg backend for interactive display and show the resulting plot
        plt.show()

        # Store the most recently plotted columns
        self.last_selected_column = columns
        # Return the figure and main axis for potential reuse
        return fig, ax1

    def save_graph(self): 
        """
        Saves the currently displayed graph to a file in the selected format (e.g., PNG, JPG, PDF).
        Validates that a graph exists before saving and handles potential errors during the process.
        """

        # --- VALIDATION ---
        # Check if a dataset is loaded and a graph has been plotted
        # If not, show an error message and stop execution
        if self.df is None or self.last_selected_column is None: 
            self.label.setText("No grapf to save.")
            return
        
        # Retrieve the file format selected by the user from the combo box 
        selected_format = self.format_combo.currentText().lower()

        # Open a dialog window to let the user choose the save location and file name
        save_path, _ = QFileDialog.getSaveFileName( 
            self,
            "Save Graph",
            f"graph.{selected_format}",
            f"{selected_format.upper()} Files (*.{selected_format})"
        )
         # If the user has selected a valid path, attempt to save the current figure
        if save_path: 
            try:
                fig = plt.gcf()
                fig.savefig(save_path, format = selected_format)
                self.label.setText(f"Graph saved to: {save_path}")
            except Exception as e:
                self.label.setText(f"Error saving graph: {str(e)}")
    
    def add_manuel_line(self):
        """
        Adds manually defined vertical lines to the currently plotted graph.
        Each line represents a specific event or timestamp entered by the user.
        Validates user input, checks for dataset and selection availability, and
        redraws the graph with the new event markers.
        """

        # Ensure that a dataset has been loaded before attempting to add lines
        if self.df is None:
            self.label.setText("No data loaded.") 
            return

        # Ensure that a column is selected for plotting  
        if self.last_selected_column is None or not self.last_selected_column:  
            selected_items = self.column_list.selectedItems() 
            if not selected_items: 
                self.label.setText("Please select a column.")
                return
            # Store the selected columns for future use
            self.last_selected_column = [item.text() for item in selected_items]  
    
        # Retrieve the text input where the user manually enters line positions
        text = self.input_line.text() 
        # Retrieve event labels corresponding to those lines
        events_text = self.event_input.text()

        # Convert comma-separated string values into floats
        try:
            x_values = [float(x.strip()) for x in text.split(",")] 
        except ValueError:
            self.label.setText("Invalid number(s) entered. Use commas to separate multiple values.")
            return
        
        # Split the event label string into a list
        event_labels = [e.strip() for e in events_text.split(",")] if events_text.strip() else [] 
        
        # Ensure that the number of labels matches the number of x-values
        if event_labels and len(event_labels) != len(x_values): 
            self.label.setText("Number of events and times must be equal.")
            return
        
        # Retrieve user-specified start and end times (default to dataset boundaries if empty)
        try:
            start_time = int(self.start_time_input.text()) if self.start_time_input.text() else 0 
            end_time = int(self.end_time_input.text()) if self.end_time_input.text() else len(self.df) 
        except ValueError:
            self.label.setText("Invalid start or end time")
            return

        # Retrieve the custom title entered by the user for the updated graph
        title_text = self.title_input.text()

        # Redraw the graph with the new manually added vertical lines and optional labels
        self.draw_graph(selected_items=self.last_selected_column,
                    start_time=start_time,
                    end_time=end_time,
                    vertical_lines=x_values if x_values else None,
                    event_labels=event_labels if event_labels else None,
                    show=True,
                    title=title_text
                    )

        # Reset the line color to None after updating the graph
        self.line_color = None

    def choose_vertical_line_color(self):
        """
        Opens a color picker dialog allowing the user to select a color
        for vertical event lines displayed on the graph.
        The selected color is stored and displayed in the interface.
        """
        color =QColorDialog.getColor()
        if color.isValid():
            self.selected_color = color.name()
            self.label.setText(f"Selected color: {self.selected_color}")
        else:
            self.selected_color = None
    
    def choose_plot_line_color(self):
        """
        Opens a color picker dialog allowing the user to select a color
        for the main data plot lines displayed on the graph.
        The selected color is saved and confirmed through the interface.
        """
        color = QColorDialog.getColor()
        if color.isValid():
            self.line_color = color.name()
            self.label.setText(f"Selected plot line color: {self.line_color}")
        else:
            self.line_color = None 
