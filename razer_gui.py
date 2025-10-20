#!/usr/bin/env python3
import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QSlider, QPushButton, QComboBox,
                            QGroupBox, QGridLayout, QColorDialog, QMessageBox,
                            QProgressBar, QSpinBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QFont, QColor, QPalette
from razer_control import RazerBasiliskControl, LEDEffect, BASILISK_V3_X_HYPERSPEED_PID, DEATHADDER_V2_X_PID

class RazerControlGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.device = None
        self.current_color = (255, 0, 0)  # Default red
        self.second_color = (0, 255, 0)  # Default green for dual effects
        self.battery_timer = None
        
        try:
            self.init_device()
        except Exception as e:
            print(f"Error initializing device: {e}")
            import traceback
            traceback.print_exc()
            # Continue anyway - show GUI even if device fails
            
        try:
            self.init_ui()
        except Exception as e:
            print(f"Error initializing UI: {e}")
            import traceback
            traceback.print_exc()
            return
            
        # Delay battery monitoring to avoid conflicts
        if self.device:
            QTimer.singleShot(3000, self.start_battery_monitoring)
        
    def init_device(self):
        """Initialize connection to Razer device"""
        try:
            self.device = RazerBasiliskControl()
        except Exception as e:
            QMessageBox.critical(self, "Device Error", 
                               f"Failed to connect to Razer device:\n{str(e)}")
            sys.exit(1)
            
    def init_ui(self):
        """Initialize the user interface"""
        device_name = self.device.get_device_name() if self.device else "Unknown"
        self.setWindowTitle(f"Razer Device Control - {device_name} - Press ESC or Ctrl+Q to quit")
        self.setFixedSize(600, 800)
        
        # Add keyboard shortcuts
        from PyQt6.QtGui import QShortcut, QKeySequence
        # Ctrl+Q or Cmd+Q to quit
        self.quit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        self.quit_shortcut.activated.connect(self.force_quit)
        # Escape to quit
        self.escape_shortcut = QShortcut(QKeySequence("Escape"), self)
        self.escape_shortcut.activated.connect(self.force_quit)
        
        # Set dark theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1a1a1a;
            }
            QGroupBox {
                color: #00ff00;
                border: 2px solid #00ff00;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLabel {
                color: #ffffff;
            }
            QPushButton {
                background-color: #00ff00;
                color: #000000;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #00cc00;
            }
            QPushButton:pressed {
                background-color: #009900;
            }
            QSlider::groove:horizontal {
                border: 1px solid #00ff00;
                height: 8px;
                background: #2a2a2a;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #00ff00;
                border: 1px solid #00ff00;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
            QComboBox {
                background-color: #2a2a2a;
                color: #ffffff;
                border: 1px solid #00ff00;
                padding: 5px;
                border-radius: 4px;
            }
            QSpinBox {
                background-color: #2a2a2a;
                color: #ffffff;
                border: 1px solid #00ff00;
                padding: 5px;
                border-radius: 4px;
            }
            QProgressBar {
                border: 2px solid #00ff00;
                border-radius: 5px;
                text-align: center;
                color: #ffffff;
            }
            QProgressBar::chunk {
                background-color: #00ff00;
                border-radius: 3px;
            }
        """)
        
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        layout.setSpacing(15)
        
        # Title
        title = QLabel("RAZER DEVICE CONTROL")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("Arial", 16, QFont.Weight.Bold)
        title.setFont(title_font)
        title.setStyleSheet("color: #00ff00; padding: 10px;")
        layout.addWidget(title)
        
        # Device Info Group
        self.create_device_info_group(layout)
        
        # DPI Control Group
        self.create_dpi_group(layout)
        
        # Performance Settings Group
        self.create_performance_group(layout)
        
        # LED Control Group
        self.create_led_group(layout)
        
        # Battery Status Group
        self.create_battery_group(layout)
        
        # Load initial values
        self.load_current_settings()
        
    def create_device_info_group(self, parent_layout):
        """Create device information group"""
        group = QGroupBox("Device Information")
        layout = QGridLayout()
        
        # Device name
        layout.addWidget(QLabel("Device:"), 0, 0)
        self.device_name_label = QLabel(self.device.get_device_name() if self.device else "Unknown")
        layout.addWidget(self.device_name_label, 0, 1)
        
        # Firmware version
        layout.addWidget(QLabel("Firmware:"), 1, 0)
        self.firmware_label = QLabel("Loading...")
        layout.addWidget(self.firmware_label, 1, 1)
        
        # Connection status
        layout.addWidget(QLabel("Status:"), 2, 0)
        self.status_label = QLabel("Connected")
        self.status_label.setStyleSheet("color: #00ff00;")
        layout.addWidget(self.status_label, 2, 1)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_dpi_group(self, parent_layout):
        """Create DPI control group"""
        group = QGroupBox("DPI Settings")
        layout = QVBoxLayout()
        
        # Current DPI display
        dpi_info_layout = QHBoxLayout()
        dpi_info_layout.addWidget(QLabel("Current DPI:"))
        self.dpi_label = QLabel("800 x 800")
        self.dpi_label.setStyleSheet("color: #00ff00; font-weight: bold;")
        dpi_info_layout.addWidget(self.dpi_label)
        dpi_info_layout.addStretch()
        layout.addLayout(dpi_info_layout)
        
        # DPI input
        dpi_input_layout = QHBoxLayout()
        dpi_input_layout.addWidget(QLabel("Set DPI:"))
        
        self.dpi_spinbox = QSpinBox()
        self.dpi_spinbox.setRange(100, 35000)
        self.dpi_spinbox.setSingleStep(100)
        self.dpi_spinbox.setValue(800)
        self.dpi_spinbox.setSuffix(" DPI")
        dpi_input_layout.addWidget(self.dpi_spinbox)
        
        self.dpi_apply_btn = QPushButton("Apply DPI")
        self.dpi_apply_btn.clicked.connect(self.apply_dpi)
        dpi_input_layout.addWidget(self.dpi_apply_btn)
        
        layout.addLayout(dpi_input_layout)
        
        # Quick DPI presets
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("Presets:"))
        
        for dpi in [800, 1600, 3200, 6400, 12800]:
            btn = QPushButton(f"{dpi}")
            btn.clicked.connect(lambda checked, d=dpi: self.set_dpi_preset(d))
            preset_layout.addWidget(btn)
            
        layout.addLayout(preset_layout)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_performance_group(self, parent_layout):
        """Create performance settings group"""
        group = QGroupBox("Performance Settings")
        layout = QVBoxLayout()
        
        # Polling Rate
        polling_layout = QHBoxLayout()
        polling_layout.addWidget(QLabel("Polling Rate:"))
        
        self.polling_combo = QComboBox()
        self.polling_combo.addItems(["125 Hz", "500 Hz", "1000 Hz"])
        self.polling_combo.currentTextChanged.connect(self.polling_rate_changed)
        polling_layout.addWidget(self.polling_combo)
        
        layout.addLayout(polling_layout)
        
        # Idle Timeout
        idle_layout = QHBoxLayout()
        idle_layout.addWidget(QLabel("Idle Timeout:"))
        
        self.idle_spinbox = QSpinBox()
        self.idle_spinbox.setRange(0, 900)  # 0-15 minutes
        self.idle_spinbox.setSingleStep(60)
        self.idle_spinbox.setSuffix(" seconds")
        self.idle_spinbox.setSpecialValueText("Disabled")
        idle_layout.addWidget(self.idle_spinbox)
        
        self.idle_apply_btn = QPushButton("Apply")
        self.idle_apply_btn.clicked.connect(self.apply_idle_timeout)
        idle_layout.addWidget(self.idle_apply_btn)
        
        layout.addLayout(idle_layout)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_led_group(self, parent_layout):
        """Create LED control group"""
        group = QGroupBox("Scroll Wheel LED")
        layout = QVBoxLayout()
        
        # Brightness control
        brightness_layout = QHBoxLayout()
        brightness_layout.addWidget(QLabel("Brightness:"))
        
        self.brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self.brightness_slider.setRange(0, 100)
        self.brightness_slider.setValue(50)
        # Only update the label while dragging
        self.brightness_slider.valueChanged.connect(self.brightness_label_update)
        # Send USB command only when slider is released
        self.brightness_slider.sliderReleased.connect(self.brightness_changed)
        brightness_layout.addWidget(self.brightness_slider)
        
        self.brightness_label = QLabel("50%")
        self.brightness_label.setMinimumWidth(40)
        brightness_layout.addWidget(self.brightness_label)
        
        layout.addLayout(brightness_layout)
        
        # Effect selection
        effect_layout = QHBoxLayout()
        effect_layout.addWidget(QLabel("Effect:"))
        
        self.effect_combo = QComboBox()
        self.effect_combo.addItems(["None", "Static", "Spectrum", "Wave", "Breathing", "Breathing Dual", "Breathing Random", "Reactive"])
        self.effect_combo.currentTextChanged.connect(self.effect_changed)
        effect_layout.addWidget(self.effect_combo)
        
        # Color picker button
        self.color_btn = QPushButton("Choose Color")
        self.color_btn.clicked.connect(self.choose_color)
        self.color_btn.setEnabled(False)
        effect_layout.addWidget(self.color_btn)
        
        layout.addLayout(effect_layout)
        
        # Color preview
        self.color_preview = QLabel()
        self.color_preview.setFixedHeight(30)
        self.color_preview.setStyleSheet(f"background-color: rgb{self.current_color}; border: 1px solid #00ff00;")
        layout.addWidget(self.color_preview)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_battery_group(self, parent_layout):
        """Create battery status group (only for devices with battery)"""
        if not self.device or not self.device.has_battery():
            # Don't create battery group for wired devices
            return
            
        group = QGroupBox("Battery Status")
        layout = QVBoxLayout()
        
        # Battery level
        self.battery_bar = QProgressBar()
        self.battery_bar.setRange(0, 100)
        self.battery_bar.setTextVisible(True)
        layout.addWidget(self.battery_bar)
        
        # Charging status
        self.charging_label = QLabel("Not Charging")
        self.charging_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.charging_label)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def start_battery_monitoring(self):
        """Start battery monitoring using QTimer instead of thread"""
        # Only start if device has battery
        if not self.device or not self.device.has_battery():
            return
            
        self.battery_timer = QTimer()
        self.battery_timer.timeout.connect(self.update_battery_status)
        self.battery_timer.start(30000)  # Update every 30 seconds
        
        # Do initial update after a longer delay to let device settle
        QTimer.singleShot(2000, self.update_battery_status)
        
    def update_battery_status(self):
        """Update battery status - called by timer in main thread"""
        if not self.device or not self.device.has_battery():
            return
            
        try:
            battery = self.device.get_battery_level()
            
            if battery >= 0:  # Valid response
                self.battery_bar.setValue(battery)
                
                # Only check charging if battery worked
                try:
                    charging = self.device.get_charging_status()
                    if charging:
                        self.charging_label.setText("Charging")
                        self.charging_label.setStyleSheet("color: #00ff00;")
                    else:
                        self.charging_label.setText("Not Charging")
                        self.charging_label.setStyleSheet("color: #ffffff;")
                except:
                    pass
                
                # Update battery bar color based on level
                if battery < 20:
                    self.battery_bar.setStyleSheet("""
                        QProgressBar::chunk { background-color: #ff0000; }
                    """)
                elif battery < 50:
                    self.battery_bar.setStyleSheet("""
                        QProgressBar::chunk { background-color: #ffaa00; }
                    """)
                else:
                    self.battery_bar.setStyleSheet("""
                        QProgressBar::chunk { background-color: #00ff00; }
                    """)
            else:
                # Battery reading failed - but don't disable, might be temporary
                # The device does support battery, just failed this read
                self.battery_bar.setFormat("Battery: ---%")
                self.charging_label.setText("Reading...")
        except Exception as e:
            print(f"Error updating battery: {e}")
            # Disable battery monitoring on persistent errors
            if self.battery_timer:
                self.battery_timer.stop()
                self.battery_bar.setFormat("Battery N/A")
                self.charging_label.setText("Wireless Device")
        
    def load_current_settings(self):
        """Load current device settings"""
        print("Loading current settings...")
        if not self.device:
            print("No device connected, skipping settings load")
            return
            
        try:
            # Get firmware version
            fw = self.device.get_firmware_version()
            self.firmware_label.setText(fw)
            
            # Get current DPI
            dpi_x, dpi_y = self.device.get_dpi()
            if dpi_x > 0:
                self.dpi_label.setText(f"{dpi_x} x {dpi_y}")
                self.dpi_spinbox.setValue(dpi_x)
            
            # Get brightness
            brightness = self.device.get_scroll_brightness()
            self.brightness_slider.setValue(brightness)
            self.brightness_label.setText(f"{brightness}%")
            
            # Try to get current LED effect and color
            try:
                effect_name, color = self.device.get_scroll_effect()
                print(f"Current LED effect: {effect_name}, color: {color}")
                
                # Set the current color
                if color != (0, 0, 0):
                    self.current_color = color
                    self.color_preview.setStyleSheet(f"background-color: rgb{color}; border: 1px solid #00ff00;")
                
                # Set the effect combo
                self.effect_combo.blockSignals(True)
                if effect_name in ["None", "Static", "Spectrum", "Wave", "Breathing", "Reactive"]:
                    self.effect_combo.setCurrentText(effect_name)
                    # Enable color button for effects that need it
                    needs_color = effect_name in ["Static", "Breathing", "Reactive"]
                    self.color_btn.setEnabled(needs_color)
                else:
                    # Unknown effect, default to Static
                    self.effect_combo.setCurrentText("Static")
                    self.color_btn.setEnabled(True)
                self.effect_combo.blockSignals(False)
                
            except Exception as e:
                print(f"Could not read LED state: {e}")
                # Default to static on error
                self.effect_combo.blockSignals(True)
                self.effect_combo.setCurrentText("Static")
                self.effect_combo.blockSignals(False)
                self.color_btn.setEnabled(True)
            
            # Get polling rate
            try:
                poll_rate = self.device.get_poll_rate()
                print(f"Current polling rate: {poll_rate} Hz")
                # Set combo box value without triggering signal
                self.polling_combo.blockSignals(True)
                if poll_rate == 1000:
                    self.polling_combo.setCurrentText("1000 Hz")
                elif poll_rate == 500:
                    self.polling_combo.setCurrentText("500 Hz")
                elif poll_rate == 125:
                    self.polling_combo.setCurrentText("125 Hz")
                self.polling_combo.blockSignals(False)
            except:
                pass
            
            # Get idle timeout
            try:
                idle_time = self.device.get_idle_time()
                self.idle_spinbox.setValue(idle_time)
            except:
                pass
            
        except Exception as e:
            print(f"Error loading settings: {e}")
            
    def brightness_label_update(self, value):
        """Update brightness label while dragging"""
        self.brightness_label.setText(f"{value}%")
    
    def brightness_changed(self):
        """Handle brightness slider release - send USB command"""
        value = self.brightness_slider.value()
        try:
            self.device.set_scroll_brightness(value)
            print(f"Brightness set to {value}%")
        except Exception as e:
            print(f"Error setting brightness: {e}")
            
    def effect_changed(self, effect_name):
        """Handle effect selection change"""
        # Enable color picker for effects that need color
        needs_color = effect_name in ["Static", "Breathing", "Breathing Dual", "Reactive"]
        self.color_btn.setEnabled(needs_color)
        
        # Special handling for dual color breathing
        if effect_name == "Breathing Dual":
            self.color_btn.setText("Choose Colors")
        else:
            self.color_btn.setText("Choose Color")
        
        # Don't try to set effect if device communication might be in progress
        if not effect_name:
            return
            
        try:
            effect_map = {
                "None": LEDEffect.NONE,
                "Static": LEDEffect.STATIC,
                "Spectrum": LEDEffect.SPECTRUM,
                "Wave": LEDEffect.WAVE,
                "Breathing": LEDEffect.BREATHING,
                "Breathing Dual": LEDEffect.BREATHING_DUAL,
                "Breathing Random": LEDEffect.BREATHING_RANDOM,
                "Reactive": LEDEffect.REACTIVE
            }
            
            effect = effect_map.get(effect_name)
            if effect:
                success = False
                if needs_color:
                    success = self.device.set_scroll_effect(effect, self.current_color)
                else:
                    success = self.device.set_scroll_effect(effect)
                
                if not success:
                    print(f"Failed to set effect: {effect_name}")
                    
        except Exception as e:
            print(f"Error setting effect: {e}")
            
    def choose_color(self):
        """Open color picker dialog"""
        try:
            current_effect = self.effect_combo.currentText()
            
            if current_effect == "Breathing Dual":
                # For dual breathing, just use the current color and a complementary color
                # Avoid blocking with two dialogs
                color = QColorDialog.getColor(QColor(*self.current_color), self, "Choose Primary Color")
                if color.isValid():
                    self.current_color = (color.red(), color.green(), color.blue())
                    # Generate a complementary color automatically
                    self.second_color = (
                        255 - self.current_color[0],
                        255 - self.current_color[1],
                        255 - self.current_color[2]
                    )
                    # Show both colors in preview
                    self.color_preview.setStyleSheet(
                        f"background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                        f"stop:0 rgb{self.current_color}, stop:1 rgb{self.second_color}); "
                        f"border: 1px solid #00ff00;"
                    )
                    # Apply the effect
                    QTimer.singleShot(100, lambda: self.apply_dual_breathing())
            else:
                # Single color picker
                color = QColorDialog.getColor(QColor(*self.current_color), self, "Choose LED Color")
                if color.isValid():
                    self.current_color = (color.red(), color.green(), color.blue())
                    self.color_preview.setStyleSheet(f"background-color: rgb{self.current_color}; border: 1px solid #00ff00;")
                    
                    # Delay the USB communication slightly
                    QTimer.singleShot(100, lambda: self.effect_changed(self.effect_combo.currentText()))
        except Exception as e:
            print(f"Error in color picker: {e}")
            
    def apply_dpi(self):
        """Apply the DPI value from spinbox"""
        dpi = self.dpi_spinbox.value()
        self.set_dpi_preset(dpi)
        
    def set_dpi_preset(self, dpi):
        """Set a specific DPI value"""
        try:
            if self.device.set_dpi(dpi, dpi):
                self.dpi_label.setText(f"{dpi} x {dpi}")
                self.dpi_spinbox.setValue(dpi)
                # Don't show blocking dialogs - just update the UI
                print(f"DPI set to {dpi}")
            else:
                print("Failed to set DPI")
        except Exception as e:
            print(f"Error setting DPI: {e}")
    
    def polling_rate_changed(self, rate_text):
        """Handle polling rate change"""
        if not rate_text:
            return
        
        try:
            # Extract Hz value
            rate = int(rate_text.split()[0])
            if self.device.set_poll_rate(rate):
                print(f"Polling rate set to {rate} Hz")
            else:
                print("Failed to set polling rate")
        except Exception as e:
            print(f"Error setting polling rate: {e}")
    
    def apply_idle_timeout(self):
        """Apply idle timeout setting"""
        try:
            timeout = self.idle_spinbox.value()
            if self.device.set_idle_time(timeout):
                print(f"Idle timeout set to {timeout} seconds")
            else:
                print("Failed to set idle timeout")
        except Exception as e:
            print(f"Error setting idle timeout: {e}")
    
    def apply_dual_breathing(self):
        """Apply dual color breathing effect"""
        try:
            # Call special method for dual colors
            if self.device.set_scroll_effect_dual_color(LEDEffect.BREATHING_DUAL, self.current_color, self.second_color):
                print(f"Dual breathing set with colors {self.current_color} and {self.second_color}")
            else:
                print("Failed to set dual breathing")
        except Exception as e:
            print(f"Error setting dual breathing: {e}")
            
    def force_quit(self):
        """Force quit the application immediately"""
        print("Force quitting...")
        # Stop timer
        if self.battery_timer:
            self.battery_timer.stop()
            self.battery_timer = None
        
        # Try to close device
        if self.device:
            try:
                self.device.close()
            except:
                pass
        
        # Force exit
        QApplication.quit()
        sys.exit(0)
    
    def closeEvent(self, event):
        """Handle window close event"""
        # Stop timer first
        if self.battery_timer:
            self.battery_timer.stop()
            self.battery_timer = None
            
        # Close device
        if self.device:
            try:
                self.device.close()
            except:
                pass
            self.device = None
            
        # Accept event
        event.accept()
        
        # Force quit
        QApplication.quit()

def main():
    print("Starting Razer GUI...")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    print("Creating main window...")
    try:
        window = RazerControlGUI()
        window.show()
        print("Window shown, starting event loop...")
    except Exception as e:
        print(f"Failed to create window: {e}")
        import traceback
        traceback.print_exc()
        return
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()