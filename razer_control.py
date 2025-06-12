#!/usr/bin/env python3
import struct
import time
import usb.core
import usb.util
from typing import Optional, Tuple, List
from enum import Enum

# Razer USB constants
RAZER_VENDOR_ID = 0x1532
BASILISK_V3_X_HYPERSPEED_PID = 0x00B9

# USB Control constants - from OpenRazer
USB_REQUEST_TYPE_OUT = 0x21  # USB_TYPE_CLASS | USB_RECIP_INTERFACE | USB_DIR_OUT
USB_REQUEST_TYPE_IN = 0xA1   # USB_TYPE_CLASS | USB_RECIP_INTERFACE | USB_DIR_IN
HID_REQ_SET_REPORT = 0x09
HID_REQ_GET_REPORT = 0x01
USB_VALUE = 0x300
USB_REPORT_LEN = 0x5A  # 90 bytes

# LED IDs
SCROLL_WHEEL_LED = 0x01

# Command response codes
RAZER_CMD_BUSY = 0x01
RAZER_CMD_SUCCESSFUL = 0x02
RAZER_CMD_FAILURE = 0x03
RAZER_CMD_TIMEOUT = 0x04
RAZER_CMD_NOT_SUPPORTED = 0x05

# Transaction ID for Basilisk V3 X HyperSpeed
BASILISK_TRANSACTION_ID = 0x1F

class LEDEffect(Enum):
    """Available LED effects"""
    NONE = "none"
    STATIC = "static"
    SPECTRUM = "spectrum"
    WAVE = "wave"
    BREATHING = "breathing"
    BREATHING_DUAL = "breathing_dual"
    BREATHING_RANDOM = "breathing_random"
    REACTIVE = "reactive"

class RazerReport:
    """Represents a Razer USB HID report matching OpenRazer structure"""
    def __init__(self, command_class: int, command_id: int, data_size: int = 0):
        self.report = bytearray(USB_REPORT_LEN)
        self.report[0] = 0x00  # Status - new command
        self.report[1] = BASILISK_TRANSACTION_ID  # Transaction ID for Basilisk V3 X
        self.report[2] = 0x00  # Remaining packets high
        self.report[3] = 0x00  # Remaining packets low
        self.report[4] = 0x00  # Protocol type
        self.report[5] = data_size  # Data size
        self.report[6] = command_class  # Command class
        self.report[7] = command_id  # Command ID
        
    def set_arguments(self, *args):
        """Set arguments starting at byte 8"""
        for i, arg in enumerate(args):
            if i < 80:  # Max 80 argument bytes
                self.report[8 + i] = arg & 0xFF
                
    def calculate_crc(self):
        """Calculate XOR checksum - from byte 2 to 87 inclusive"""
        crc = 0
        for i in range(2, 88):
            crc ^= self.report[i]
        self.report[88] = crc
        self.report[89] = 0x00  # Reserved
        
    def get_bytes(self):
        """Get the report as bytes"""
        self.calculate_crc()
        return bytes(self.report)

