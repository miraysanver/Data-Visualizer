import sys
from PySide6.QtWidgets import QApplication
from Telemetry_Visualizer import TelemetryVisualizer


if __name__ == "__main__": 
    app = QApplication(sys.argv)
    window = TelemetryVisualizer()
    window.show()
    app.exec()  


