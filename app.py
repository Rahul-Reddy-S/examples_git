#!/usr/bin/env python3
"""
Flask application for Siyi A2 Mini camera streaming with MQTT control
Optimized for low-latency video streaming over VPN
"""

from flask import Flask, render_template, Response, jsonify, request
from flask_cors import CORS
import cv2
import threading
import time
import json
import logging
from datetime import datetime
import paho.mqtt.client as mqtt
from siyi_camera import SiyiCamera
from config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
app.config.from_object(Config)

# Global variables
camera = None
mqtt_client = None
camera_lock = threading.Lock()
frame_buffer = None
camera_status = {
    'connected': False,
    'streaming': False,
    'fps': 0,
    'resolution': None,
    'gimbal_angle': {'yaw': 0, 'pitch': 0},
    'zoom_level': 1.0
}


class VideoStreamHandler:
    """Handles video streaming with frame buffering for low latency"""
    
    def __init__(self):
        self.frame = None
        self.lock = threading.Lock()
        self.last_frame_time = time.time()
        self.fps = 0
        self.frame_count = 0
        
    def update_frame(self, frame):
        """Update the current frame"""
        with self.lock:
            self.frame = frame
            self.frame_count += 1
            current_time = time.time()
            if current_time - self.last_frame_time >= 1.0:
                self.fps = self.frame_count
                self.frame_count = 0
                self.last_frame_time = current_time
                camera_status['fps'] = self.fps
    
    def get_frame(self):
        """Get the current frame"""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None


video_handler = VideoStreamHandler()


def init_mqtt():
    """Initialize MQTT client"""
    global mqtt_client
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            logger.info("Connected to MQTT broker")
            client.subscribe(Config.MQTT_TOPIC_CONTROL)
            client.subscribe(Config.MQTT_TOPIC_COMMAND)
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")
    
    def on_message(client, userdata, msg):
        """Handle incoming MQTT messages"""
        try:
            payload = json.loads(msg.payload.decode())
            logger.info(f"Received MQTT message on {msg.topic}: {payload}")
            
            if msg.topic == Config.MQTT_TOPIC_COMMAND:
                handle_camera_command(payload)
                
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    mqtt_client = mqtt.Client(client_id=Config.MQTT_CLIENT_ID)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    
    if Config.MQTT_USERNAME and Config.MQTT_PASSWORD:
        mqtt_client.username_pw_set(Config.MQTT_USERNAME, Config.MQTT_PASSWORD)
    
    try:
        mqtt_client.connect(Config.MQTT_BROKER, Config.MQTT_PORT, 60)
        mqtt_client.loop_start()
        logger.info("MQTT client started")
    except Exception as e:
        logger.error(f"Failed to connect to MQTT broker: {e}")


def handle_camera_command(command):
    """Handle camera control commands from MQTT"""
    global camera
    
    if not camera or not camera.is_connected():
        logger.warning("Camera not connected, ignoring command")
        return
    
    cmd_type = command.get('type')
    
    try:
        if cmd_type == 'gimbal_control':
            yaw = command.get('yaw', 0)
            pitch = command.get('pitch', 0)
            camera.set_gimbal_angle(yaw, pitch)
            camera_status['gimbal_angle'] = {'yaw': yaw, 'pitch': pitch}
            
        elif cmd_type == 'zoom':
            zoom_level = command.get('level', 1.0)
            camera.set_zoom(zoom_level)
            camera_status['zoom_level'] = zoom_level
            
        elif cmd_type == 'center':
            camera.center_gimbal()
            camera_status['gimbal_angle'] = {'yaw': 0, 'pitch': 0}
            
        elif cmd_type == 'photo':
            camera.take_photo()
            
        elif cmd_type == 'record':
            action = command.get('action', 'start')
            if action == 'start':
                camera.start_recording()
            else:
                camera.stop_recording()
        
        # Publish status update
        publish_camera_status()
        
    except Exception as e:
        logger.error(f"Error executing camera command: {e}")


