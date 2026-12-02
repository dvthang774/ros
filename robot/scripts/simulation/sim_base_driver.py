#!/usr/bin/env python
import math
import threading
import time

import rospy
from geometry_msgs.msg import PoseStamped, Quaternion, Twist
from nav_msgs.msg import Odometry


def yaw_to_quaternion(yaw):
    half_yaw = yaw * 0.5
    return Quaternion(
        x=0.0,
        y=0.0,
        z=math.sin(half_yaw),
        w=math.cos(half_yaw),
    )


class SimBaseDriver(object):
    def __init__(self):
        self.cmd_vel_topic = rospy.get_param("~cmd_vel_topic", "/cmd_vel_mux/input/teleop")
        self.odom_topic = rospy.get_param("~odom_topic", "/odom")
        self.goal_topic = rospy.get_param("~goal_topic", "/navigation/goal_pose")
        self.publish_rate_hz = float(rospy.get_param("~publish_rate_hz", 20.0))
        self.goal_reach_delay_sec = float(rospy.get_param("~goal_reach_delay_sec", 1.5))
        self.frame_id = rospy.get_param("~frame_id", "odom")
        self.child_frame_id = rospy.get_param("~child_frame_id", "base_link")

        self._lock = threading.Lock()
        self._pose_x = float(rospy.get_param("~initial_x", 0.0))
        self._pose_y = float(rospy.get_param("~initial_y", 0.0))
        self._yaw = float(rospy.get_param("~initial_yaw", 0.0))
        self._linear_x = 0.0
        self._angular_z = 0.0
        self._last_update_time = time.time()
        self._goal_version = 0

        self.odom_pub = rospy.Publisher(self.odom_topic, Odometry, queue_size=20)
        self.cmd_vel_sub = rospy.Subscriber(self.cmd_vel_topic, Twist, self._on_cmd_vel, queue_size=20)
        self.goal_sub = rospy.Subscriber(self.goal_topic, PoseStamped, self._on_goal, queue_size=5)

        rospy.loginfo(
            "sim_base_driver ready: cmd_vel_topic=%s odom_topic=%s goal_topic=%s",
            self.cmd_vel_topic,
            self.odom_topic,
            self.goal_topic,
        )

    def _on_cmd_vel(self, message):
        with self._lock:
            self._linear_x = float(message.linear.x)
            self._angular_z = float(message.angular.z)

    def _on_goal(self, message):
        with self._lock:
            self._goal_version += 1
            goal_version = self._goal_version

        worker = threading.Thread(target=self._reach_goal_after_delay, args=(goal_version, message))
        worker.daemon = True
        worker.start()

    def _reach_goal_after_delay(self, goal_version, message):
        deadline = time.time() + max(self.goal_reach_delay_sec, 0.0)
        while not rospy.is_shutdown() and time.time() < deadline:
            rospy.sleep(0.05)
            with self._lock:
                if goal_version != self._goal_version:
                    return

        orientation = message.pose.orientation
        yaw = math.atan2(
            2.0 * (orientation.w * orientation.z + orientation.x * orientation.y),
            1.0 - 2.0 * (orientation.y * orientation.y + orientation.z * orientation.z),
        )
        with self._lock:
            if goal_version != self._goal_version:
                return
            self._pose_x = float(message.pose.position.x)
            self._pose_y = float(message.pose.position.y)
            self._yaw = float(yaw)
            self._linear_x = 0.0
            self._angular_z = 0.0

    def spin(self):
        rate = rospy.Rate(self.publish_rate_hz)
        while not rospy.is_shutdown():
            self._publish_odometry()
            rate.sleep()

    def _publish_odometry(self):
        now = time.time()
        with self._lock:
            dt = max(0.0, now - self._last_update_time)
            self._last_update_time = now

            self._yaw += self._angular_z * dt
            self._pose_x += self._linear_x * math.cos(self._yaw) * dt
            self._pose_y += self._linear_x * math.sin(self._yaw) * dt

            pose_x = self._pose_x
            pose_y = self._pose_y
            yaw = self._yaw
            linear_x = self._linear_x
            angular_z = self._angular_z

        odom = Odometry()
        odom.header.stamp = rospy.Time.now()
        odom.header.frame_id = self.frame_id
        odom.child_frame_id = self.child_frame_id
        odom.pose.pose.position.x = pose_x
        odom.pose.pose.position.y = pose_y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation = yaw_to_quaternion(yaw)
        odom.twist.twist.linear.x = linear_x
        odom.twist.twist.angular.z = angular_z
        self.odom_pub.publish(odom)


def main():
    rospy.init_node("sim_base_driver")
    SimBaseDriver().spin()


if __name__ == "__main__":
    main()
