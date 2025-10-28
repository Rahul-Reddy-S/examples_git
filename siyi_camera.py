#!/usr/bin/env python3
"""
Siyi A2 Mini Camera SDK Integration
Handles communication with Siyi camera over Ethernet
"""

import socket
import struct
import threading
import time
import logging
import cv2
import numpy as np

logger = logging.getLogger(__name__)


class SiyiCamera:
    """Interface for Siyi A2 Mini camera"""
    
    # Command codes for Siyi protocol
    CMD_ACQUIRE_FW_VER = 0x01
    CMD_HARDWARE_ID = 0x02
    CMD_AUTO_FOCUS = 0x04
    CMD_MANUAL_ZOOM = 0x05
    CMD_ABSOLUTE_ZOOM = 0x0F
    CMD_GIMBAL_ROTATION = 0x07
    CMD_CENTER = 0x08
    CMD_PHOTO = 0x0C
    CMD_RECORD = 0x0D
    CMD_GIMBAL_SPEED = 0x07
    
    def __init__(self, ip='192.168.144.25', port=37260, stream_port=8554):
        """
        Initialize Siyi camera connection
        
        Args:
            ip: Camera IP address (default for Siyi cameras)
            port: Control port
            stream_port: RTSP stream port
        """
        self.ip = ip
        self.port = port
        self.stream_port = stream_port
        self.control_socket = None
        self.connected = False
        self.seq = 0
        self.lock = threading.Lock()
        
        # Video capture
        self.cap = None
        self.rtsp_url = f"rtsp://{ip}:{stream_port}/main.264"
        
        # Camera state
        self.firmware_version = None
        self.hardware_id = None
        self.current_zoom = 1.0
        self.gimbal_yaw = 0
        self.gimbal_pitch = 0
        
    def connect(self):
        """Establish connection to camera"""
        try:
            # Connect control socket
            self.control_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.control_socket.settimeout(2.0)
            
            # Test connection by requesting firmware version
            response = self._send_command(self.CMD_ACQUIRE_FW_VER)
            if response:
                self.connected = True
                logger.info(f"Connected to Siyi camera at {self.ip}:{self.port}")
                
                # Initialize video stream
                self._init_video_stream()
                
                return True
            else:
                logger.error("Failed to get response from camera")
                return False
                
        except Exception as e:
            logger.error(f"Failed to connect to camera: {e}")
            return False
    
    def _init_video_stream(self):
        """Initialize video stream capture"""
        try:
            # Try RTSP stream first
            logger.info(f"Attempting to connect to RTSP stream: {self.rtsp_url}")
            self.cap = cv2.VideoCapture(self.rtsp_url, cv2.CAP_FFMPEG)
            
            # Set buffer size to 1 for lowest latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            # Set codec for better performance
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'H264'))
            
            if not self.cap.isOpened():
                logger.warning("RTSP stream not available, trying alternative methods")
                # Fallback to UDP stream if RTSP fails
                udp_url = f"udp://{self.ip}:8888"
                self.cap = cv2.VideoCapture(udp_url, cv2.CAP_FFMPEG)
                
            if self.cap.isOpened():
                logger.info("Video stream initialized successfully")
            else:
                logger.error("Failed to initialize video stream")
                
        except Exception as e:
            logger.error(f"Error initializing video stream: {e}")
    
    def disconnect(self):
        """Disconnect from camera"""
        self.connected = False
        
        if self.cap:
            self.cap.release()
            
        if self.control_socket:
            self.control_socket.close()
            
        logger.info("Disconnected from camera")
    
    def is_connected(self):
        """Check if camera is connected"""
        return self.connected and (self.cap is not None and self.cap.isOpened())
    
    def _send_command(self, cmd_id, data=b''):
        """
        Send command to camera using Siyi protocol
        
        Args:
            cmd_id: Command ID
            data: Command data payload
            
        Returns:
            Response data or None
        """
        with self.lock:
            try:
                # Build packet: STX(2) + CTRL(1) + Data_len(2) + SEQ(2) + CMD_ID(1) + DATA(n) + CRC(2)
                stx = 0x5566
                ctrl = 0x01
                data_len = len(data) + 1  # +1 for CMD_ID
                
                # Increment sequence number
                self.seq = (self.seq + 1) % 65536
                
                # Build packet
                packet = struct.pack('<HBH', stx, ctrl, data_len)
                packet += struct.pack('<H', self.seq)
                packet += struct.pack('B', cmd_id)
                packet += data
                
                # Calculate CRC16
                crc = self._calculate_crc16(packet[2:])
                packet += struct.pack('<H', crc)
                
                # Send packet
                self.control_socket.sendto(packet, (self.ip, self.port))
                
                # Wait for response
                try:
                    response, addr = self.control_socket.recvfrom(1024)
                    return self._parse_response(response)
                except socket.timeout:
                    logger.warning(f"Timeout waiting for response to command {cmd_id}")
                    return None
                    
            except Exception as e:
                logger.error(f"Error sending command: {e}")
                return None
    
    def _calculate_crc16(self, data):
        """Calculate CRC16 checksum"""
        crc = 0
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 1:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        return crc
    
    def _parse_response(self, response):
        """Parse response packet"""
        if len(response) < 10:
            return None
            
        # Parse header
        stx = struct.unpack('<H', response[0:2])[0]
        if stx != 0x6655:  # Response STX
            return None
            
        # Extract data
        data_len = struct.unpack('<H', response[3:5])[0]
        cmd_id = response[7]
        data = response[8:8+data_len-1]
        
        return {'cmd_id': cmd_id, 'data': data}
    
    def get_frame(self):
        """
        Get current video frame
        
        Returns:
            numpy array of frame or None
        """
        if not self.cap or not self.cap.isOpened():
            return None
            
        try:
            ret, frame = self.cap.read()
            if ret:
                return frame
            else:
                # Try to reconnect stream
                logger.warning("Failed to read frame, attempting to reconnect")
                self._init_video_stream()
                return None
                
        except Exception as e:
            logger.error(f"Error getting frame: {e}")
            return None
    
    def set_gimbal_angle(self, yaw, pitch):
        """
        Set gimbal to absolute angle
        
        Args:
            yaw: Yaw angle in degrees (-135 to 135)
            pitch: Pitch angle in degrees (-90 to 25)
        """
        try:
            # Clamp values
            yaw = max(-135, min(135, yaw))
            pitch = max(-90, min(25, pitch))
            
            # Convert to int16 (degrees * 10)
            yaw_int = int(yaw * 10)
            pitch_int = int(pitch * 10)
            
            # Build data packet
            data = struct.pack('<hh', yaw_int, pitch_int)
            
            response = self._send_command(self.CMD_GIMBAL_ROTATION, data)
            
            if response:
                self.gimbal_yaw = yaw
                self.gimbal_pitch = pitch
                logger.info(f"Gimbal set to yaw={yaw}, pitch={pitch}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error setting gimbal angle: {e}")
            return False
    
    def set_gimbal_speed(self, yaw_speed, pitch_speed):
        """
        Control gimbal with speed
        
        Args:
            yaw_speed: Yaw speed (-100 to 100)
            pitch_speed: Pitch speed (-100 to 100)
        """
        try:
            # Clamp values
            yaw_speed = max(-100, min(100, yaw_speed))
            pitch_speed = max(-100, min(100, pitch_speed))
            
            data = struct.pack('<bb', int(yaw_speed), int(pitch_speed))
            
            response = self._send_command(self.CMD_GIMBAL_SPEED, data)
            return response is not None
            
        except Exception as e:
            logger.error(f"Error setting gimbal speed: {e}")
            return False
    
    def center_gimbal(self):
        """Center the gimbal"""
        try:
            response = self._send_command(self.CMD_CENTER)
            if response:
                self.gimbal_yaw = 0
                self.gimbal_pitch = 0
                logger.info("Gimbal centered")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error centering gimbal: {e}")
            return False
    
    def set_zoom(self, zoom_level):
        """
        Set absolute zoom level
        
        Args:
            zoom_level: Zoom level (1.0 to max zoom, typically 6.0)
        """
        try:
            # Clamp zoom level
            zoom_level = max(1.0, min(6.0, zoom_level))
            
            # Convert to int (zoom * 10)
            zoom_int = int(zoom_level * 10)
            
            data = struct.pack('<H', zoom_int)
            
            response = self._send_command(self.CMD_ABSOLUTE_ZOOM, data)
            
            if response:
                self.current_zoom = zoom_level
                logger.info(f"Zoom set to {zoom_level}x")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error setting zoom: {e}")
            return False
    
    def zoom_in(self):
        """Zoom in by one step"""
        data = struct.pack('b', 1)
        return self._send_command(self.CMD_MANUAL_ZOOM, data) is not None
    
    def zoom_out(self):
        """Zoom out by one step"""
        data = struct.pack('b', -1)
        return self._send_command(self.CMD_MANUAL_ZOOM, data) is not None
    
    def take_photo(self):
        """Take a photo"""
        try:
            response = self._send_command(self.CMD_PHOTO)
            if response:
                logger.info("Photo captured")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error taking photo: {e}")
            return False
    
    def start_recording(self):
        """Start video recording"""
        try:
            data = struct.pack('B', 1)
            response = self._send_command(self.CMD_RECORD, data)
            if response:
                logger.info("Recording started")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error starting recording: {e}")
            return False
    
    def stop_recording(self):
        """Stop video recording"""
        try:
            data = struct.pack('B', 0)
            response = self._send_command(self.CMD_RECORD, data)
            if response:
                logger.info("Recording stopped")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error stopping recording: {e}")
            return False
    
    def auto_focus(self):
        """Trigger auto focus"""
        try:
            response = self._send_command(self.CMD_AUTO_FOCUS)
            if response:
                logger.info("Auto focus triggered")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error triggering auto focus: {e}")
            return False
