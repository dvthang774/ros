# Kobuki ROS Navigation & Motion Guide

> Legacy note: the direct Kobuki topic `/mobile_base/commands/velocity` below is useful for low-level diagnostics, but it is not the WebUI control contract. The current runtime separates `/cmd_vel_mux/input/teleop` for manual control and `/cmd_vel_mux/input/navi` for autonomous/task motion. Arm control is isolated on `/manipulation_cmd`; see [arm-control.md](arm-control.md).

## 1. Khởi động ROS Master

```bash
roscore
```

---

## 2. Source Workspace

```bash
source /opt/ros/kinetic/setup.bash
source ~/kobuki/devel/setup.bash
```

---

## 3. Khởi động Kobuki

```bash
roslaunch kobuki_node minimal.launch
```

Kiểm tra node:

```bash
rosnode list
```

Kết quả:

```
/diagnostic_aggregator
/mobile_base
/mobile_base_nodelet_manager
/rosout
```

---

# 4. Kiểm tra Topic

Liệt kê topic:

```bash
rostopic list
```

Các topic quan trọng:

```
/mobile_base/commands/velocity
/mobile_base/sensors/core
/mobile_base/events/*
/odom
```

---

# 5. Kiểm tra kiểu dữ liệu

```bash
rostopic type /mobile_base/commands/velocity
```

Kết quả

```
geometry_msgs/Twist
```

```bash
rostopic type /odom
```

```
nav_msgs/Odometry
```

---

# 6. Kiểm tra tốc độ publish

Cảm biến Kobuki

```bash
rostopic hz /mobile_base/sensors/core
```

Ví dụ

```
average rate: ~20 Hz
```

Odometry

```bash
rostopic hz /odom
```

Ví dụ

```
average rate: ~20 Hz
```

---

# 7. Kiểm tra Publisher / Subscriber

```bash
rostopic info /mobile_base/commands/velocity
```

Ví dụ

```
Publishers:
/turtlebot_teleop

Subscribers:
/mobile_base_nodelet_manager
```

---

# 8. Điều khiển bằng Teleop

Do package turtlebot publish vào

```
/turtlebot_teleop/cmd_vel
```

nên cần remap:

```bash
rosrun turtlebot_teleop turtlebot_teleop_key \
/turtlebot_teleop/cmd_vel:=/mobile_base/commands/velocity
```

Phím điều khiển

```
u i o
j k l
m , .
```

| Phím | Chức năng |
|-------|-----------|
| i | Tiến |
| , | Lùi |
| j | Quay trái |
| l | Quay phải |
| k | Dừng |

---

# 9. Theo dõi lệnh vận tốc

```bash
rostopic echo /mobile_base/commands/velocity
```

Ví dụ

```yaml
linear:
  x: 0.2
angular:
  z: 0.0
```

Lùi

```yaml
linear:
  x: -0.2
```

---

# 10. Điều khiển trực tiếp bằng ROS Topic

Tiến

```bash
rostopic pub -r 10 \
/mobile_base/commands/velocity \
geometry_msgs/Twist \
'{linear:{x:0.15,y:0,z:0},
  angular:{x:0,y:0,z:0}}'
```

Lùi

```bash
rostopic pub -r 10 \
/mobile_base/commands/velocity \
geometry_msgs/Twist \
'{linear:{x:-0.15,y:0,z:0},
  angular:{x:0,y:0,z:0}}'
```

Quay trái

```bash
rostopic pub -r 10 \
/mobile_base/commands/velocity \
geometry_msgs/Twist \
'{linear:{x:0,y:0,z:0},
  angular:{x:0,y:0,z:0.5}}'
```

Quay phải

```bash
rostopic pub -r 10 \
/mobile_base/commands/velocity \
geometry_msgs/Twist \
'{linear:{x:0,y:0,z:0},
  angular:{x:0,y:0,z:-0.5}}'
```

Dừng

```bash
rostopic pub -1 \
/mobile_base/commands/velocity \
geometry_msgs/Twist \
'{linear:{x:0,y:0,z:0},
  angular:{x:0,y:0,z:0}}'
```

---

# 11. Theo dõi Odometry

Xem toàn bộ

```bash
rostopic echo /odom
```

Xem vận tốc

```bash
rostopic echo /odom/twist/twist
```

Xem vị trí

```bash
rostopic echo /odom/pose/pose
```

---

# 12. Bật Motor

```bash
rostopic pub -1 \
/mobile_base/commands/motor_power \
kobuki_msgs/MotorPower \
'{state:1}'
```

---

# 13. Kiểm tra trạng thái robot

```bash
rostopic echo -n 1 /mobile_base/sensors/core
```

Thông tin:

- Battery
- Charger
- Wheel Drop
- Bumper
- Cliff
- Encoder

---

# 14. Topic quan trọng cho Navigation

| Topic | Ý nghĩa |
|--------|----------|
| /mobile_base/commands/velocity | Gửi lệnh vận tốc |
| /odom | Odometry |
| /mobile_base/sensors/core | Encoder + Battery + Safety |
| /mobile_base/events/bumper | Va chạm |
| /mobile_base/events/cliff | Cảm biến chống rơi |
| /mobile_base/events/wheel_drop | Nhấc bánh |
| /mobile_base/sensors/imu_data | IMU |

---

# 15. Luồng điều khiển

```
Keyboard
      │
      ▼
turtlebot_teleop
      │
      ▼
/mobile_base/commands/velocity
      │
      ▼
Kobuki Driver
      │
      ▼
Motor Controller
      │
      ▼
Encoder
      │
      ▼
/odom
```

---

# 16. Luồng lập trình cho Robot

```
Python Node

Subscribe:
/odom

Publish:
/mobile_base/commands/velocity

↓

Tính quãng đường

↓

Đủ 0.5m

↓

Stop

↓

Sleep 3s

↓

Lùi 0.5m

↓

Stop
```

Ubuntu đang có IP Wi-Fi là:

wlp0s20f3
inet 10.1.2.214/24