class RazerBasiliskControl:
    """Control interface for Razer Basilisk V3 X HyperSpeed - Fixed Version"""
    
    def __init__(self):
        # Don't store device reference - get it fresh each time
        device = usb.core.find(idVendor=RAZER_VENDOR_ID, idProduct=BASILISK_V3_X_HYPERSPEED_PID)
        if device is None:
            raise ValueError("Razer Basilisk V3 X HyperSpeed not found. Make sure it's connected.")
    
    def _send_command(self, report: RazerReport) -> bytes:
        """Send a command to the device and get response"""
        device = None
        kernel_was_active = False
        interface_claimed = False
        
        try:
            # Get fresh device each time
            device = usb.core.find(idVendor=RAZER_VENDOR_ID, idProduct=BASILISK_V3_X_HYPERSPEED_PID)
            if not device:
                return None
            
            # Configure if needed
            try:
                device.set_configuration()
            except:
                pass
            
            # Check if kernel driver is active and detach if needed
            try:
                kernel_was_active = device.is_kernel_driver_active(0)
                if kernel_was_active:
                    device.detach_kernel_driver(0)
            except:
                pass
            
            # Claim interface
            try:
                usb.util.claim_interface(device, 0)
                interface_claimed = True
            except:
                pass
            
            # Send command
            device.ctrl_transfer(
                USB_REQUEST_TYPE_OUT,
                HID_REQ_SET_REPORT,
                USB_VALUE,
                0x00,
                report.get_bytes(),
                timeout=1000
            )
            
            # Wait for device
            time.sleep(0.031)
            
            # Read response
            response = device.ctrl_transfer(
                USB_REQUEST_TYPE_IN,
                HID_REQ_GET_REPORT,
                USB_VALUE,
                0x00,
                USB_REPORT_LEN,
                timeout=1000
            )
            
            return bytes(response)
            
        except Exception:
            return None
        finally:
            # Always cleanup
            if device and interface_claimed:
                try:
                    usb.util.release_interface(device, 0)
                except:
                    pass
            
            if device and kernel_was_active:
                try:
                    device.attach_kernel_driver(0)
                except:
                    pass
    
    def get_firmware_version(self) -> str:
        """Get firmware version"""
        report = RazerReport(0x00, 0x81, 0x02)
        response = self._send_command(report)
        
        if response and len(response) >= 10 and response[0] == RAZER_CMD_SUCCESSFUL:
            major = response[8]
            minor = response[9]
            return f"v{major}.{minor}"
        return "Unknown"
        
    def get_battery_level(self) -> int:
        """Get battery level (0-100%)"""
        # For Basilisk V3 X HyperSpeed, battery command needs no data_size
        report = RazerReport(0x07, 0x80, 0x00)  # data_size = 0
        response = self._send_command(report)
        
        if response and len(response) >= 10:
            if response[0] == RAZER_CMD_SUCCESSFUL:
                # Battery is reported in response[9] for this device
                battery_raw = response[9]
                # Battery is in byte 9 for Basilisk V3 X HyperSpeed
                if battery_raw > 0 and battery_raw <= 100:
                    return battery_raw
                else:
                    # Shouldn't happen but handle it
                    return 0
            elif response[0] == RAZER_CMD_NOT_SUPPORTED:
                # Don't print, just return -1
                return -1
        return -1
        
    def get_charging_status(self) -> bool:
        """Check if device is charging"""
        report = RazerReport(0x07, 0x84, 0x02)
        response = self._send_command(report)
        
        if response and len(response) >= 9 and response[0] == RAZER_CMD_SUCCESSFUL:
            return response[8] == 1
        return False
        
    def get_dpi(self) -> Tuple[int, int]:
        """Get current DPI (x, y)"""
        report = RazerReport(0x04, 0x85, 0x07)
        report.set_arguments(0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)
        response = self._send_command(report)
        
        if response and len(response) >= 13 and response[0] == RAZER_CMD_SUCCESSFUL:
            dpi_x = struct.unpack('>H', response[9:11])[0]
            dpi_y = struct.unpack('>H', response[11:13])[0]
            return (dpi_x, dpi_y)
        return (0, 0)
        
    def set_dpi(self, dpi_x: int, dpi_y: int = None):
        """Set DPI (100-35000)"""
        if dpi_y is None:
            dpi_y = dpi_x
            
        dpi_x = max(100, min(35000, dpi_x))
        dpi_y = max(100, min(35000, dpi_y))
        
        report = RazerReport(0x04, 0x05, 0x07)
        dpi_x_bytes = struct.pack('>H', dpi_x)
        dpi_y_bytes = struct.pack('>H', dpi_y)
        report.set_arguments(0x01, dpi_x_bytes[0], dpi_x_bytes[1], dpi_y_bytes[0], dpi_y_bytes[1], 0x00, 0x00)
        
        response = self._send_command(report)
        return response and response[0] == RAZER_CMD_SUCCESSFUL
        
    def get_scroll_brightness(self) -> int:
        """Get scroll wheel LED brightness (0-100%)"""
        report = RazerReport(0x0F, 0x84, 0x03)
        report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x00)
        response = self._send_command(report)
        
        if response and len(response) >= 11 and response[0] == RAZER_CMD_SUCCESSFUL:
            return int((response[10] / 255.0) * 100)
        return 50  # Default to 50% if can't read
    
    def get_scroll_effect(self) -> Tuple[str, Tuple[int, int, int]]:
        """Try to get current scroll wheel effect and color"""
        try:
            # Try to get the current LED state - use extended matrix GET
            report = RazerReport(0x0F, 0x82, 0x03)  # GET effect  
            report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x00)
            response = self._send_command(report)
            
            if not response:
                return ("Unknown", (0, 0, 0))
                
            # Check response is valid
            if len(response) < 11 or response[0] != RAZER_CMD_SUCCESSFUL:
                return ("Unknown", (0, 0, 0))
            
            # Safely get effect ID from response
            if len(response) > 10:
                effect_id = response[10]
                
                # Decode effect
                if effect_id == 0x00:
                    return ("None", (0, 0, 0))
                elif effect_id == 0x01:
                    # Static - try to get color safely
                    r = response[11] if len(response) > 11 else 255
                    g = response[12] if len(response) > 12 else 0  
                    b = response[13] if len(response) > 13 else 0
                    return ("Static", (r, g, b))
                elif effect_id == 0x02:
                    # Reactive
                    r = response[11] if len(response) > 11 else 255
                    g = response[12] if len(response) > 12 else 0
                    b = response[13] if len(response) > 13 else 0
                    return ("Reactive", (r, g, b))
                elif effect_id == 0x03:
                    # Breathing
                    r = response[11] if len(response) > 11 else 255
                    g = response[12] if len(response) > 12 else 0
                    b = response[13] if len(response) > 13 else 0
                    return ("Breathing", (r, g, b))
                elif effect_id == 0x04:
                    return ("Spectrum", (0, 0, 0))
                else:
                    return ("Unknown", (0, 0, 0))
                    
        except Exception as e:
            print(f"Error in get_scroll_effect: {e}")
            
        return ("Unknown", (0, 0, 0))
        
    def set_scroll_brightness(self, brightness: int):
        """Set scroll wheel LED brightness (0-100%)"""
        brightness = max(0, min(100, brightness))
        brightness_value = int((brightness / 100.0) * 255)
        
        report = RazerReport(0x0F, 0x04, 0x03)
        report.set_arguments(0x01, SCROLL_WHEEL_LED, brightness_value)
        
        response = self._send_command(report)
        return response and response[0] == RAZER_CMD_SUCCESSFUL
        
    def set_scroll_effect(self, effect: LEDEffect, color: Tuple[int, int, int] = None):
        """Set scroll wheel LED effect"""
        if effect == LEDEffect.STATIC and color:
            report = RazerReport(0x0F, 0x02, 0x09)
            report.set_arguments(
                0x01, SCROLL_WHEEL_LED, 0x01, 0x00, 0x00, 0x01,
                color[0], color[1], color[2]
            )
        elif effect == LEDEffect.NONE:
            report = RazerReport(0x0F, 0x02, 0x06)
            report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x00, 0x00, 0x00, 0x00)
        elif effect == LEDEffect.SPECTRUM:
            report = RazerReport(0x0F, 0x02, 0x06)
            report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x04, 0x00, 0x00, 0x00)
        elif effect == LEDEffect.WAVE:
            report = RazerReport(0x0F, 0x02, 0x06)
            report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x04, 0x01, 0x28, 0x00)
        elif effect == LEDEffect.BREATHING and color:
            report = RazerReport(0x0F, 0x02, 0x09)
            report.set_arguments(
                0x01, SCROLL_WHEEL_LED, 0x03, 0x01, 0x00, 0x01,
                color[0], color[1], color[2]
            )
        elif effect == LEDEffect.BREATHING_RANDOM:
            report = RazerReport(0x0F, 0x02, 0x06)
            report.set_arguments(0x01, SCROLL_WHEEL_LED, 0x03, 0x00, 0x00, 0x00)
        elif effect == LEDEffect.BREATHING_DUAL and color:
            # For dual breathing, we'll use the same color twice for now
            # In a full implementation, you'd have a second color picker
            report = RazerReport(0x0F, 0x02, 0x0C)  # 12 bytes data
            report.set_arguments(
                0x01, SCROLL_WHEEL_LED, 0x03, 0x02, 0x00, 0x02,
                color[0], color[1], color[2],  # First color
                color[0], color[1], color[2]   # Second color (same for now)
            )
        elif effect == LEDEffect.REACTIVE and color:
            report = RazerReport(0x0F, 0x02, 0x09)
            report.set_arguments(
                0x01, SCROLL_WHEEL_LED, 0x02, 0x02, 0x00, 0x01,
                color[0], color[1], color[2]
            )
        else:
            return False
            
        response = self._send_command(report)
        return response and response[0] == RAZER_CMD_SUCCESSFUL
    
    def set_scroll_effect_dual_color(self, effect: LEDEffect, color1: Tuple[int, int, int], color2: Tuple[int, int, int]):
        """Set scroll wheel LED effect with two colors (for dual breathing)"""
        if effect == LEDEffect.BREATHING_DUAL:
            report = RazerReport(0x0F, 0x02, 0x0C)  # 12 bytes data
            report.set_arguments(
                0x01, SCROLL_WHEEL_LED, 0x03, 0x02, 0x00, 0x02,
                color1[0], color1[1], color1[2],  # First color
                color2[0], color2[1], color2[2]   # Second color
            )
            response = self._send_command(report)
            return response and response[0] == RAZER_CMD_SUCCESSFUL
        return False
    
    def get_poll_rate(self) -> int:
        """Get USB polling rate in Hz"""
        report = RazerReport(0x00, 0x85, 0x01)  # GET_POLL_RATE
        report.set_arguments(0x00)  # varstore
        response = self._send_command(report)
        
        if response and len(response) >= 9 and response[0] == RAZER_CMD_SUCCESSFUL:
            poll_value = response[8]
            # Convert to Hz: 1=1000Hz, 2=500Hz, 3=125Hz, 8=1000Hz
            if poll_value == 1 or poll_value == 8:
                return 1000
            elif poll_value == 2:
                return 500
            elif poll_value == 3:
                return 125
        return 1000  # Default
    
    def set_poll_rate(self, rate: int) -> bool:
        """Set USB polling rate (125, 500, or 1000 Hz)"""
        # Convert Hz to value
        if rate >= 1000:
            value = 0x01
        elif rate >= 500:
            value = 0x02
        else:
            value = 0x03
            
        report = RazerReport(0x00, 0x05, 0x01)  # SET_POLL_RATE
        report.set_arguments(value)
        response = self._send_command(report)
        return response and response[0] == RAZER_CMD_SUCCESSFUL
    
    def get_idle_time(self) -> int:
        """Get device idle time in seconds"""
        report = RazerReport(0x00, 0x87, 0x02)  # GET_IDLE_TIME
        report.set_arguments(0x00, 0x00)
        response = self._send_command(report)
        
        if response and len(response) >= 10 and response[0] == RAZER_CMD_SUCCESSFUL:
            # Time is in seconds, stored in bytes 8-9
            return struct.unpack('>H', response[8:10])[0]
        return 0
    
    def set_idle_time(self, seconds: int) -> bool:
        """Set device idle time (0-900 seconds)"""
        seconds = max(0, min(900, seconds))
        time_bytes = struct.pack('>H', seconds)
        
        report = RazerReport(0x00, 0x07, 0x02)  # SET_IDLE_TIME
        report.set_arguments(time_bytes[0], time_bytes[1])
        response = self._send_command(report)
        return response and response[0] == RAZER_CMD_SUCCESSFUL
        
    def close(self):
        """Close connection - nothing to do since we're stateless"""
        pass

# Test
if __name__ == "__main__":
    try:
        print("Testing robust Razer control...")
        dev = RazerBasiliskControl()
        
        print(f"Firmware: {dev.get_firmware_version()}")
        print(f"Battery: {dev.get_battery_level()}%")
        print(f"Charging: {dev.get_charging_status()}")
        print(f"DPI: {dev.get_dpi()}")
        
        dev.close()
        print("\nTests complete - mouse should be working!")
    except Exception as e:
        print(f"Error: {e}")