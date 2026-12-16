import datetime


def my_generator():
    x = 0
    y = 10
    while True:
        x = yield x
        print("Received:", y)

# 使用 send() 方法向生成器发送值
my_generator = my_generator()
next(my_generator)  # 初始化生成器
my_generator.send(4)
my_generator.send(20)
print(datetime.date.today())