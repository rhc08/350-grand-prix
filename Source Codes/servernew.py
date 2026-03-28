import socket
import threading
import time
import sqlite3
import smtplib
from email.mime.text import MIMEText
import random
import json

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # creating the server socket
server.bind((socket.gethostbyname(socket.gethostname()), 8005))

clients_repo = {}  # a dictionary that stores the available players and the address they will use to play
requests_repo = {}  # a dictionary that will store the requests made to a player
response_repo = {}  # a dictionary that will store the response of a player's request
portnumbers = [] # a list that will store used port numbers
level_req={}

def create_database():
    '''creating necessary database'''
    with sqlite3.connect("Car_racing_game.db") as conn:
        cursor = conn.cursor()
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS userInfo(
                            email text, 
                            password text, 
                            username text, 
                            name text)
                       ''')
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS wins(
                           username text,
                           counter intiger DEFAULT 0)
                       ''')
        conn.commit()
def get_wins(username):
    with sqlite3.connect("Car_racing_game.db") as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT counter FROM wins WHERE username = ?", (username,))
        result = cursor.fetchone()
        return result[0] if result else 0
def handle_client_log_reg(client_socket,addr):
    '''handles process of registration and logging in'''
    while True :
        client_socket.send("Welcome! Please type \"register\" to register or \"log in\" to log in ".encode('utf-8'))
        choice=client_socket.recv(1024).decode('utf-8')
        if choice == "register":
            if handle_client_reg(client_socket) != "False":
                x = handle_client_login(client_socket)
                if x!="False":
                    return x
                else:
                    continue
            else: 
                continue
        elif choice =="log in":
            x = handle_client_login(client_socket)
            if x!="False":
                return x
            else:
                continue
        else :
            print("INVALID CHOICE")
            return "False"

def handle_client_login(client_socket):
    with sqlite3.connect("Car_racing_game.db") as conn:
        cursor = conn.cursor()
        username = client_socket.recv(1024).decode('utf-8').lower()
        print(f"username: {username}")
        hashed_password = client_socket.recv(1024).decode('utf-8')
        print(f"password: {hashed_password}") 
        cursor.execute("SELECT * FROM userInfo WHERE username=? AND password=?",(username, hashed_password)) #checks if user pass pair exists
        user=cursor.fetchone()
        if user: #if user,pass exists in database
            client_socket.send("login successful.".encode('utf-8'))
            print()
            if portnumbers==[]:
                port=13000
                portnumbers.append(port)
            else:
                port = portnumbers[len(portnumbers)-1]+1
                portnumbers.append(port)
            client_socket.send(str(port).encode('utf-8'))
            time.sleep(0.5)
            # client_socket.send("CAR".encode('utf-8'))
            car = int(client_socket.recv(1024).decode('utf-8'))
            clients_repo[username] = (addr[0], port,car,0)
            return username
        else :
            client_socket.send("Invalid username or password, please try again or register!".encode('utf-8'))
            return "False"

def handle_client_reg(client_socket):
    with sqlite3.connect("Car_racing_game.db") as conn:
        cursor = conn.cursor()
        
        name = client_socket.recv(1024).decode('utf-8')
        email = client_socket.recv(1024).decode('utf-8')
        username = client_socket.recv(1024).decode('utf-8').lower()
        hashed_password = client_socket.recv(1024).decode('utf-8')

        if username in clients_repo:
            client_socket.send("Username already exists, please try a different username, or log in with your account.".encode('utf-8'))
            return False
        try :
            cursor.execute("INSERT INTO userInfo (name, email, username, password) VALUES (?, ?, ?, ?)", (name, email, username, hashed_password))
            conn.commit()
            '''sender_email = "verify.crg@outlook.com"
            sender_password = "eece.350_fun"
            smtp_server = "smtp.office365.com"
            smtp_port = 587
            code = str(random.randint(100000, 999999))
            msg = MIMEText(f"Your verification code is: {code}")
            msg["Subject"] = "Verify Your Car Racing Game Account"
            msg["From"] = sender_email
            msg["To"] = email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, email, msg.as_string())
            client_socket.send("Please enter the 6-digit-verification code you received by email.".encode('utf-8'))
            rec_code = client_socket.recv(1024).decode('utf-8')
            if rec_code == code:
                client_socket.send("Account verified. Please log in with your new account.".encode('utf-8'))
            else:
                client_socket.send("Wrong code!".encode("utf-8"))'''
            client_socket.send("Account verified. Please log in with your new account.".encode('utf-8'))
            return True            
        except sqlite3.IntegrityError:
            client_socket.send("Username already exists, please try a different username, or log in with your account.".encode('utf-8'))
            return False
     
