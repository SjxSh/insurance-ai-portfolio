# hang_server.py  —— 另开终端跑它
import socket, time
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", 7000)); s.listen(5)
print("hang server on 7000, accept 后故意不回数据")
while True:
    conn,_=s.accept()
    time.sleep(600)            # 吞掉连接不 send -> 触发 read timeout