def publish_camera_status():
    """Publish camera status to MQTT"""
    if mqtt_client:
        try:
            status_data = {
                'timestamp': datetime.now().isoformat(),
                'status': camera_status
            }
            mqtt_client.publish(
                Config.MQTT_TOPIC_STATUS,
                json.dumps(status_data),
                qos=1
            )
        except Exception as e:
            logger.error(f"Error publishing status: {e}")


def camera_capture_thread():
    """Background thread for capturing camera frames"""
    global camera, camera_status
    
    logger.info("Starting camera capture thread")
    
    while True:
        try:
            if camera and camera.is_connected():
                frame = camera.get_frame()
                if frame is not None:
                    # Resize for lower latency if needed
                    if Config.STREAM_RESIZE:
                        frame = cv2.resize(
                            frame,
                            (Config.STREAM_WIDTH, Config.STREAM_HEIGHT),
                            interpolation=cv2.INTER_LINEAR
                        )
                    
                    video_handler.update_frame(frame)
                    camera_status['streaming'] = True
                else:
                    camera_status['streaming'] = False
                    time.sleep(0.1)
            else:
                camera_status['streaming'] = False
                camera_status['connected'] = False
                time.sleep(1)
                
        except Exception as e:
            logger.error(f"Error in camera capture thread: {e}")
            camera_status['streaming'] = False
            time.sleep(1)


def generate_frames():
    """Generator function for video streaming"""
    while True:
        frame = video_handler.get_frame()
        
        if frame is None:
            time.sleep(0.01)
            continue
        
        # Encode frame as JPEG with quality optimization
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), Config.JPEG_QUALITY]
        ret, buffer = cv2.imencode('.jpg', frame, encode_param)
        
        if not ret:
            continue
        
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html')


@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@app.route('/api/status')
def get_status():
    """Get camera status"""
    return jsonify(camera_status)


@app.route('/api/control/gimbal', methods=['POST'])
def control_gimbal():
    """Control gimbal position"""
    data = request.json
    yaw = data.get('yaw', 0)
    pitch = data.get('pitch', 0)
    
    if camera and camera.is_connected():
        try:
            camera.set_gimbal_angle(yaw, pitch)
            camera_status['gimbal_angle'] = {'yaw': yaw, 'pitch': pitch}
            publish_camera_status()
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    return jsonify({'success': False, 'error': 'Camera not connected'}), 503


@app.route('/api/control/zoom', methods=['POST'])
def control_zoom():
    """Control zoom level"""
    data = request.json
    zoom_level = data.get('level', 1.0)
    
    if camera and camera.is_connected():
        try:
            camera.set_zoom(zoom_level)
            camera_status['zoom_level'] = zoom_level
            publish_camera_status()
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    return jsonify({'success': False, 'error': 'Camera not connected'}), 503


@app.route('/api/control/center', methods=['POST'])
def center_gimbal():
    """Center the gimbal"""
    if camera and camera.is_connected():
        try:
            camera.center_gimbal()
            camera_status['gimbal_angle'] = {'yaw': 0, 'pitch': 0}
            publish_camera_status()
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    return jsonify({'success': False, 'error': 'Camera not connected'}), 503


def init_camera():
    """Initialize Siyi camera connection"""
    global camera, camera_status
    
    try:
        camera = SiyiCamera(
            ip=Config.CAMERA_IP,
            port=Config.CAMERA_PORT
        )
        
        if camera.connect():
            logger.info("Camera connected successfully")
            camera_status['connected'] = True
            camera_status['resolution'] = f"{Config.STREAM_WIDTH}x{Config.STREAM_HEIGHT}"
            
            # Start capture thread
            capture_thread = threading.Thread(target=camera_capture_thread, daemon=True)
            capture_thread.start()
            
            return True
        else:
            logger.error("Failed to connect to camera")
            return False
            
    except Exception as e:
        logger.error(f"Error initializing camera: {e}")
        return False


if __name__ == '__main__':
    logger.info("Starting Siyi Camera Streaming Application")
    
    # Initialize MQTT
    init_mqtt()
    
    # Initialize camera
    init_camera()
    
    # Note: In production, use a proper WSGI server like gunicorn
    logger.info(f"Starting Flask server on {Config.FLASK_HOST}:{Config.FLASK_PORT}")
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
        threaded=True
    )
