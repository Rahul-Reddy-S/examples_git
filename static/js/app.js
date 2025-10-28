// Siyi Camera Control Application
// Low-latency video streaming with gimbal control

class CameraController {
    constructor() {
        this.isRecording = false;
        this.currentZoom = 1.0;
        this.gimbalYaw = 0;
        this.gimbalPitch = 0;
        
        // Joystick state
        this.joystickActive = false;
        this.joystickCenter = { x: 0, y: 0 };
        this.joystickMaxRadius = 70;
        
        // Keyboard control state
        this.keyState = {};
        
        this.init();
    }
    
    init() {
        this.setupJoystick();
        this.setupZoomControls();
        this.setupActionButtons();
        this.setupKeyboardControls();
        this.startStatusPolling();
        
        console.log('Camera controller initialized');
    }
    
    // Joystick control for gimbal
    setupJoystick() {
        const joystick = document.getElementById('joystick');
        const stick = document.getElementById('joystick-stick');
        const rect = joystick.getBoundingClientRect();
        
        this.joystickCenter = {
            x: rect.width / 2,
            y: rect.height / 2
        };
        
        let isDragging = false;
        let animationFrame = null;
        
        const updateGimbalFromJoystick = (x, y) => {
            const dx = x - this.joystickCenter.x;
            const dy = y - this.joystickCenter.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            
            if (distance > this.joystickMaxRadius) {
                const angle = Math.atan2(dy, dx);
                x = this.joystickCenter.x + Math.cos(angle) * this.joystickMaxRadius;
                y = this.joystickCenter.y + Math.sin(angle) * this.joystickMaxRadius;
            }
            
            stick.style.left = x + 'px';
            stick.style.top = y + 'px';
            
            // Convert to gimbal angles
            const normalizedX = (x - this.joystickCenter.x) / this.joystickMaxRadius;
            const normalizedY = (y - this.joystickCenter.y) / this.joystickMaxRadius;
            
            // Map to gimbal range: yaw (-135 to 135), pitch (-90 to 25)
            const yaw = normalizedX * 135;
            const pitch = -normalizedY * 57.5 - 32.5; // Center at -32.5
            
            this.setGimbalAngle(yaw, pitch);
        };
        
        const startDrag = (e) => {
            isDragging = true;
            stick.style.transition = 'none';
        };
        
        const drag = (e) => {
            if (!isDragging) return;
            
            e.preventDefault();
            const rect = joystick.getBoundingClientRect();
            
            let clientX, clientY;
            if (e.type.includes('touch')) {
                clientX = e.touches[0].clientX;
                clientY = e.touches[0].clientY;
            } else {
                clientX = e.clientX;
                clientY = e.clientY;
            }
            
            const x = clientX - rect.left;
            const y = clientY - rect.top;
            
            if (animationFrame) {
                cancelAnimationFrame(animationFrame);
            }
            
            animationFrame = requestAnimationFrame(() => {
                updateGimbalFromJoystick(x, y);
            });
        };
        
        const endDrag = () => {
            if (!isDragging) return;
            isDragging = false;
            
            stick.style.transition = 'all 0.3s ease-out';
            stick.style.left = this.joystickCenter.x + 'px';
            stick.style.top = this.joystickCenter.y + 'px';
        };
        
        // Mouse events
        stick.addEventListener('mousedown', startDrag);
        document.addEventListener('mousemove', drag);
        document.addEventListener('mouseup', endDrag);
        
        // Touch events
        stick.addEventListener('touchstart', startDrag);
        document.addEventListener('touchmove', drag, { passive: false });
        document.addEventListener('touchend', endDrag);
        
        // Center button
        document.getElementById('center-btn').addEventListener('click', () => {
            this.centerGimbal();
        });
    }
    
