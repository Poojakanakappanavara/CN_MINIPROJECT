import socket
import ssl
import threading
import sys
import os 
os.system("")

HOST = "localhost"
PORT = 5000

def receive_messages(sock):
    timer_printed = False
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                break

            msg = data.decode().strip()

            # 🎯 TIMER HANDLING (SAFE)
            if msg.startswith("TIMER:"):
                t = msg.split(":")[1]

                if not timer_printed:
                    print(f"\nTimer: {t}s remaining...")
                    print("Your Answer: ", end="", flush=True)
                    timer_printed = True
                else:
                    # ONLY move up ONE line (timer line)
                    sys.stdout.write("\033[F")   # go to timer line
                    sys.stdout.write("\033[K")   # clear line
                    print(f"Timer: {t}s remaining...")

                    # DO NOT TOUCH input line
                    print("Your Answer: ", end="", flush=True)

            else:
                timer_printed = False
                print("\n" + msg)

        except:
            break

def send_input(sock):
    while True:
        try:
            user_input = input().strip()

            if user_input:
                sock.sendall(user_input.encode())

                # 🔥 MOVE CURSOR BACK UP after Enter
                sys.stdout.write("\033[F")  # go up 1 line
                sys.stdout.write("\033[K")  # clear line
                print(f"Your Answer: {user_input}", end="", flush=True)

        except:
            break

def start_client():
    context = ssl._create_unverified_context()

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    secure_sock = context.wrap_socket(sock, server_hostname=HOST)

    print("🔌 Connecting...")
    secure_sock.connect((HOST, PORT))
    print("✅ Connected!")

    # RECEIVE ONCE (TEST)
    data = secure_sock.recv(1024)
    print(data.decode())

    # SEND NAME
    secure_sock.sendall(b"Neal\n")

    # KEEP READING
    # Start receiver thread
    threading.Thread(target=receive_messages, args=(secure_sock,), daemon=True).start()

    # Start input thread
    threading.Thread(target=send_input, args=(secure_sock,), daemon=True).start()

    # Keep main thread alive
    while True:
        pass


if __name__ == "__main__":
    start_client()