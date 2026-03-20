import socket
import threading
import sys
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64

# =========================
# 🔐 ENCRYPTION FUNCTIONS (AES-CBC)
# =========================
def pad(msg):
    return msg + b' ' * (16 - len(msg) % 16)

def encrypt(message, key):
    key = key.ljust(16)[:16]  # ensure 16 bytes
    iv = get_random_bytes(16)
    cipher = AES.new(key.encode(), AES.MODE_CBC, iv)

    padded = pad(message.encode())
    encrypted = cipher.encrypt(padded)

    return base64.b64encode(iv + encrypted)

def decrypt(ciphertext, key):
    key = key.ljust(16)[:16]
    data = base64.b64decode(ciphertext)

    iv = data[:16]
    encrypted = data[16:]

    cipher = AES.new(key.encode(), AES.MODE_CBC, iv)
    decrypted = cipher.decrypt(encrypted)

    return decrypted.decode().strip()

# =========================
# 🌐 SERVER CODE
# =========================
clients = []

def handle_client(client_socket, addr, key):
    print(f"[NEW CONNECTION] {addr}")

    while True:
        try:
            msg = client_socket.recv(1024)
            if not msg:
                continue

            decrypted_msg = decrypt(msg, key)
            print(f"[{addr}] {decrypted_msg}")

            # 📝 Logging
            with open("chat_log.txt", "a") as f:
                f.write(f"{addr}: {decrypted_msg}\n")

            broadcast(msg, client_socket)

        except Exception as e:
            print(f"[DISCONNECTED] {addr}")
            break

    clients.remove(client_socket)
    client_socket.close()

def broadcast(message, sender_socket):
    for client in clients:
        if client != sender_socket:
            try:
                client.send(message)
            except:
                client.close()
                clients.remove(client)

def start_server(host='127.0.0.1', port=6000):
    key = input("Enter secret key: ")
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen()

    print(f"[SERVER STARTED] {host}:{port}")

    while True:
        client_socket, addr = server.accept()
        clients.append(client_socket)

        thread = threading.Thread(target=handle_client, args=(client_socket, addr, key))
        thread.start()

# =========================
# 💻 CLIENT CODE
# =========================
def receive_messages(client, key):
    while True:
        try:
            msg = client.recv(1024)
            if msg:
                print("\n💬", decrypt(msg, key))
        except:
            print("\n[DISCONNECTED]")
            break

def start_client(host='127.0.0.1', port=6000):
    key = input("Enter secret key: ")

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        client.connect((host, port))
    except:
        print("[ERROR] Cannot connect to server")
        return

    print("[CONNECTED]")

    thread = threading.Thread(target=receive_messages, args=(client, key))
    thread.daemon = True
    thread.start()

    while True:
        try:
            message = input()
            encrypted_msg = encrypt(message, key)
            client.send(encrypted_msg)
        except:
            print("[ERROR] Connection lost")
            break

# =========================
# 🚀 MAIN
# =========================
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 encrypted_chat.py server|client")
        sys.exit()

    mode = sys.argv[1]

    if mode == "server":
        start_server()
    elif mode == "client":
        start_client()
    else:
        print("Invalid mode")