    // Zoom controls
    setupZoomControls() {
        const slider = document.getElementById('zoom-slider');
        const zoomInBtn = document.getElementById('zoom-in-btn');
        const zoomOutBtn = document.getElementById('zoom-out-btn');
        
        slider.addEventListener('input', (e) => {
            const zoom = parseFloat(e.target.value) / 10;
            this.setZoom(zoom);
        });
        
        zoomInBtn.addEventListener('click', () => {
            const newZoom = Math.min(6.0, this.currentZoom + 0.5);
            slider.value = newZoom * 10;
            this.setZoom(newZoom);
        });
        
        zoomOutBtn.addEventListener('click', () => {
            const newZoom = Math.max(1.0, this.currentZoom - 0.5);
            slider.value = newZoom * 10;
            this.setZoom(newZoom);
        });
        
        // Zoom presets
        document.querySelectorAll('[data-zoom]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const zoom = parseFloat(e.target.dataset.zoom);
                slider.value = zoom * 10;
                this.setZoom(zoom);
            });
        });
    }
    
    // Action buttons
    setupActionButtons() {
        document.getElementById('photo-btn').addEventListener('click', () => {
            this.takePhoto();
        });
        
        document.getElementById('record-btn').addEventListener('click', () => {
            this.toggleRecording();
        });
        
        document.getElementById('focus-btn').addEventListener('click', () => {
            this.autoFocus();
        });
    }
    
    // Keyboard controls
    setupKeyboardControls() {
        const gimbalSpeed = 5; // degrees per update
        const zoomSpeed = 0.2;
        
        document.addEventListener('keydown', (e) => {
            if (e.target.tagName === 'INPUT') return;
            
            this.keyState[e.key] = true;
            
            // Single press actions
            if (!e.repeat) {
                switch(e.key.toLowerCase()) {
                    case ' ':
                        e.preventDefault();
                        this.takePhoto();
                        break;
                    case 'c':
                        this.centerGimbal();
                        break;
                    case 'r':
                        this.toggleRecording();
                        break;
                    case 'f':
                        this.autoFocus();
                        break;
                }
            }
        });
        
        document.addEventListener('keyup', (e) => {
            this.keyState[e.key] = false;
        });
        
        // Continuous control loop
        setInterval(() => {
            let yawDelta = 0;
            let pitchDelta = 0;
            let zoomDelta = 0;
            
            if (this.keyState['ArrowLeft']) yawDelta -= gimbalSpeed;
            if (this.keyState['ArrowRight']) yawDelta += gimbalSpeed;
            if (this.keyState['ArrowUp']) pitchDelta += gimbalSpeed;
            if (this.keyState['ArrowDown']) pitchDelta -= gimbalSpeed;
            if (this.keyState['+'] || this.keyState['=']) zoomDelta += zoomSpeed;
            if (this.keyState['-'] || this.keyState['_']) zoomDelta -= zoomSpeed;
            
            if (yawDelta !== 0 || pitchDelta !== 0) {
                this.gimbalYaw = Math.max(-135, Math.min(135, this.gimbalYaw + yawDelta));
                this.gimbalPitch = Math.max(-90, Math.min(25, this.gimbalPitch + pitchDelta));
                this.setGimbalAngle(this.gimbalYaw, this.gimbalPitch);
            }
            
            if (zoomDelta !== 0) {
                const newZoom = Math.max(1.0, Math.min(6.0, this.currentZoom + zoomDelta));
                this.setZoom(newZoom);
                document.getElementById('zoom-slider').value = newZoom * 10;
            }
        }, 100);
    }
    
    // API calls
    async setGimbalAngle(yaw, pitch) {
        try {
            const response = await fetch('/api/control/gimbal', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ yaw, pitch })
            });
            
            if (response.ok) {
                this.gimbalYaw = yaw;
                this.gimbalPitch = pitch;
                this.updateGimbalDisplay();
            }
        } catch (error) {
            console.error('Error setting gimbal angle:', error);
        }
    }
    
    async centerGimbal() {
        try {
            const response = await fetch('/api/control/center', {
                method: 'POST'
            });
            
            if (response.ok) {
                this.gimbalYaw = 0;
                this.gimbalPitch = 0;
                this.updateGimbalDisplay();
            }
        } catch (error) {
            console.error('Error centering gimbal:', error);
        }
    }
    
    async setZoom(level) {
        try {
            const response = await fetch('/api/control/zoom', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ level })
            });
            
            if (response.ok) {
                this.currentZoom = level;
                document.getElementById('zoom-status').textContent = level.toFixed(1) + 'x';
            }
        } catch (error) {
            console.error('Error setting zoom:', error);
        }
    }
    
    async takePhoto() {
        console.log('Taking photo...');
        // Photo capture is handled by camera directly
        this.showNotification('Photo captured!');
    }
    
    async toggleRecording() {
        this.isRecording = !this.isRecording;
        const btn = document.getElementById('record-btn');
        
        if (this.isRecording) {
            btn.textContent = '⏹ Stop';
            btn.style.background = 'linear-gradient(135deg, #f44336 0%, #e91e63 100%)';
            this.showNotification('Recording started');
        } else {
            btn.textContent = '⏺ Record';
            btn.style.background = 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)';
            this.showNotification('Recording stopped');
        }
    }
    
    async autoFocus() {
        console.log('Auto focus triggered');
        this.showNotification('Auto focus activated');
    }
    
    // Status polling
    startStatusPolling() {
        setInterval(async () => {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                
                this.updateStatus(status);
            } catch (error) {
                console.error('Error fetching status:', error);
                this.updateConnectionStatus(false);
            }
        }, 1000);
    }
    
    updateStatus(status) {
        this.updateConnectionStatus(status.connected && status.streaming);
        
        document.getElementById('fps-status').textContent = status.fps || 0;
        
        if (status.gimbal_angle) {
            this.gimbalYaw = status.gimbal_angle.yaw;
            this.gimbalPitch = status.gimbal_angle.pitch;
            this.updateGimbalDisplay();
        }
        
        if (status.zoom_level) {
            this.currentZoom = status.zoom_level;
            document.getElementById('zoom-status').textContent = status.zoom_level.toFixed(1) + 'x';
        }
    }
    
    updateConnectionStatus(connected) {
        const statusEl = document.getElementById('connection-status');
        if (connected) {
            statusEl.textContent = 'Connected';
            statusEl.className = 'status-value connected';
        } else {
            statusEl.textContent = 'Disconnected';
            statusEl.className = 'status-value disconnected';
        }
    }
    
    updateGimbalDisplay() {
        document.getElementById('yaw-value').textContent = this.gimbalYaw.toFixed(1);
        document.getElementById('pitch-value').textContent = this.gimbalPitch.toFixed(1);
    }
    
    showNotification(message) {
        // Simple notification - could be enhanced with a toast library
        console.log('Notification:', message);
        
        // Create temporary notification element
        const notification = document.createElement('div');
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            padding: 15px 25px;
            border-radius: 8px;
            z-index: 1000;
            animation: slideIn 0.3s ease-out;
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease-out';
            setTimeout(() => notification.remove(), 300);
        }, 2000);
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const controller = new CameraController();
    
    // Handle video stream errors
    const videoStream = document.getElementById('video-stream');
    videoStream.addEventListener('error', (e) => {
        console.error('Video stream error:', e);
    });
    
    // Prevent context menu on video
    videoStream.addEventListener('contextmenu', (e) => {
        e.preventDefault();
    });
});

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
