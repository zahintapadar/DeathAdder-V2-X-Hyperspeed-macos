# Razer Device Control for macOS

A Python GUI to control your Razer gaming mouse on macOS. Supports DPI adjustment, LED effects, battery monitoring, and more.

## Supported Devices

- Razer Basilisk V3 X HyperSpeed
- Razer DeathAdder V2 X HyperSpeed

## Features

- 🎮 **DPI Control** - Set custom DPI (100-35,000) with quick presets
- 🌈 **LED Effects** - Control scroll wheel brightness and effects (Static, Spectrum, Wave, Breathing, Reactive)
- 🔋 **Battery Monitoring** - Real-time battery level and charging status
- ⚙️ **Polling Rate** - Adjust USB polling rate (125Hz, 500Hz, 1000Hz)
- 🎨 **Dark Theme UI** - Razer-styled interface with green accents

## Quick Start

### Prerequisites

- macOS
- Python 3.6+
- libusb

### Installation

1. Install libusb:
```bash
brew install libusb
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Run the GUI:
```bash
sudo python3 razer_gui.py
```

> **Note:** `sudo` is required for USB device access on macOS.

## Usage Guide

### GUI Features

**Device Information**
- Shows connected device name and firmware version
- Connection status indicator

**DPI Settings**
- Adjust DPI with the slider or enter custom values
- Quick preset buttons: 800, 1600, 3200, 6400, 12800 DPI
- Current DPI display

**Scroll Wheel LED**
- Brightness control (0-100%)
- Effect selection: None, Static, Spectrum, Wave, Breathing, Breathing Dual, Breathing Random, Reactive
- Color picker for effects that support custom colors

**Performance Settings**
- USB Polling Rate: 125Hz, 500Hz, or 1000Hz
- Idle Timeout: Configure auto-sleep (0-900 seconds)

**Battery Status** (wireless devices only)
- Real-time battery percentage
- Charging indicator

### Using as a Python Module

```python
from razer_control import RazerBasiliskControl, LEDEffect

# Connect to device (auto-detects)
device = RazerBasiliskControl()

# Or specify a device:
# from razer_control import DEATHADDER_V2_X_PID
# device = RazerBasiliskControl(product_id=DEATHADDER_V2_X_PID)

# Get device info
print(f"Device: {device.get_device_name()}")
print(f"Firmware: {device.get_firmware_version()}")

# Battery info (if supported)
if device.has_battery():
    print(f"Battery: {device.get_battery_level()}%")
    print(f"Charging: {device.get_charging_status()}")

# Set DPI
device.set_dpi(1600)

# Set LED effect
device.set_scroll_effect(LEDEffect.SPECTRUM)

# Adjust brightness
device.set_scroll_brightness(75)

# Set polling rate
device.set_poll_rate(1000)

# Clean up
device.close()
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **Permission Denied** | Run with `sudo` for USB access |
| **Device Not Found** | Ensure mouse is connected via USB (not Bluetooth) |
| **libusb not found** | Run `brew install libusb` |
| **No backend available** | Reinstall PyUSB: `pip install --force-reinstall pyusb` |

## Technical Details

- **Vendor ID:** 0x1532 (Razer)
- **Report Size:** 90 bytes
- **Protocol:** Razer USB HID with XOR checksum
- Based on [OpenRazer](https://github.com/openrazer/openrazer) project

## Device Specifications

| Device | Product ID | Max DPI | Battery | Features |
|--------|-----------|---------|---------|----------|
| Basilisk V3 X HyperSpeed | 0x00B9 | 35,000 | Yes | DPI, LED, Battery, Polling Rate |
| DeathAdder V2 X HyperSpeed | 0x009C | 35,000 | Yes | DPI, LED, Battery, Polling Rate |

## License

This project adapts USB protocol implementation from the [OpenRazer](https://github.com/openrazer/openrazer) project.
