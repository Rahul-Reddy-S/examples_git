#!/usr/bin/env python3
"""
Configuration file for Siyi Camera Streaming Application
"""

import os


class Config:
    """Application configuration"""
    
    # Flask Configuration
    FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
    FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY', 'siyi-camera-secret-key-change-in-production')
    
    # Camera Configuration
    CAMERA_IP = os.getenv('CAMERA_IP', '192.168.144.25')  # Default Siyi camera IP
    CAMERA_PORT = int(os.getenv('CAMERA_PORT', 37260))    # Control port
    CAMERA_STREAM_PORT = int(os.getenv('CAMERA_STREAM_PORT', 8554))  # RTSP port
    
    # Video Stream Configuration
    STREAM_WIDTH = int(os.getenv('STREAM_WIDTH', 1280))
    STREAM_HEIGHT = int(os.getenv('STREAM_HEIGHT', 720))
    STREAM_RESIZE = os.getenv('STREAM_RESIZE', 'True').lower() == 'true'
    JPEG_QUALITY = int(os.getenv('JPEG_QUALITY', 85))  # 1-100, lower = faster but lower quality
    
    # MQTT Configuration
    MQTT_BROKER = os.getenv('MQTT_BROKER', 'localhost')
    MQTT_PORT = int(os.getenv('MQTT_PORT', 1883))
    MQTT_USERNAME = os.getenv('MQTT_USERNAME', '')
    MQTT_PASSWORD = os.getenv('MQTT_PASSWORD', '')
    MQTT_CLIENT_ID = os.getenv('MQTT_CLIENT_ID', 'siyi_camera_controller')
    
    # MQTT Topics
    MQTT_TOPIC_STATUS = os.getenv('MQTT_TOPIC_STATUS', 'siyi/camera/status')
    MQTT_TOPIC_CONTROL = os.getenv('MQTT_TOPIC_CONTROL', 'siyi/camera/control')
    MQTT_TOPIC_COMMAND = os.getenv('MQTT_TOPIC_COMMAND', 'siyi/camera/command')
    MQTT_TOPIC_TELEMETRY = os.getenv('MQTT_TOPIC_TELEMETRY', 'siyi/camera/telemetry')
    
    # VPN Configuration (if needed)
    VPN_INTERFACE = os.getenv('VPN_INTERFACE', 'tun0')
    
    # Performance Tuning
    MAX_FRAME_BUFFER = int(os.getenv('MAX_FRAME_BUFFER', 1))  # Keep buffer small for low latency
    FRAME_SKIP = int(os.getenv('FRAME_SKIP', 0))  # Skip frames if needed (0 = no skip)
    
    @classmethod
    def validate(cls):
        """Validate configuration"""
        errors = []
        
        if cls.STREAM_WIDTH <= 0 or cls.STREAM_HEIGHT <= 0:
            errors.append("Invalid stream dimensions")
        
        if cls.JPEG_QUALITY < 1 or cls.JPEG_QUALITY > 100:
            errors.append("JPEG quality must be between 1 and 100")
        
        if cls.MQTT_PORT < 1 or cls.MQTT_PORT > 65535:
            errors.append("Invalid MQTT port")
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")
        
        return True
