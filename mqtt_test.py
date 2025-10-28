#!/usr/bin/env python3
"""
MQTT Test Script
Test MQTT connectivity and send sample commands
"""

import paho.mqtt.client as mqtt
import json
import time
import sys


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✓ Connected to MQTT broker")
        client.subscribe("siyi/#")
        print("✓ Subscribed to siyi/# topics")
    else:
        print(f"✗ Connection failed with code {rc}")


def on_message(client, userdata, msg):
    print(f"\n📨 Received message on {msg.topic}:")
    try:
        payload = json.loads(msg.payload.decode())
        print(json.dumps(payload, indent=2))
    except:
        print(msg.payload.decode())


def main():
    broker = input("MQTT Broker address (default: localhost): ").strip() or "localhost"
    port = input("MQTT Port (default: 1883): ").strip() or "1883"
    
    print(f"\n🔌 Connecting to {broker}:{port}...")
    
    client = mqtt.Client(client_id="siyi_test_client")
    client.on_connect = on_connect
    client.on_message = on_message
    
    try:
        client.connect(broker, int(port), 60)
        client.loop_start()
        
        time.sleep(2)
        
        print("\n" + "="*50)
        print("MQTT Test Menu")
        print("="*50)
        print("1. Center gimbal")
        print("2. Set gimbal angle (yaw=45, pitch=-20)")
        print("3. Set zoom to 2x")
        print("4. Take photo")
        print("5. Start recording")
        print("6. Stop recording")
        print("7. Listen for messages (30 seconds)")
        print("0. Exit")
        print("="*50)
        
        while True:
            choice = input("\nEnter choice: ").strip()
            
            if choice == "0":
                break
            elif choice == "1":
                cmd = {"type": "center"}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent center command")
            elif choice == "2":
                cmd = {"type": "gimbal_control", "yaw": 45, "pitch": -20}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent gimbal control command")
            elif choice == "3":
                cmd = {"type": "zoom", "level": 2.0}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent zoom command")
            elif choice == "4":
                cmd = {"type": "photo"}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent photo command")
            elif choice == "5":
                cmd = {"type": "record", "action": "start"}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent start recording command")
            elif choice == "6":
                cmd = {"type": "record", "action": "stop"}
                client.publish("siyi/camera/command", json.dumps(cmd))
                print("✓ Sent stop recording command")
            elif choice == "7":
                print("📡 Listening for messages for 30 seconds...")
                time.sleep(30)
            else:
                print("Invalid choice")
        
        client.loop_stop()
        client.disconnect()
        print("\n👋 Disconnected")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
