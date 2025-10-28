# Siyi A2 Mini Camera Streaming Application

A Flask-based web application for controlling and streaming video from a Siyi A2 Mini single-axis gimbal camera over Ethernet, with MQTT integration for remote control and telemetry.

## Features

- **Low-Latency Video Streaming**: Optimized MJPEG streaming with configurable quality settings
- **Gimbal Control**: Interactive joystick and keyboard controls for precise gimbal positioning
- **Zoom Control**: Smooth zoom control with presets and slider
- **MQTT Integration**: Remote control and telemetry via MQTT
- **VPN Support**: Works seamlessly over VPN connections
- **Responsive UI**: Modern, intuitive web interface with real-time status updates
- **Keyboard Shortcuts**: Quick access to common functions

## Hardware Requirements

- Raspberry Pi 4 (or similar Linux system)
- Siyi A2 Mini camera with single-axis gimbal
- Ethernet connection between RPi and camera
- Optional: MQTT broker for remote control

## Installation

### 1. Clone or copy the project files to your Raspberry Pi

```bash
cd /path/to/project
```

### 2. Install system dependencies

```bash
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv libopencv-dev python3-opencv
```

### 3. Create and activate virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the application

```bash
cp .env.example .env
nano .env
```

Edit the `.env` file with your specific settings:
- `CAMERA_IP`: Your Siyi camera's IP address (default: 192.168.144.25)
- `MQTT_BROKER`: Your MQTT broker address
- `STREAM_WIDTH` and `STREAM_HEIGHT`: Adjust for your bandwidth
- `JPEG_QUALITY`: Lower for faster streaming, higher for better quality (70-85 recommended)

## Configuration

### Camera Network Setup

The Siyi A2 Mini typically uses the following default settings:
- IP Address: `192.168.144.25`
- Control Port: `37260`
- RTSP Stream Port: `8554`

Make sure your Raspberry Pi is on the same network:

```bash
# Set static IP on your RPi (example)
sudo nano /etc/dhcpcd.conf

# Add:
interface eth0
static ip_address=192.168.144.100/24
```

### MQTT Setup (Optional)

If using MQTT for remote control:

```bash
# Install Mosquitto MQTT broker
sudo apt-get install -y mosquitto mosquitto-clients

# Enable and start
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

### VPN Setup (Optional)

If accessing over VPN, ensure your VPN interface is configured:

```bash
# Check VPN interface
ip addr show

# Update VPN_INTERFACE in .env if needed
```

## Usage

### Running the Application

#### Development Mode

```bash
python3 app.py
```

#### Production Mode (Recommended)

```bash
gunicorn --bind 0.0.0.0:5000 --workers 2 --threads 4 --timeout 120 app:app
```

### Accessing the Interface

Open a web browser and navigate to:
- Local: `http://localhost:5000`
- Network: `http://<raspberry-pi-ip>:5000`
- VPN: `http://<vpn-ip>:5000`

### Keyboard Shortcuts

- **Arrow Keys**: Control gimbal position
- **+ / -**: Zoom in/out
- **C**: Center gimbal
- **Space**: Take photo
- **R**: Toggle recording
- **F**: Auto focus

### MQTT Control

Publish commands to `siyi/camera/command` topic:

```json
// Gimbal control
{
  "type": "gimbal_control",
  "yaw": 45,
  "pitch": -20
}

// Zoom control
{
  "type": "zoom",
  "level": 2.5
}

// Center gimbal
{
  "type": "center"
}

// Take photo
{
  "type": "photo"
}

// Recording
{
  "type": "record",
  "action": "start"  // or "stop"
}
```

Status updates are published to `siyi/camera/status` topic.

## Performance Optimization

### For Low-Latency Streaming

1. **Reduce Resolution**: Set `STREAM_WIDTH=960` and `STREAM_HEIGHT=540` in `.env`
2. **Lower JPEG Quality**: Set `JPEG_QUALITY=70` for faster encoding
3. **Minimize Buffer**: Keep `MAX_FRAME_BUFFER=1` (default)
4. **Network Optimization**:
   ```bash
   # Increase network buffer sizes
   sudo sysctl -w net.core.rmem_max=26214400
   sudo sysctl -w net.core.rmem_default=26214400
   ```

### For Better Quality

1. **Increase Resolution**: Set `STREAM_WIDTH=1920` and `STREAM_HEIGHT=1080`
2. **Higher JPEG Quality**: Set `JPEG_QUALITY=90`
3. **Ensure Good Network**: Use wired Ethernet, avoid WiFi if possible

## Systemd Service (Auto-start on boot)

Create a systemd service file:

```bash
sudo nano /etc/systemd/system/siyi-camera.service
```

Add:

```ini
[Unit]
Description=Siyi Camera Streaming Service
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/path/to/project
Environment="PATH=/path/to/project/venv/bin"
ExecStart=/path/to/project/venv/bin/gunicorn --bind 0.0.0.0:5000 --workers 2 --threads 4 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable siyi-camera
sudo systemctl start siyi-camera
```

## Troubleshooting

### Camera Not Connecting

1. Check network connectivity:
   ```bash
   ping 192.168.144.25
   ```

2. Verify camera is powered on and Ethernet cable is connected

3. Check camera IP in camera settings or documentation

### Video Stream Not Working

1. Test RTSP stream directly:
   ```bash
   ffplay rtsp://192.168.144.25:8554/main.264
   ```

2. Check OpenCV installation:
   ```bash
   python3 -c "import cv2; print(cv2.__version__)"
   ```

3. Try UDP stream as fallback (modify `siyi_camera.py` if needed)

### High Latency

1. Reduce resolution and JPEG quality in `.env`
2. Check network bandwidth: `iperf3 -c <camera-ip>`
3. Ensure no other applications are using bandwidth
4. Consider using wired connection instead of WiFi

### MQTT Not Working

1. Check MQTT broker is running:
   ```bash
   sudo systemctl status mosquitto
   ```

2. Test MQTT connection:
   ```bash
   mosquitto_sub -h localhost -t "siyi/#" -v
   ```

## API Endpoints

- `GET /`: Main web interface
- `GET /video_feed`: MJPEG video stream
- `GET /api/status`: Camera status (JSON)
- `POST /api/control/gimbal`: Control gimbal position
- `POST /api/control/zoom`: Control zoom level
- `POST /api/control/center`: Center gimbal

## License

MIT License - feel free to modify and use for your projects.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Acknowledgments

- Siyi Technology for the A2 Mini camera
- Flask and OpenCV communities
- MQTT/Paho project