# mainly responsible of taking the username, port number, and car selection and adding the player to the dictionary clients_repo
def setting_up_client1(conn, addr):
    valid_user = False
    valid_port=False
    s = "Enter your username:"
    user = ""
    port = None
    while not valid_user:
        conn.send(f"{s}".encode('utf-8'))
        user = conn.recv(1024).decode('utf-8')
        if user in clients_repo:
            s = "Username already in use. Enter another username:"
            continue
        valid_user = True
        clients_repo[user] = ""
        conn.send("VALIDEnter your port number:".encode("utf-8"))
        while not valid_port:
            port = int(conn.recv(1024).decode('utf-8'))
            if port in portnumbers:
                s = "Error. Port number already takem. Enter another one!"
                conn.send(s.encode('utf-8'))
                continue
            valid_port = True
            portnumbers.append(port)
    conn.send("You are successfully registered in the server".encode('utf-8'))
    
    s ="Please select your car for this session: "
    conn.send(f"{s}".encode('utf-8'))
    car = int(conn.recv(1024).decode('utf-8'))
    conn.send("Car chosen successfully.".encode('utf-8'))
    clients_repo[user] = (addr[0], port,car,0)
    return user


# responsible of getting the available players (other than the one asking for the list) from the clients_repo dictionary
# and formatting them in a list where each element is a string containing the player's username, IP and port number
def get_players_list(user):
    available_player = 0
    player_list = []
    for i in clients_repo.keys():
        if i != user and clients_repo[i] != '':
            win_count = get_wins(i)
            available_player += 1
            entry = i + ',' + clients_repo[i][0] + ',' + str(clients_repo[i][1]) + ',' + str(clients_repo[i][2]) + ',' + str(win_count)
            player_list.append(entry)
    return available_player, player_list  # returns the available players' list and their number


# handles the communication between the client and the server. Everything happens here.
def handle_client(conn, addr):
    user = handle_client_log_reg(conn, addr)  # adding the player to the clients_repo
    # as long as two players aren't matched, we want to keep iterating and sending to the player the requests he got or
    # prompt him to request playing with a certain user
    not_playing = True
    while not_playing:
        available_player, player_list = get_players_list(user)
        connected = False
    
        if user in requests_repo:
            # Process incoming requests first
            if available_player == 0:
                conn.send("You are the only player online. Wait for requests or updates.".encode('utf-8'))
            else:
                conn.send("There are other players.".encode('utf-8'))
            time.sleep(0.5)
            conn.send("REQUESTS".encode('utf-8'))
            for i in requests_repo[user]:
                if not connected:
                    conn.send(f"PLAYER{i}".encode('utf-8'))
                    conn.send(level_req[user].encode('utf-8'))
                    response = conn.recv(1024).decode('utf-8')
                    response_repo[i][0] = response
                    if response == "Yes":
                        connected = True
                        not_playing = False
                        conn.close()
                else:
                    response_repo[i][0] = 'No'
            if not connected:
                conn.send("NONE".encode('utf-8'))
        elif available_player != 0:
            # If no incoming requests, let the user send a request
            if available_player == 0:
                conn.send("You are the only player online. Wait for requests or updates.".encode('utf-8'))
            else:
                conn.send("There are other players.".encode('utf-8'))
            time.sleep(0.5)
            conn.send("RESPONSE".encode('utf-8'))
            conn.send("Do you want to play with one of the following player:\n".encode('utf-8'))
            json_data = json.dumps(player_list)
            conn.sendall(json_data.encode('utf-8'))
            response = conn.recv(1024).decode('utf-8')
            if response != "No":
                level = conn.recv(1024).decode('utf-8')
                level_req[response] = level
                if response not in clients_repo:
                    conn.send("Invalid username. Error in entered name or player no longer available".encode('utf-8'))
                else:
                    if response not in requests_repo:
                        requests_repo[response] = [user]
                    else:
                        requests_repo[response].append(user)
    
                    response_repo[user] = ['', response, time.time(), -1]
                    print("Waiting for user response")
                    while response_repo[user][0] == '':
                        if response in response_repo and response_repo[response][1] == user:
                            response_repo[user][0] = 'Yes'
                            if response_repo[user][2] < response_repo[response][2]:
                                response_repo[user][3] = 1
                            else:
                                response_repo[user][3] = 0
                        pass
                    print("Got response")
                    if response_repo[user][0] == 'Yes':
                        if response_repo[user][3] == 1 or response_repo[user][3] == -1:
                            conn.send(f"OK{clients_repo[response][0]},{clients_repo[response][1]}".encode('utf-8'))
                        else:
                            conn.send("OK_RECV".encode('utf-8'))
                        del requests_repo[response]
                        conn.close()
                        not_playing = False
                    else:
                        requests_repo[response].remove(user)
                        conn.send("Request denied.".encode('utf-8'))
                    del response_repo[user]
            else:
                conn.send("DO NOTHING".encode('utf-8'))
        else:
            # If no players available at all
            conn.send("You are the only player online. Wait for requests or updates.".encode('utf-8'))
            time.sleep(0.5)
            conn.send("NOTHING".encode('utf-8'))
# starting the server, accepting connections, and starting threads
create_database()
server.listen()
print("Server is starting...")
running = True
while running:
    conn, addr = server.accept()
    print("Connection established. Address of client", addr)
    client_thread = threading.Thread(target=handle_client, args=(conn, addr))
    client_thread.start()
    print("Number of active threads:", threading.activeCount() - 1)
