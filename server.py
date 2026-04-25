import socket
import ssl
import threading
import time

HOST = "0.0.0.0"
PORT = 5000

clients = []
scores = {}
answers = {}
response_times = {}
latencies = {}

lock = threading.Lock()
quiz_started = False

questions = [
    {
        "question": "Capital of France",
        "options": ["Berlin", "Madrid", "Paris", "Rome"],
        "answer": "C"
    },
    {
        "question": "5 + 7",
        "options": ["10", "11", "12", "13"],
        "answer": "C"
    },
    {
        "question": "Python creator",
        "options": ["Elon Musk", "Guido van Rossum", "Linus Torvalds", "Bill Gates"],
        "answer": "B"
    }
]


# ---------------- BROADCAST ----------------
def broadcast(message):
    with lock:
        current_clients = list(clients)

    for conn, name in current_clients:
        try:
            conn.sendall((message + "\n").encode())
        except:
            pass


# ---------------- LATENCY (NON-BLOCKING) ----------------
def measure_latency(conn, name):
    # Temporary safe fallback
    latencies[name] = 0.1


# ---------------- CLIENT HANDLER ----------------
def handle_client(conn, addr):
    print("🔥 NEW CONNECTION ATTEMPT")   
    global quiz_started

    try:
        conn.sendall(b"Enter your name: ")
        name = conn.recv(1024).decode().strip()

        if not name:
            conn.close()
            return

        with lock:
            clients.append((conn, name))
            scores[name] = 0
            start_quiz = not quiz_started
            quiz_started = True

        print(f"{name} connected from {addr}")

        if start_quiz:
            threading.Thread(target=quiz_loop, daemon=True).start()

        while True:
            data = conn.recv(1024)

            if not data:
                break

            msg = data.decode().strip()

            # Ignore PONG messages
            if msg.upper() == "PONG":
                continue

            answer = msg.lower()

            with lock:
                answers[name] = answer
                response_times[name] = time.time()

    except:
        pass

    finally:
        print(f"{addr} disconnected")

        with lock:
            clients[:] = [(c, n) for c, n in clients if c != conn]
            scores.pop(name, None)
            answers.pop(name, None)
            response_times.pop(name, None)
            latencies.pop(name, None)

        conn.close()


# ---------------- QUIZ LOOP ----------------
def quiz_loop():
    global quiz_started

    broadcast("Quiz starting in 5 seconds...\n")
    time.sleep(5)

    for q in questions:

        with lock:
            answers.clear()

        # ---------------- QUESTION ----------------
        q_text = q["question"]
        opts = q["options"]

        formatted = f"\nWhat is the {q_text}?\n"
        formatted += f"A. {opts[0]}\nB. {opts[1]}\nC. {opts[2]}\nD. {opts[3]}\n"
        formatted += "(Type A, B, C, or D)\n"

        broadcast(formatted)

        # ---------------- TIMER ----------------
        accepting_answers = True

        for i in range(10, 0, -1):
            broadcast(f"TIMER:{i}")
            time.sleep(1)

        accepting_answers = False

        # ---------------- EVALUATION ----------------
        correct = q["answer"]

        with lock:
            for player, ans in answers.items():
                if ans.upper() == correct:
                    scores[player] += 1

        # ---------------- RESULT ----------------
        broadcast(f"\nCorrect Answer: {correct}\n")

        # ---------------- LEADERBOARD ----------------
        leaderboard = "\n--- Leaderboard ---\n"

        with lock:
            for player, score in scores.items():
                leaderboard += f"{player}: {score}\n"

        broadcast(leaderboard)

    # ---------------- END QUIZ ----------------
    broadcast("\nQuiz finished!\n")

    final = "\nFINAL SCORES\n"

    with lock:
        for player, score in scores.items():
            final += f"{player}: {score}\n"

    broadcast(final)

    with lock:
        quiz_started = False


# ---------------- SERVER START ----------------
def start_server():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("server.crt", "server.key")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind((HOST, PORT))
    sock.listen(5)

    secure_socket = context.wrap_socket(sock, server_side=True)

    print("🚀 Server started and waiting for connections...")

    while True:
        try:
            conn, addr = secure_socket.accept()
        except ssl.SSLError:
            print("TLS handshake failed")
            continue

        threading.Thread(
            target=handle_client,
            args=(conn, addr),
            daemon=True
        ).start()


if __name__ == "__main__":
    start_server()